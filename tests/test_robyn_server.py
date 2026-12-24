"""Exercise the example through a real, isolated Robyn process."""

import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
from importlib.util import find_spec
from pathlib import Path

import pytest

httpx = pytest.importorskip("httpx")
pytestmark = pytest.mark.skipif(
    find_spec("robyn") is None, reason="Robyn extra"
)
ROOT = Path(__file__).resolve().parents[1]


def run_example():
    import runpy

    mode = os.environ["FLAPI_TEST_MODE"]
    for module in (
        "waitress",
        "fastapi",
        "starlette",
        "uvicorn",
        "a2wsgi",
    ):
        sys.modules[module] = None
    if mode not in ("dash", "dash_root", "dash_proxy", "installed"):
        sys.modules["flask"] = sys.modules["dash"] = None
    import ionbus_flapi as flapi

    if mode == "installed":
        # Check availability but don't register a Dash endpoint.
        from flask import Flask

        def unexpected_flask(*args, **kwargs):
            raise AssertionError("Flask app created without a Dash endpoint")

        Flask.__init__ = unexpected_flask
        flapi.initialize(sys.argv[1])
        assert flapi.get_flapi().supports_dash
        assert flapi.get_flapi().dash_pool is None
        flapi.register_api_endpoint("APIs", "mirror", lambda: {"ok": True})
        import LiveData.endpoints

        LiveData.endpoints.initialize()
        flapi.serve()
        return

    if mode == "dash_proxy":
        serve = flapi.serve

        def serve_with_identity_check():
            from flask import request
            from Dash.endpoints import DASH_APP1

            @DASH_APP1.server.get("/Example_Flapi/Dash/sample_dash1/identity")
            def identity():
                return {
                    "user": flapi.get_request_context().user,
                    "webauth": request.headers.get("X-Webauth-User"),
                    "remote": request.headers.get("Remote-User"),
                }

            serve()

        flapi.serve = serve_with_identity_check

    if mode in ("dash", "dash_root", "dash_proxy"):
        runpy.run_path("app.py", run_name="__main__")
        return

    from ionbus_flapi.event_stream import EventStreamManager

    EventStreamManager._poll_interval = 0.2
    EventStreamManager._idle_timeout = 3
    directory = Path(sys.argv[1]).parent
    serve = flapi.serve

    def echo():
        req = flapi.get_request_context()
        flapi.set_cookie("first", "one")
        flapi.set_cookie("second", "two")
        return {"json": req.json, "form": req.form_data, "theme": req.theme}

    def start():
        assert not flapi.get_flapi().supports_dash
        with pytest.raises(flapi.InitializationError, match="Robyn"):
            flapi.register_dash_endpoint("demo", "plot")
        flapi.register_api_endpoint(None, "echo", echo, methods="POST")
        flapi.register_endpoint(
            "test",
            "go",
            lambda: flapi.RedirectResponse("/target?q=1"),
            show_in_dir=False,
        )
        idle = EventStreamManager(
            "idle", unsubscribe_func=lambda _: (directory / "closed").touch()
        )
        idle.register(flapi.get_flapi())

        def record_shutdown():
            with (directory / "shutdown").open("a") as marker:
                marker.write("stopped\n")

        flapi.register_shutdown_callback(record_shutdown)
        serve()

    flapi.serve = start
    runpy.run_path("app.py", run_name="__main__")


@pytest.fixture
def server(tmp_path, request):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    mode = getattr(request, "param", "base")
    env = dict(
        os.environ,
        FLAPI_TEST_MODE=mode,
        # Deliberately conflict with YAML. Both values must be ignored.
        ROBYN_HOST="invalid host",
        ROBYN_PORT="0",
        PYTHONPATH=str(ROOT),
    )
    config = tmp_path / "example.yaml"
    config.write_text(
        (ROOT / "config/robyn.yaml")
        .read_text()
        .replace("port: 5050", f"port: {port}")
    )
    prefix = "/Example_Flapi/"
    if mode == "dash_root":
        prefix = "/"
        config.write_text(
            config.read_text().replace(
                "proxy_prefix: Example_Flapi", "proxy_prefix: null"
            )
        )
    if mode in ("proxy", "dash_proxy"):
        config.write_text(
            config.read_text().replace("use_proxy: false", "use_proxy: true")
        )
    proc = subprocess.Popen(
        [sys.executable, __file__, str(config)], cwd=ROOT, env=env
    )
    try:
        with httpx.Client(
            base_url=f"http://127.0.0.1:{port}{prefix}",
            trust_env=False,
        ) as session:
            for _ in range(200):
                assert proc.poll() is None
                try:
                    session.get("")
                    break
                except httpx.ConnectError:
                    time.sleep(0.1)
            else:
                pytest.fail("Robyn startup timed out")
            yield session, proc
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                pytest.fail("Robyn failed to stop after SIGTERM")


def test_example(server, tmp_path):
    client, proc = server
    page = client.get("")
    assert "Welcome to the Example" in page.text and "/Dash/" not in page.text
    forward = client.get("Forms/Fake_Chat?name=Bob&model=Fraude+3.7")
    assert forward.status_code == 200
    target = re.search(
        r'content="0; url=(/Example_Flapi/Forms/Chat_Form\?chat_id=[^"]+)"',
        forward.text,
    )
    assert target, forward.text
    chat = client.get(target.group(1).removeprefix("/Example_Flapi/"))
    assert chat.status_code == 200
    assert "Bob - Fraude 3.7" in chat.text
    assert (
        client.get("static/base.css").content
        == (ROOT / "static/base.css").read_bytes()
    )
    for path in ("", "Layout/SimpleLayout", "APIs/mirror"):
        head = client.head(path)
        assert head.status_code == 200 and head.content == b""
        assert (
            head.headers["content-type"]
            == client.get(path).headers["content-type"]
        )
    for path, expected in (
        ("Layout/SimpleLayout", {"GET", "HEAD", "OPTIONS"}),
        ("APIs/mirror", {"GET", "HEAD", "POST", "OPTIONS"}),
        ("echo", {"POST", "OPTIONS"}),
    ):
        options = client.options(path)
        assert options.status_code == 204 and options.content == b""
        assert set(options.headers["allow"].split(", ")) == expected
    assert client.head("shutdown?code=5050").status_code == 200
    assert not (tmp_path / "shutdown").exists()
    for method in (
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
        "TRACE",
        "HEAD",
    ):
        missing = client.request(method, "missing")
        assert missing.status_code == 404, method
        if method != "HEAD":
            assert "Go home" in missing.text, method
    assert client.post(
        "APIs/mirror?x=a+b%2Bc&y=&z=1&z=2",
        headers={"X-Webauth-User": "alice"},
    ).json() == dict(x="a b+c", y="", z="2", user="alice")
    client.cookies.set("flapi_theme", "dark")
    result = client.post("echo", json={"x": "é"})
    assert result.json() == dict(json={"x": "é"}, form={}, theme="dark")
    assert len(result.headers.get_list("set-cookie")) == 2
    assert client.post("echo", data={"x": "a+b ", "blank": ""}).json()[
        "form"
    ] == {"x": "a+b ", "blank": ""}
    assert client.post("echo", files={"x": (None, "ok")}).json()["form"] == {
        "x": "ok"
    }
    redirect = client.get("test/go")
    assert (
        redirect.status_code == 307
        and redirect.headers["location"] == "/target?q=1"
    )
    links = re.findall(r'href=["\x27](/Example_Flapi/[^"\x27]+)', page.text)
    assert all(
        any(f"/{group}/" in link for link in links)
        for group in ("Forms", "Grids", "Layout", "LiveData", "Plots")
    )
    for target in (
        "ClickTarget",
        "StockSummary",
        "StockPrices",
        "StockChart",
    ):
        assert f"/Example_Flapi/Layout/{target}" not in links
        links.append(f"/Example_Flapi/Layout/{target}?symbol=AAPL")
    for link in links:
        response = client.get(link.removeprefix("/Example_Flapi/"))
        assert (
            response.status_code == 200
            and "Exception on page" not in response.text
        ), link
        if link.endswith("/Grids/FreezePanes"):
            base = "static/flapi-assets"
            versions = json.loads((ROOT / base / "versions.json").read_text())
            for asset in (
                "jquery/jquery.min.js",
                "jqwidgets/jqx-all.js",
                "jqwidgets/styles/jqx.base.css",
                "jqwidgets/styles/jqx.metrodark.css",
                "plotly/plotly.min.js",
            ):
                library, filename = asset.split("/", 1)
                path = f"{base}/{library}/{versions[library]}/{filename}"
                assert f'"/Example_Flapi/{path}"' in response.text
                assert client.get(path).status_code == 200
    assert client.get("_LiveData_streaming?id=bad").status_code == 404
    with client.stream("GET", "_LiveData_streaming?tickers=prices") as stream:
        assert stream.status_code == 200
        lines = stream.iter_lines()
        assert "LivePrices" in next(
            line for line in lines if line.startswith("data:")
        )

    with client.stream("GET", "_idle_streaming?tickers=quiet") as stream:
        assert next(stream.iter_lines()) == ": keep-alive"
    # No follow-up HTTP requests to force Robyn to finalize the generator.
    for _ in range(120):
        if (tmp_path / "closed").exists():
            break
        time.sleep(0.1)
    assert (tmp_path / "closed").exists()
    client.get("shutdown?code=5050")
    assert proc.wait(timeout=4) == 0
    assert (tmp_path / "shutdown").read_text() == "stopped\n"


@pytest.mark.skipif(
    sys.platform == "win32",
    reason="Windows terminate bypasses signal handlers",
)
@pytest.mark.parametrize("streaming", [False, True])
def test_sigterm(server, tmp_path, streaming):
    from contextlib import nullcontext

    client, proc = server
    stream = (
        client.stream("GET", "_idle_streaming?tickers=quiet")
        if streaming
        else nullcontext()
    )
    with stream as response:
        if streaming:
            assert next(response.iter_lines()) == ": keep-alive"
        proc.send_signal(signal.SIGTERM)
        assert proc.wait(timeout=4) == 0
        assert (tmp_path / "shutdown").read_text() == "stopped\n"


@pytest.mark.parametrize("server", ["proxy"], indirect=True)
def test_proxy(server):
    client, _ = server
    for method in ("GET", "HEAD", "OPTIONS"):
        assert client.request(method, "APIs/mirror").status_code == 403
    assert client.get("_LiveData_streaming?tickers=prices").status_code == 403
    headers = {
        "X-Forwarded-Host": socket.gethostname(),
        "X-Webauth-User": "alice",
    }
    assert (
        client.get("APIs/mirror", headers=headers).json()["user"] == "alice"
    )


requires_dash = pytest.mark.skipif(
    find_spec("dash") is None, reason="Dash extra"
)


@requires_dash
@pytest.mark.parametrize("server", ["installed"], indirect=True)
def test_dash_installed_but_unused(server):
    client, _ = server
    assert "/Dash/" not in client.get("").text
    assert client.get("APIs/mirror").json()["ok"]
    with client.stream("GET", "_LiveData_streaming?tickers=prices") as stream:
        assert "LivePrices" in next(
            line for line in stream.iter_lines() if line.startswith("data:")
        )


@requires_dash
@pytest.mark.parametrize("server", ["dash_proxy"], indirect=True)
def test_direct_dash_proxy(server):
    client, _ = server
    root = "Dash/sample_dash1/"
    for path in ("", "_dash-layout", "_dash-dependencies"):
        assert client.get(root + path).status_code == 403
    assert (
        client.post(root + "_dash-update-component", json={}).status_code
        == 403
    )
    headers = {
        "X-Forwarded-Host": socket.gethostname(),
        "X-Webauth-User": "alice",
    }
    assert (
        client.get(root + "_dash-layout", headers=headers).status_code == 200
    )

    for fields, expected in (
        (
            {"X-Webauth-User": "alice", "X_Webauth_User": "other"},
            ("alice", None),
        ),
        ({"remote_user": "alice", "Remote-User": "other"}, (None, "alice")),
    ):
        response = client.get(
            root + "identity",
            headers={"X-Forwarded-Host": socket.gethostname(), **fields},
        )
        assert response.json() == {
            "user": "alice",
            "webauth": expected[0],
            "remote": expected[1],
        }


@requires_dash
@pytest.mark.parametrize("server", ["dash", "dash_root"], indirect=True)
def test_dash_demo(server):
    client, _ = server
    root = "Dash/sample_dash1/"
    assert root in client.get("").text
    prefix = client.base_url.path
    wrapper = client.get("Dash/flaskDash/?sector=a%26b")
    assert f'src="{prefix}{root}?sector=a%26b"' in wrapper.text
    for path in (root.rstrip("/"), root):
        page = client.get(path)
        assert page.status_code == 200
        assert "_dash-config" in page.text
    assert client.get("Dash/sample_dash1_other").status_code == 404
    assert "my-range-slider" in client.get(root + "_dash-layout").text
    dep = client.get(root + "_dash-dependencies").json()[0]
    outputs = [
        dict(id=name, property=prop)
        for name, prop in (
            ("htmlDiv", "children"),
            ("close-graph", "figure"),
            ("tableDiv", "children"),
        )
    ]
    for mode, day, title in (
        ("Beginning", 17290, "Beginning Normalized Returns"),
        ("Raw", 17291, "Close Prices"),
    ):
        # The demo echoes the city into htmlDiv, exercising both directions.
        city = "Montreal" if mode == "Beginning" else "x" * (1024 * 1024)
        values = [
            [day, 19115],
            mode,
            ["AAPL"],
            city,
            ["beta"],
            prefix + root,
        ]
        payload = dict(
            output=dep["output"],
            outputs=outputs,
            inputs=[
                dict(item, value=value)
                for item, value in zip(dep["inputs"], values)
            ],
            state=[],
            changedPropIds=["mode.value", "my-range-slider.value"],
        )
        result = client.post(root + "_dash-update-component", json=payload)
        assert result.status_code == 200
        data = result.json()["response"]
        assert city in data["htmlDiv"]["children"]
        assert (
            data["close-graph"]["figure"]["layout"]["title"]["text"] == title
        )
        rows = data["tableDiv"]["children"][0]["props"]["data"]
        assert len(rows) == 1259 - (day - 17290)
        assert rows[0]["AAPL"] == pytest.approx(
            1 if mode == "Beginning" else 35.160515
        )


def test_option_suggestions(server):
    client, _ = server
    page = client.get("Forms/OptionSuggestions")
    assert page.status_code == 200
    assert "/Example_Flapi/Forms/suggest_options" in page.text

    def suggest(**fields):
        response = client.post(
            "Forms/suggest_options", json={"formData": fields}
        )
        assert response.status_code == 200
        return response.json()

    assert page.text.count('type="search"') == 2
    assert suggest() == {"call_option": {}, "put_option": {}}
    tickers = {"call_ticker": " aapl ", "put_ticker": "MSFT"}
    both = suggest(**tickers)
    assert set(both["call_option"]) == {"AAPL 180 Call", "AAPL 190 Call"}
    assert set(both["put_option"]) == {"MSFT 410 Put", "MSFT 420 Put"}
    assert suggest(call_ticker="AAPL", put_ticker="") == {
        "call_option": both["call_option"], "put_option": {},
    }
    assert suggest(call_ticker="unknown", put_ticker="MSFT") == {
        "call_option": {}, "put_option": both["put_option"],
    }

    fields = dict(
        tickers, call_option="AAPL 180 Call", put_option="MSFT 420 Put"
    )
    result = client.post("Forms/compare_options", json={"formData": fields})
    assert result.json()["Difference (call minus put)"] == -2.2
    for invalid in (
        {"call_ticker": "GOOG"},
        {"call_option": "AAPL 180 Put"},
        {"put_option": "MSFT 420 Call"},
        {"put_ticker": "AAPL", "put_option": "AAPL 190 Put"},
    ):
        response = client.post(
            "Forms/compare_options", json={"formData": {**fields, **invalid}}
        )
        assert response.status_code == 400


if __name__ == "__main__":
    run_example()
