"""Dash endpoint examples

Dash/flaskDash
    A page with a plotly plot depending on the results of several form
    items, and embedded inside of the page

Dash/sample_dash1
    A Dash app with dropdown, radio buttons, checklist, date range slider,
    and interactive graph
"""

from __future__ import annotations

import datetime as dt
from typing import Any

import pandas as pd
import plotly.express as px
from dash import Dash, Input, Output, dash_table, dcc, html
from plotly.graph_objects import Figure

from ionbus_utils.cache_utils import InMemoryCache
from ionbus_utils.logging_utils import logger

from ionbus_flapi import (
    DashComponent,
    FlapiPage,
    FormComponent,
    FormElement,
    extract_variables_from_address,
    get_request_context,
    register_dash_endpoint,
    register_endpoint,
)

# cSpell: ignore lookback sprd

DASH_APP1: Dash | None = None
MODULE_NAME = "Dash"
HTML_DESCRIPTION = """<li>Dash endpoints demonstrating interactive charts.</li>
"""
BEGINNING_EPOCH = dt.date(1970, 1, 1)


def date_to_epoch_days(the_date: Any) -> int:
    """Returns the number of days since the epoch for a given date."""
    the_date = pd.Timestamp(the_date)
    epoch = int(the_date.timestamp())
    return epoch // 86400


def epoch_days_to_date(days: int) -> dt.date:
    """Returns a datetime.date from a number of days since the epoch."""
    return BEGINNING_EPOCH + dt.timedelta(days=days)


def interesting_dates(begin_date: Any, end_date: Any) -> list[dt.date]:
    """Returns occurrences of January 1st and July 1st between dates."""
    end_date = pd.Timestamp(end_date)
    ret_dates = []
    while pd.Timestamp(begin_date) <= end_date:
        if begin_date.month in {1, 7} and begin_date.day == 1:
            ret_dates.append(begin_date)
        if begin_date.month < 7:  # noqa: PLR2004
            begin_date = dt.date(begin_date.year, 7, 1)
        else:
            begin_date = dt.date(begin_date.year + 1, 1, 1)
    return ret_dates


def create_date_range_slider(
    begin_date: Any, end_date: Any = None, id_var: str = "", **kwargs
) -> dcc.RangeSlider:
    """Creates a Dash RangeSlider for choosing dates."""
    if not id_var:
        raise RuntimeError("id must be specified")
    if end_date is None:
        end_date = dt.date.today()
    mark_dates = interesting_dates(begin_date, end_date)
    marks = {date_to_epoch_days(x): x.strftime("%Y-%m") for x in mark_dates}
    start, end = date_to_epoch_days(begin_date), date_to_epoch_days(end_date)
    return dcc.RangeSlider(
        start, end, 1, value=[start, end], id=id_var, marks=marks, **kwargs
    )


def initialize() -> None:
    """Registers Dash endpoints."""
    equity = pd.read_pickle("sampleData/equity.pkl.gz")
    InMemoryCache.put(equity, MODULE_NAME, "equity")

    logger.info("about to setup dash")

    if setup_dash():
        register_endpoint(
            MODULE_NAME,
            "flaskDash",
            flask_dash,
            ep_description="Sample page showing how use flask to get "
            "state and call dash",
        )
        logger.info(f"Adding {MODULE_NAME=}")
    else:
        logger.warning("or not")


def flask_dash() -> FlapiPage:
    """Wrapper for sample_dash1 Dash page."""
    sectors = ["This sector", "That sector"]
    params = get_request_context().args
    sector = params.get("sector", sectors[0])
    title = "Flask Dash Mixing"
    return FlapiPage(
        title,
        [
            FormComponent(
                [
                    FormElement(
                        "Options",
                        default=sector,
                        values=sectors,
                        label="sector",
                    ),
                ]
            ),
            DashComponent("sample_dash1", sector=sector),
        ],
    )


def setup_dash() -> bool:
    """Set up the sample_dash1 Dash app with interactive widgets."""
    global DASH_APP1  # noqa: PLW0603
    equity = InMemoryCache.get(MODULE_NAME, "equity")
    DASH_APP1 = register_dash_endpoint(
        MODULE_NAME,
        "sample_dash1",
        ep_description="Interactive Dash App with multiple controls",
        show_in_dir=True,
        show_in_dropdown=True,
    )
    DASH_APP1.layout = html.Div(
        [
            dcc.Location(id="url", refresh=False),
            html.Div(["This is Dash"]),
            html.Div(
                children=[
                    html.Label("Mode: "),
                    dcc.Dropdown(
                        ["Beginning", "End", "Raw"],
                        "Beginning",
                        id="mode",
                        style={"width": "30%"},
                    ),
                    html.Label("Ticker: "),
                    dcc.Dropdown(
                        equity.columns.tolist(),
                        equity.columns.tolist(),
                        multi=True,
                        id="columns",
                    ),
                ],
                style={
                    "padding": 30,
                    "display": "flex",
                    "flex-direction": "row",
                    "vertical-align": "middle",
                    "margin-left": "5px",
                },
            ),
            html.Div(
                children=[
                    dcc.RadioItems(
                        ["New York City", "Montreal", "San Francisco"],
                        "Montreal",
                        inline=True,
                        id="city",
                    ),
                    dcc.Checklist(
                        ["alpha", "beta", "gamma"],
                        ["beta", "gamma"],
                        inline=True,
                        id="greek",
                        style={"margin-left": "15px"},
                    ),
                ],
                style={
                    "padding": 30,
                    "display": "flex",
                    "flex-direction": "row",
                },
            ),
            create_date_range_slider(
                equity.index.min(),
                equity.index.max(),
                id_var="my-range-slider",
            ),
            dcc.Graph(id="close-graph"),
            html.Div(id="htmlDiv"),
            html.Br(),
            html.Div(id="tableDiv"),
        ]
    )
    dash_app1_set_callbacks(DASH_APP1)
    return True


def dash_app1_set_callbacks(the_dash_app: Dash) -> None:
    """Setup dash app1 callbacks."""

    @the_dash_app.callback(
        Output("htmlDiv", "children"),
        Output("close-graph", "figure"),
        Output("tableDiv", "children"),
        Input("my-range-slider", "value"),
        Input("mode", "value"),
        Input("columns", "value"),
        Input("city", "value"),
        Input("greek", "value"),
        Input("url", "pathname"),
    )
    def update_output(
        my_range_slider: tuple[int, int],
        mode: str,
        columns: list[str],
        city: str,
        greek: list[str],
        url: str,
    ) -> tuple[str, Figure, list]:
        equity = InMemoryCache.get(MODULE_NAME, "equity")
        if len(columns):
            frame = equity[columns].copy()
        else:
            frame = equity.copy()
            frame["one"] = 1
            frame = frame[["one"]]
        start = epoch_days_to_date(my_range_slider[0])  # noqa: F841
        end = epoch_days_to_date(my_range_slider[1])  # noqa: F841
        frame = frame.query("Date >= @start and Date <= @end")
        if mode == "Beginning":
            frame /= frame.iloc[0]
            title = "Beginning Normalized Returns"
        elif mode == "End":
            frame /= frame.iloc[-1]
            title = "End Normalized Returns"
        else:
            title = "Close Prices"
        fig = px.line(
            frame.reset_index(), x="Date", y=frame.columns, title=title
        )
        table = dash_table.DataTable(
            frame.to_dict("records"),
            [{"name": i, "id": i} for i in frame.columns],
        )
        my_range_slider = extract_variables_from_address(url)
        return (
            f"You have selected {city=}  {greek=} {url=} {my_range_slider=}",
            fig,
            [table],
        )
