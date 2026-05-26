"""XSS regression tests for the Layout demo endpoints.

These pin the security fixes from the click-hook demo. If a future
refactor removes html.escape() from any of the demo target endpoints,
these tests fail loudly.

The endpoints read their inputs via `get_request_context().args`, so the
tests monkeypatch that lookup with a fake request object. Endpoints are
then called directly — no HTTP round-trip needed to verify escaping.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Project root contains the Layout package; make sure it's importable
# regardless of where pytest is invoked from.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


class _FakeRequest:
    def __init__(self, args: dict):
        self.args = args


def _patch_request(monkeypatch, args: dict) -> None:
    """Patch get_request_context where Layout.endpoints sees it.

    Layout.endpoints does `from ionbus_flapi import get_request_context`,
    creating a local name. Patching the original wouldn't affect the
    local reference — must patch on the endpoints module itself.
    """
    import Layout.endpoints as ep
    monkeypatch.setattr(
        ep, "get_request_context", lambda: _FakeRequest(args),
    )


SCRIPT_PAYLOAD = "<script>window.__xss=true;</script>"
IMG_PAYLOAD = "<img src=x onerror=alert(2)>"


class TestStockSummaryXSS:
    """StockSummary takes symbol/name/price from query params."""

    def test_symbol_payload_escaped(self, monkeypatch):
        _patch_request(monkeypatch, {
            "symbol": SCRIPT_PAYLOAD,
            "name": "AAPL",
            "price": "100",
        })
        import Layout.endpoints as ep
        page = ep.stock_summary_endpoint()
        html_body = page.objects[0].html
        # Raw payload must NOT appear — would mean unescaped output
        assert SCRIPT_PAYLOAD not in html_body
        # Escaped form must be present
        assert "&lt;script&gt;" in html_body

    def test_name_payload_escaped(self, monkeypatch):
        _patch_request(monkeypatch, {
            "symbol": "AAPL",
            "name": SCRIPT_PAYLOAD,
            "price": "100",
        })
        import Layout.endpoints as ep
        page = ep.stock_summary_endpoint()
        html_body = page.objects[0].html
        assert SCRIPT_PAYLOAD not in html_body
        assert "&lt;script&gt;" in html_body

    def test_ampersand_in_name_escaped(self, monkeypatch):
        _patch_request(monkeypatch, {
            "symbol": "AAPL",
            "name": "Evil & Co",
            "price": "100",
        })
        import Layout.endpoints as ep
        page = ep.stock_summary_endpoint()
        html_body = page.objects[0].html
        assert "Evil &amp; Co" in html_body

    def test_normal_inputs_render_unchanged(self, monkeypatch):
        _patch_request(monkeypatch, {
            "symbol": "AAPL",
            "name": "Apple",
            "price": "185.0",
        })
        import Layout.endpoints as ep
        page = ep.stock_summary_endpoint()
        html_body = page.objects[0].html
        assert "AAPL" in html_body
        assert "Apple" in html_body


class TestStockPricesXSS:
    """StockPrices takes symbol from query params and renders a grid."""

    def test_symbol_payload_escaped_in_heading(self, monkeypatch):
        _patch_request(monkeypatch, {"symbol": SCRIPT_PAYLOAD})
        import Layout.endpoints as ep
        page = ep.stock_prices_endpoint()
        header_html = page.objects[0].html
        assert SCRIPT_PAYLOAD not in header_html
        assert "&lt;script&gt;" in header_html

    def test_grid_name_does_not_use_user_symbol(self, monkeypatch):
        """The grid's HTML id must never come from user-supplied symbol.

        FrameComponent emits `<div id="grid{name}">` and `window.data{name}`
        — both contexts where user input would be a code-injection vector.
        Fixed component name `"PricesGrid"` defends against this.
        """
        _patch_request(monkeypatch, {"symbol": SCRIPT_PAYLOAD})
        import Layout.endpoints as ep
        page = ep.stock_prices_endpoint()
        frame = page.objects[1]
        assert SCRIPT_PAYLOAD not in frame.name
        assert "<script>" not in frame.get_html()


class TestStockChartXSS:
    """StockChart escapes symbol before passing to FlapiPage.title."""

    def test_symbol_payload_escaped_in_title(self, monkeypatch):
        _patch_request(monkeypatch, {"symbol": SCRIPT_PAYLOAD})
        import Layout.endpoints as ep
        page = ep.stock_chart_endpoint()
        assert SCRIPT_PAYLOAD not in page.title
        assert "&lt;script&gt;" in page.title


class TestClickTargetXSS:
    """ClickTarget echoes arbitrary keys + values into a table."""

    def test_value_payload_escaped(self, monkeypatch):
        _patch_request(monkeypatch, {"k": IMG_PAYLOAD})
        import Layout.endpoints as ep
        page = ep.click_target_endpoint()
        html_body = page.objects[0].html
        # Raw <img> tag must NOT appear in the HTML output
        assert "<img " not in html_body
        # Escaped version IS present
        assert "&lt;img" in html_body

    def test_key_payload_escaped(self, monkeypatch):
        _patch_request(monkeypatch, {SCRIPT_PAYLOAD: "value"})
        import Layout.endpoints as ep
        page = ep.click_target_endpoint()
        html_body = page.objects[0].html
        assert SCRIPT_PAYLOAD not in html_body
        assert "&lt;script&gt;" in html_body

    def test_both_key_and_value_payloads_escaped(self, monkeypatch):
        _patch_request(monkeypatch, {SCRIPT_PAYLOAD: IMG_PAYLOAD})
        import Layout.endpoints as ep
        page = ep.click_target_endpoint()
        html_body = page.objects[0].html
        assert "<script>" not in html_body
        assert "<img " not in html_body

    def test_normal_args_render(self, monkeypatch):
        _patch_request(monkeypatch, {"symbol": "AAPL", "price": "185"})
        import Layout.endpoints as ep
        page = ep.click_target_endpoint()
        html_body = page.objects[0].html
        assert "symbol" in html_body
        assert "AAPL" in html_body
        assert "price" in html_body
        assert "185" in html_body
