"""Grid endpoint pages

Grids/DataFrame
    A simple datagrid on an endpoint, with some styling

Grids/FreezePanes
    A spreadsheet with fixed column headers and pinned row names

Grids/ColorGrid
    A datagrid which can be filtered or sorted on the page with colored cells

Grids/TreeGrid
    A hierarchical tree grid

Grids/PositionsGrid
    Form with a large tree grid for positions data
"""

from __future__ import annotations

import re
from string import ascii_uppercase
from typing import Match

import pandas as pd

from ionbus_utils.cache_utils import InMemoryCache
from ionbus_utils.logging_utils import logger
from ionbus_utils.pandas_utils import rolled_up_frame
from ionbus_utils.regex_utils import COMMA_SEMI_RE

from ionbus_flapi import (
    FlapiPage,
    FormComponent,
    FormElement,
    FrameComponent,
    HtmlComponent,
    MarkdownComponent,
    get_request_context,
    register_endpoint,
)

MODULE_NAME = "Grids"
HTML_DESCRIPTION = """<li> Grid endpoints demonstrating FrameComponent.
"""
NEW_LINE_RE = re.compile(r"\r?\n")
# Compile the pattern once
COMMENT_PATTERN_ROBUST = re.compile(
    r"""
    (                       # Capture group 1: Keep these
        "(?:[^"\\]|\\.)*"   # Double-quoted strings
        |
        '(?:[^'\\]|\\.)*'   # Single-quoted strings
    )
    |                       # OR
    (\#.*?$)                # Capture group 2: Comments to remove
    """,
    re.MULTILINE | re.VERBOSE,
)


def remove_comments(text: str) -> str:
    def replacer(match: Match[str]) -> str:
        if match.group(1):  # It's a string, keep it
            return match.group(1)
        else:  # It's a comment, remove it
            return ""

    return COMMENT_PATTERN_ROBUST.sub(replacer, text)


def fix_maturity(value: str) -> str | None:
    if pd.isna(value):
        return None
    try:
        return pd.Timestamp(value).date().isoformat()
    except ValueError:
        return value


def fix_stock_sym(value: str) -> str:
    if " " not in value:
        return f"{value} US Equity"
    return value


def initialize() -> None:
    """Initialize Grid Endpoints."""
    data = {}
    data["equity"] = pd.read_pickle("sampleData/equity.pkl.gz")
    data["to_color"] = pd.read_pickle("sampleData/to_color_data.pkl.gz")
    data["treegrid_frame"] = pd.read_csv("sampleData/treegrid_data.csv")
    positions = pd.read_parquet("sampleData/example_positions.parquet")
    positions["Maturity"] = positions["Maturity"].apply(fix_maturity)
    is_stock = positions["SecurityType"] == "Stock"
    positions.loc[is_stock, "Sym"] = positions.loc[is_stock, "Sym"].apply(
        fix_stock_sym
    )
    data["positions"] = positions
    InMemoryCache.put_many(data, MODULE_NAME)

    register_endpoint(
        MODULE_NAME,
        "DataFrame",
        dataframe_endpoint,
        ep_description="""Example showing a dataframe with some formatting and
        other functionality.""",
    )

    register_endpoint(
        MODULE_NAME,
        "FreezePanes",
        freeze_panes_endpoint,
        ep_description="Keep column headers and row names visible while scrolling.",
    )

    register_endpoint(
        MODULE_NAME,
        "ColorGrid",
        color_grid_endpoint,
        ep_description="""Example showing a grid with some cells colored based
        on their value.""",
    )

    register_endpoint(
        MODULE_NAME,
        "TreeGrid",
        treegrid_endpoint,
        ep_description="""Example showing a tree grid with some formatting and
        other functionality.""",
    )

    register_endpoint(
        MODULE_NAME,
        "PositionsGrid",
        positions_endpoint,
        ep_description="""Example showing fake positions as a tree grid.""",
    )


def freeze_panes_endpoint() -> FlapiPage:
    """Show a 100-row multiplication table with spreadsheet columns A–AX."""
    columns = list(ascii_uppercase) + [f"A{letter}" for letter in ascii_uppercase[:24]]
    rows = range(1, 101)
    frame = pd.DataFrame({
        label: [row * number for row in rows]
        for number, label in enumerate(columns, start=1)
    })
    frame.insert(0, "Row", [f"Row {row}" for row in rows])

    # Constrain both dimensions so jqxGrid handles scrolling inside the grid.
    grid = FrameComponent(
        frame=frame,
        name="FreezePanes",
        two_axis_scroll=True,
        grid_width="100%",
        grid_height=560,
        reorderable=False,
        selection_mode="multiplecellsextended",
    )
    grid.format_dict = {
        "Row": {"width": 110, "pinned": True},
        **{label: {"width": 90, "align": "center"} for label in columns},
    }
    return FlapiPage(
        title="Freeze Panes",
        objects=[
            HtmlComponent(html=(
                "<p>Swipe with two fingers inside the grid or hold Shift while "
                "scrolling to move sideways. The column letters "
                "stay at the top and the row names stay on the left.</p>"
            )),
            grid,
        ],
    )


def dataframe_endpoint() -> FlapiPage:
    """Display a dataframe with formatting."""
    # Create frame
    equity = InMemoryCache.get(MODULE_NAME, "equity")
    equity = equity.drop(columns="TSLA")
    describe = equity.describe()
    describe = describe[:3].T.reset_index().rename(columns={"index": "Ticker"})
    describe["negNumber"] = [1.2, -4.1, 4.8, -8.5, -4.2]
    summary_grid = FrameComponent(
        frame=describe,
        sortable=True,
        filterable=True,
    )
    summary_grid.format_dict = {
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
    summary_grid.sum_columns = ["count", "std", "negNumber"]
    summary_grid.format_tuples = [('column === "Ticker"', "boldcell")]

    history = equity.reset_index()
    history["Date"] = history["Date"].dt.strftime("%Y-%m-%d")
    history_grid = FrameComponent(
        frame=history,
        filterable=True,
        sortable=True,
        page_size=15,
        page_size_options=[10, 15, 20],
    )
    history_grid.format_dict = {
        "Date": {"width": 100},
        "AAPL": {"width": 90, "cellsformat": "D2"},
        "AMZN": {"width": 90, "cellsformat": "D2"},
        "IBM": {"width": 90, "cellsformat": "D2"},
        "JNJ": {"width": 90, "cellsformat": "D2"},
        "MSFT": {"width": 90, "cellsformat": "D2"},
    }
    return FlapiPage(
        title="Data Frame Endpoint",
        objects=[
            HtmlComponent(
                html="""This page is an example of how to display a dataframe.
                <p>
             <ul>
                <li> The grid is sortable. click on a column to sort smallest
                     to biggest and again to reverse the sort.
                <li> To filter:
                    <ul>
                        <li> For string columns, put in part of the string
                        <li> for numbers, you can do things like <tt> &gt; 2</tt>
                             and <tt> &lt;= 4</tt>
                        <li> Note that the totals are updated based on rows
                             present after filtering.
                    </ul>
                <li> No, it does not make sense to sum up the standard
                     deviations. This is just a demo.
             </ul><p> """
            ),
            summary_grid,
            HtmlComponent(html="""<P><h2>History of prices</h2>"""),
            history_grid,
        ],
    )


def color_grid_endpoint() -> FlapiPage:
    """A grid endpoint that has some cells colored based on their value."""
    # Get data
    to_color = InMemoryCache.get(MODULE_NAME, "to_color")
    # Create frame
    frame_ject = FrameComponent(
        frame=to_color,
        sortable=True,
        filterable=True,
    )
    frame_ject.format_dict = {
        "status": {"width": 100},
        "O1": {"width": 100, "cellsformat": "D2"},
        "O10": {"width": 100, "cellsformat": "D1"},
    }
    frame_ject.format_tuples = [
        (
            """column === 'status' && value == "bad" """,
            "problemcell",
        ),
        (
            """column === 'status' && value == "very bad" """,
            "bigproblemcell",
        ),
    ]
    frame_ject.format_number_tuples = [
        ("""column === "O1" && value < -0.5""", "yellowbackcell"),
        ("""column === "O1" && value > 0.5""", "bluebackcell"),
        ("""column === "O10" && value < 2""", "yellowbackcell"),
        ("""column === "O10" && value > 8""", "bluebackcell"),
    ]

    return FlapiPage(
        title="Color Grid Endpoint",
        objects=[
            HtmlComponent(
                html="""This page is an example of how to display a grid with
            some cells colored based on their value.<p>

            <ul>
                <li> All negative numbers are red; All positive numbers are
                     black.
                <li> (Very) Bad status has a colored (red or) pink background.
                <li> Very Low numbers have yellowish background.
                <li> Very High numbers have blueish background.
            </ul>"""
            ),
            frame_ject,
        ],
        css={
            ".problemcell": {
                "background-color": "pink",
            },
            ".bigproblemcell": {
                "background-color": "red",
                "font-weight": "bold",
            },
            ".yellowbackcell": {
                "background-color": "#DAEE01",
            },
            ".redyellowbackcell": {
                "background-color": "#DAEE01",
                "color": "red",
            },
            ".bluebackcell": {
                "background-color": "#6495ED",
            },
            ".redbluebackcell": {
                "background-color": "#6495ED",
                "color": "red",
            },
        },
    )


def treegrid_endpoint() -> FlapiPage:
    """Display a tree grid with hierarchy."""
    # Create frame
    frame = InMemoryCache.get(MODULE_NAME, "treegrid_frame")
    frame_ject = FrameComponent(
        frame=frame,
        treegrid_key="id",
        treegrid_parent="parent",
        treegrid_expand=1,
        sortable=True,
    )
    frame_ject.format_dict = {
        "name": {"width": 150},
        "revenue": {"width": 90, "cellsformat": "C0"},
        "budget": {"width": 90, "cellsformat": "C0"},
        "offset": {"width": 90, "cellsformat": "C0"},
        "offset_pct": {"width": 90, "cellsformat": "P2"},
    }
    return FlapiPage(
        title="Tree Grid Endpoint",
        objects=[
            HtmlComponent(
                html="""This page is an example of how to display a dataframe
            with a hierarchy.<p>"""
            ),
            frame_ject,
        ],
    )


def positions_endpoint() -> FlapiPage:
    """Display positions as a tree grid with query form."""
    filter_types = ["simple", "advanced"]
    rollups = [
        "AccountGroup,Account,USym,Maturity",
        "Account,USym,Maturity",
        "USym,Account,Maturity",
    ]
    params = get_request_context().args
    orig_query = params.get("query", "")
    rollup = params.get("rollup", rollups[0])
    filter_type = params.get("filter", filter_types[0])
    # Create frame
    frame = InMemoryCache.get(MODULE_NAME, "positions")
    if orig_query:
        query = NEW_LINE_RE.sub(" ", remove_comments(orig_query))
        frame = frame.query(query)
    else:
        query = ""
    if frame.empty:
        raise RuntimeError(f"No data left after query {query}")
    groupby_cols = COMMA_SEMI_RE.split(rollup)
    agg_cols = [
        "TheoTotalPL",
        "DollarDelta",
        "BetaDollarDelta",
        "GammaDecay",
    ]
    rolled = rolled_up_frame(
        frame,
        groupby_cols,
        agg_cols,
        "Sym",
        True,
        missing_name_override={"Maturity": "Equity"},
    )
    logger.info("rolled up frame")
    frame_ject = FrameComponent(
        frame=rolled,
        is_treegrid=True,
        treegrid_expand=2,
        treegrid_filter_mode=filter_type,
        sortable=True,
        filterable=True,
        page_size=15,
        page_size_options=[10, 15, 20],
    )
    frame_ject.format_dict = {
        "display_name": {"width": 350},
        "GammaDecay": {"width": 100, "cellsformat": "D0"},
        "USym": {"width": 80},
    }
    form = FormComponent(
        elements=[
            FormElement(
                name="filter",
                default=filter_type,
                values=filter_types,
                label="Filter Mode",
            ),
            FormElement(
                name="rollup",
                default=rollup,
                values=rollups,
                label="Rollup",
            ),
            FormElement(
                name="query",
                default=orig_query,
                text_area_dim=(5, 80),
                label="Query",
            ),
        ],
        table=True,
    )
    markdown_string = """This page is an example of how to display a dataframe
with a hierarchy. The positions used are fake.

You can:

- Change the grouping columns
- Select *simple* or *advanced* javascript grid filtering.
    * *simple* guesses where to use your filtering.
    * *advanced* uses only the column specified.
    * See more [notes below](#javascript-filtering-and-querying).
- Refine (reduce) the data using a pandas query.
    * Standard pandas query syntax can be used.
    * In addition:
        * Any part of line can be commented out using `#` character.
        * Query can be split over multiple lines.
    * Note that total line will reflect only the rows that are left after
      the query is run.

## Javascript Filtering and Querying
There is a difference between filtering on the grid itself and applying a
query.

- Filtering in the grid just changes what rows are being shown.
    * This is done entirely in javascript on your browser
        * The filtering is **not** saved in the URL and cannot easily be
          shared.
    * The total line will not change regardless of what filtering in the
      grid is used.
- Applying a query will change what data is considered.
    * This is done on the server side.
        * The query being used will be saved in the URL (so one can share it)
    * This will reduce the number of rows that are then rolled up and will
      affect the total line.
"""

    query_examples = """
## Some possible queries to try:

### Only take `ABD` and `ACK` underlying symbols.
If `#` character is removed, this will also only look at `DELTA` account.

```python
USym in ["ABD", "ACK"]
# and Account in ["DELTA"]
```

### Only take underlying symbols that start with `A` or `B`
```python
USym.str.startswith("A") or USym.str.startswith("B")
```

### Only take underlying symbols using regex
This only takes rows with underlying symbols that have an `A` or `B` in them.
```python
USym.str.contains("[AB]")
```
"""

    return FlapiPage(
        title="Position Grid Endpoint",
        objects=[
            MarkdownComponent(text=markdown_string),
            form,
            HtmlComponent(html=f"""<P>Query used: <tt>{query}</tt>""")
            if query.strip()
            else None,
            frame_ject,
            MarkdownComponent(text=query_examples),
        ],
    )
