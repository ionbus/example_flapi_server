"""Plots endpoint pages

Plots/Plots
    Plotly and Matplotlib plots example
"""

from __future__ import annotations

import base64
from io import BytesIO

import matplotlib

# Server-side rendering must not initialize an interactive GUI backend.  GUI
# backends such as QtAgg can terminate the entire web-server process when an
# endpoint creates a figure.
matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd

from ionbus_utils.cache_utils import InMemoryCache

from ionbus_flapi import (
    FlapiPage,
    HtmlComponent,
    ImageComponent,
    register_endpoint,
)

MODULE_NAME = "Plots"
HTML_DESCRIPTION = """<li> Plot endpoints demonstrating PlotlyComponent and
ImageComponent for Matplotlib.
"""


def initialize() -> None:
    """Initialize Plot Endpoints."""
    data = {}
    data["equity"] = pd.read_pickle("sampleData/equity.pkl.gz")
    InMemoryCache.put_many(data, MODULE_NAME)

    register_endpoint(
        MODULE_NAME,
        "Plots",
        plots_endpoint,
        ep_description="Plotly and Matplotlib plots example.",
    )


def plots_endpoint() -> FlapiPage:
    """Display both Plotly and Matplotlib plots."""
    # Get data
    equity = InMemoryCache.get(MODULE_NAME, "equity")
    equity = equity.drop(columns="AMZN")

    # Plotly Plot using pandas backend
    plotly_obj = equity.plot(
        backend="plotly",
        title="Equity Prices",
        height=500,
    )

    # Matplotlib plot
    #
    # Since these pages are dynamically generated, we want to save to
    # an "in memory" file instead of on disk and then encode the file.

    # Make plot
    _, ax = plt.subplots()
    equity.plot(ax=ax)
    plt.title("Equity Prices")
    plt.grid()

    # Save to in memory file and encode
    buffer = BytesIO()
    plt.savefig(buffer, format="png")
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.read()).decode("utf-8")
    plt.close()

    # Return web page
    return FlapiPage(
        title="Images Endpoint",
        objects=[
            HtmlComponent(
                html="""This endpoint shows how to display both plotly and
                matplotlib plots.<p>
                <h2>Plotly Plot</h2>"""
            ),
            plotly_obj,
            HtmlComponent(html="<h2>Matplotlib Plot</h2>"),
            ImageComponent(encoded_image=image_base64),
        ],
    )
