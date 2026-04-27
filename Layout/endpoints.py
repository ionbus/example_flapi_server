"""Layout endpoint pages

Layout/SimpleLayout
    A simple layout on an endpoint, with some styling

Layout/ComplicatedLayout
    A more complex layout with multiple columns and nested containers

Layout/Markdown Endpoint
    A page demonstrating markdown rendering
"""

from __future__ import annotations

import pandas as pd

from ionbus_utils.cache_utils import InMemoryCache

from ionbus_flapi import (
    ColumnsContainer,
    FlapiPage,
    FrameComponent,
    HtmlComponent,
    MarkdownComponent,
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

    # Register cleanup callback for graceful shutdown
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
