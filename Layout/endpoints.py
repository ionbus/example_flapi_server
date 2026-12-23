"""Layout endpoint pages

Layout/SimpleLayout
    A simple layout on an endpoint, with some styling

Layout/ComplicatedLayout
    A more complex layout with multiple columns and nested containers

Layout/Markdown Endpoint
    A page demonstrating markdown rendering

Layout/ClickHooks
    A grid with row + column click hooks loading into named iframes
"""

from __future__ import annotations

import datetime as dt
import hashlib
import html

import numpy as np
import pandas as pd

from ionbus_utils.cache_utils import InMemoryCache

from ionbus_flapi import (
    ClickHook,
    ColumnsContainer,
    FlapiPage,
    FrameComponent,
    HtmlComponent,
    IframeComponent,
    MarkdownComponent,
    PlotlyComponent,
    get_request_context,
    register_endpoint,
    register_shutdown_callback,
)

MODULE_NAME = "Layout"
HTML_DESCRIPTION = """<li> Layout endpoints demonstrating ColumnsContainer.
"""


def _cleanup_layout_cache() -> None:
    """Cleanup function called on server shutdown."""
    from ionbus_utils.logging_utils import logger

    logger.info(f"Cleaning up {MODULE_NAME} cache...")
    InMemoryCache.clear(MODULE_NAME)
    logger.info(f"{MODULE_NAME} cache cleared.")


def initialize() -> None:
    """Initialize Layout Endpoints."""
    data = {}
    data["equity"] = pd.read_pickle("sampleData/equity.pkl.gz")
    InMemoryCache.put_many(data, MODULE_NAME)

    # Older ionbus-utils caches are released with the process.
    if callable(getattr(InMemoryCache, "clear", None)):
        register_shutdown_callback(_cleanup_layout_cache)

    register_endpoint(
        MODULE_NAME,
        "SimpleLayout",
        simple_layout_endpoint,
        ep_description="A simple layout example.",
    )

    register_endpoint(
        MODULE_NAME,
        "ComplicatedLayout",
        complicated_layout_endpoint,
        ep_description="More complicated layout example.",
    )

    register_endpoint(
        MODULE_NAME,
        "Markdown Endpoint",
        markdown_endpoint,
        ep_description="An example endpoint using Markdown.",
    )

    register_endpoint(
        MODULE_NAME,
        "ClickHooks",
        clickhooks_endpoint,
        ep_description=(
            "Grid with row + column click hooks loading into named iframes."
        ),
    )

    register_endpoint(
        MODULE_NAME,
        "ClickTarget",
        click_target_endpoint,
        show_in_dir=False,
        ep_description="Tiny endpoint that echoes its query params.",
    )

    register_endpoint(
        MODULE_NAME,
        "StockSummary",
        stock_summary_endpoint,
        show_in_dir=False,
        ep_description="Stock summary card (target of row click hook).",
    )

    register_endpoint(
        MODULE_NAME,
        "StockPrices",
        stock_prices_endpoint,
        show_in_dir=False,
        ep_description="Last 5 days of fake prices (price single-click target).",
    )

    register_endpoint(
        MODULE_NAME,
        "StockChart",
        stock_chart_endpoint,
        show_in_dir=False,
        ep_description="60-day price chart (price double-click target).",
    )


def simple_layout_endpoint() -> FlapiPage:
    """Display a simple layout with multiple objects."""
    # Create frame
    equity = InMemoryCache.get(MODULE_NAME, "equity")
    equity1 = equity.drop(columns="AMZN")
    equity2 = equity.drop(columns="TSLA")
    for col in equity2.columns:
        equity2[col] /= equity2[col].iloc[0]

    # Plotly Plot using pandas backend
    plotly_obj1 = equity1.plot(
        backend="plotly",
        title="Equity Prices",
        height=500,
    )
    plotly_obj2 = equity2.plot(
        backend="plotly",
        title="Equity Returns",
        height=500,
    )

    describe = equity1.describe()
    describe = describe[:3].T.reset_index().rename(columns={"index": "Ticker"})
    describe["negNumber"] = [1.2, -4.1, 4.8, -8.5, -4.2]

    frame_ject = FrameComponent(frame=describe, sortable=True, filterable=True)
    frame_ject.format_dict = {
        "count": {"width": 70},
        "Ticker": {"width": 90},
        "mean": {"width": 90, "cellsformat": "D2"},
        "std": {"width": 90, "cellsformat": "D2"},
        "negNumber": {
            "width": 100,
            "cellsformat": "D1",
            "name": "Silly Number",
        },
    }
    frame_ject.sum_columns = ["count", "std", "negNumber"]
    frame_ject.format_tuples = [('column === "Ticker"', "boldcell")]

    return FlapiPage(
        title="Simple Endpoint",
        objects=[
            HtmlComponent(
                html="""This endpoint is an example of having multiple objects
                <p><h1>Table</h1>"""
            ),
            frame_ject,
            HtmlComponent(html="<p><h1>Equity Prices</h1>"),
            plotly_obj1,
            HtmlComponent(html="<p><h1>Equity Returns</h1>"),
            plotly_obj2,
        ],
    )


def complicated_layout_endpoint() -> FlapiPage:
    """Display a more complicated layout with columns."""
    # Create frame
    equity = InMemoryCache.get(MODULE_NAME, "equity")
    equity1 = equity.drop(columns="AMZN")
    equity2 = equity.drop(columns="TSLA")
    for col in equity2.columns:
        equity2[col] /= equity2[col].iloc[0]

    # Plotly Plot using pandas backend
    plotly_obj1 = equity1.plot(
        backend="plotly",
        title="Equity Prices",
        height=500,
    )
    plotly_obj2 = equity2.plot(
        backend="plotly",
        title="Equity Returns",
        height=500,
    )

    describe = equity1.describe()
    describe = describe[:3].T.reset_index().rename(columns={"index": "Ticker"})
    describe["negNumber"] = [1.2, -4.1, 4.8, -8.5, -4.2]

    frame_ject = FrameComponent(frame=describe, sortable=True, filterable=True)
    frame_ject.format_dict = {
        "count": {"width": 70},
        "Ticker": {"width": 90},
        "mean": {"width": 90, "cellsformat": "D2"},
        "std": {"width": 90, "cellsformat": "D2"},
        "negNumber": {
            "width": 100,
            "cellsformat": "D1",
            "name": "Silly Number",
        },
    }
    frame_ject.sum_columns = ["count", "std", "negNumber"]
    frame_ject.format_tuples = [('column === "Ticker"', "boldcell")]

    return FlapiPage(
        title="Complicated Layout Endpoint",
        objects=[
            HtmlComponent(
                html="""This endpoint is an example of having multiple objects
                <p><h1>Table by itself</h1>"""
            ),
            frame_ject,
            HtmlComponent(
                html="<h2>Adding table and headers as two separate rows</h2>"
            ),
            ColumnsContainer(
                HtmlComponent(
                    html="""<p><h1>Equity Prices</h1>
                One might want to do this if they are adding different height
                objects that they want to line up.
                <p> In this case, the text is not the same height, but the
                images still line up."""
                ),
                HtmlComponent(html="<p><h1>Equity Returns</h1>"),
            ),
            ColumnsContainer(
                plotly_obj1,
                plotly_obj2,
            ),
            HtmlComponent(
                html="""<h2>Adding table and headers as 1 row of 2 items
                each.</h2>
                This is easier than adding separate rows and works well for
                items of the same height"""
            ),
            ColumnsContainer(
                [HtmlComponent(html="<p><h1>Equity Prices V2</h1>"), plotly_obj1],
                [HtmlComponent(html="<p><h1>Equity Returns V2</h1>"), plotly_obj2],
            ),
            HtmlComponent(
                html="<h2>Adding table and headers as 1 row of 3 items each.</h2>"
            ),
            ColumnsContainer(
                [HtmlComponent(html="<p><h1>Equity Prices V3</h1>"), plotly_obj1],
                [HtmlComponent(html="<p><h1>Equity Returns V3</h1>"), plotly_obj2],
                [HtmlComponent(html="<p><h1>Equity Prices V3</h1>"), plotly_obj1],
            ),
        ],
    )


# Stocks used in the ClickHooks demo. Kept in sync between the main grid
# and the target endpoints so the latter know each symbol's display name
# and base price for generating deterministic fake history.
_DEMO_STOCKS = {
    "AAPL": {"name": "Apple", "price": 185.0},
    "GOOG": {"name": "Alphabet", "price": 142.5},
    "MSFT": {"name": "Microsoft", "price": 415.2},
    "AMZN": {"name": "Amazon", "price": 178.3},
    "TSLA": {"name": "Tesla", "price": 251.9},
}


def _fake_history(symbol: str, days: int = 60) -> pd.DataFrame:
    """Generate a deterministic random-walk price history for `symbol`.

    Same input always produces the same output, including across server
    restarts. We use sha256 (not Python's built-in `hash()`, which is
    salted per interpreter process and would shift values on restart).
    """
    base = _DEMO_STOCKS.get(symbol, {}).get("price", 100.0)
    digest = hashlib.sha256(symbol.encode("utf-8")).digest()
    seed = int.from_bytes(digest[:4], "big")
    rng = np.random.default_rng(seed)
    returns = rng.normal(loc=0.0005, scale=0.018, size=days)
    prices = base * np.exp(np.cumsum(returns - returns.mean()))
    today = dt.date.today()
    dates = pd.date_range(end=today, periods=days, freq="B")
    return pd.DataFrame({"date": dates, "price": prices})


def clickhooks_endpoint() -> FlapiPage:
    """Demo: three click hooks loading three different frames.

    Layout is a 2x2 grid:
        +-----------+--------------+
        | data grid |   frameA     |   (stock summary)
        +-----------+--------------+
        |  frameB   |   frameC     |
        |  (table)  |   (chart)    |
        +-----------+--------------+

    - Single-click ANY row cell → frameA loads StockSummary.
    - Single-click the `price` column → frameB loads StockPrices (table).
    - Double-click the `price` column → frameC loads StockChart (plotly).
    """
    data = pd.DataFrame(
        [
            {"symbol": sym, "name": meta["name"], "price": meta["price"]}
            for sym, meta in _DEMO_STOCKS.items()
        ]
    )

    pane_height = 420
    grid = FrameComponent(
        frame=data,
        name="ClickHooksGrid",
        grid_height=pane_height,
        sortable=True,
        row_hook=ClickHook(
            "StockSummary?symbol={symbol}&name={name}&price={price}",
            target="frameA",
            on="single",
        ),
        column_hooks={
            "price": [
                ClickHook(
                    "StockPrices?symbol={symbol}",
                    target="frameB",
                    on="single",
                ),
                ClickHook(
                    "StockChart?symbol={symbol}",
                    target="frameC",
                    on="double",
                ),
            ],
        },
    )
    grid.format_dict = {
        "symbol": {"width": 100},
        "name": {"width": 140},
        "price": {"width": 110, "cellsformat": "F2"},
    }

    iframe_style = (
        f"width: 100%; height: {pane_height}px; box-sizing: border-box; border: 1px solid #888;"
    )

    return FlapiPage(
        title="Click Hooks Demo",
        objects=[
            HtmlComponent(
                html="""<p>
                Single-click anywhere on a row → <code>frameA</code>
                (top right) shows a stock summary.<br>
                Single-click the <code>price</code> column →
                <code>frameB</code> (bottom left) shows recent prices.<br>
                Double-click the <code>price</code> column →
                <code>frameC</code> (bottom right) shows a price chart.
                </p>"""
            ),
            ColumnsContainer(
                grid,
                IframeComponent(
                    frame_name="frameA",
                    style=iframe_style,
                ),
            ),
            ColumnsContainer(
                IframeComponent(
                    frame_name="frameB",
                    style=iframe_style,
                ),
                IframeComponent(
                    frame_name="frameC",
                    style=iframe_style,
                ),
            ),
        ],
    )


def stock_summary_endpoint() -> FlapiPage:
    """Stock summary card — row click target.

    Symbol and name come from query parameters; they're attacker-
    controllable, so escape before HTML interpolation.
    """
    args = dict(get_request_context().args)
    symbol = args.get("symbol", "?")
    name = args.get("name", symbol)
    try:
        price = float(args.get("price", "0"))
    except ValueError:
        price = 0.0

    safe_symbol = html.escape(symbol)
    safe_name = html.escape(name)

    hist = _fake_history(symbol)
    high = hist["price"].max()
    low = hist["price"].min()
    mean = hist["price"].mean()
    pct = (price / hist["price"].iloc[0] - 1) * 100 if len(hist) else 0.0

    body = f"""
    <div style="font-family: sans-serif; padding: 12px;">
        <h2 style="margin: 0 0 4px 0;">{safe_name} <span style="color: #888;">({safe_symbol})</span></h2>
        <div style="font-size: 28px; font-weight: 600; margin: 6px 0;">
            ${price:,.2f}
        </div>
        <div style="color: {'#2a8' if pct >= 0 else '#c33'};
             font-size: 14px; margin-bottom: 12px;">
            {pct:+.2f}% over the last 60 trading days
        </div>
        <table style="border-collapse: collapse; font-size: 13px;">
            <tr><td style="padding: 2px 12px 2px 0;">60-day high</td>
                <td style="text-align: right;">${high:,.2f}</td></tr>
            <tr><td style="padding: 2px 12px 2px 0;">60-day low</td>
                <td style="text-align: right;">${low:,.2f}</td></tr>
            <tr><td style="padding: 2px 12px 2px 0;">60-day mean</td>
                <td style="text-align: right;">${mean:,.2f}</td></tr>
        </table>
        <p style="color: #888; font-size: 11px; margin-top: 10px;">
            Synthetic data, for demo only.
        </p>
    </div>
    """
    return FlapiPage(
        title=f"{safe_symbol} Summary",
        objects=[HtmlComponent(html=body)],
    )


def stock_prices_endpoint() -> FlapiPage:
    """Last 5 trading days table — price single-click target."""
    symbol = get_request_context().args.get("symbol", "?")
    safe_symbol = html.escape(symbol)
    hist = _fake_history(symbol)
    recent = hist.tail(5).copy()
    recent["date"] = recent["date"].dt.strftime("%Y-%m-%d")
    recent = recent.rename(columns={"date": "Date", "price": "Close"})

    # Fixed component name — never interpolate user input into the JQX
    # grid id (it's emitted raw into HTML and JS identifiers).
    frame = FrameComponent(
        frame=recent,
        name="PricesGrid",
        sortable=False,
        show_headers=True,
    )
    frame.format_dict = {
        "Date": {"width": 110},
        "Close": {"width": 100, "cellsformat": "F2", "cellsalign": "right"},
    }
    return FlapiPage(
        title=f"{safe_symbol} Prices",
        objects=[
            HtmlComponent(
                html=f"<h3 style='margin: 6px 12px;'>{safe_symbol} — recent prices</h3>"
            ),
            frame,
        ],
    )


def stock_chart_endpoint() -> FlapiPage:
    """60-day price chart — price double-click target."""
    symbol = get_request_context().args.get("symbol", "?")
    safe_symbol = html.escape(symbol)
    hist = _fake_history(symbol)

    # Plotly renders the title text as SVG <text> and does its own
    # escaping, so passing raw `symbol` here is safe.
    fig = hist.plot(
        x="date",
        y="price",
        backend="plotly",
        title=f"{symbol} — 60-day price (synthetic)",
        height=240,
    )
    fig.update_layout(
        margin=dict(l=40, r=20, t=40, b=30),
        showlegend=False,
    )

    return FlapiPage(
        title=f"{safe_symbol} Chart",
        objects=[PlotlyComponent(plotly_obj=fig)],
    )


def click_target_endpoint() -> FlapiPage:
    """Echoes its query params so we can verify click wiring.

    All keys and values come from the URL — escape before interpolating.
    """
    request = get_request_context()
    args = dict(request.args) if request is not None else {}
    rows = (
        "".join(
            f"<tr><td><code>{html.escape(str(k))}</code></td>"
            f"<td><code>{html.escape(str(v))}</code></td></tr>"
            for k, v in args.items()
        )
        or "<tr><td colspan='2'><i>(no query params)</i></td></tr>"
    )
    body = (
        "<h3>ClickTarget received:</h3>"
        "<table style='border-collapse:collapse;'>"
        "<thead><tr><th style='text-align:left;padding:4px 12px;'>key</th>"
        "<th style='text-align:left;padding:4px 12px;'>value</th></tr>"
        "</thead><tbody>"
        + rows
        + "</tbody></table>"
    )
    return FlapiPage(
        title="Click Target",
        objects=[HtmlComponent(html=body)],
    )


def markdown_endpoint() -> FlapiPage:
    """Example showing a Markdown component."""
    text = """# Hello World

This is a simple Markdown example that has *italic* and **bold** text.

- Item 1
- Item 2
- Item 3

``` { .python }
def hello_world():
    print("Hello, world!")
```

"""

    return FlapiPage(
        title="Markdown Endpoint",
        objects=[
            HtmlComponent(
                html="This endpoint is an example of using a Markdown component."
            ),
            MarkdownComponent(text=text),
            HtmlComponent(html=f"<p> Is created from:<pre>\n\n{text}</pre>"),
        ],
    )
