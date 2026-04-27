"""LiveData endpoint pages

LiveData/live_prices
    A page showing live-updating stock prices using Server-Sent Events.
    Demonstrates EventStreamManager for real-time data streaming.

LiveData/l2_book
    A page showing live L2 order book data for BTCUSD.
"""

from __future__ import annotations

import datetime as dt
import gzip
import pickle
import random
import threading
import time
from pathlib import Path

from ionbus_utils.logging_utils import logger

import pandas as pd

from ionbus_flapi import (
    EventStreamManager,
    EventStreamTypes,
    FlapiPage,
    FrameComponent,
    HtmlComponent,
    get_flapi,
    is_shutting_down,
    register_endpoint,
    register_shutdown_callback,
)

MODULE_NAME = "LiveData"
HTML_DESCRIPTION = """<li>Live data streaming with Server-Sent Events.</li>
"""

# Module-level state for live_prices
_esm: EventStreamManager | None = None
_data_thread: threading.Thread | None = None

# Module-level state for L2 book
_l2_esm: EventStreamManager | None = None
_l2_data_thread: threading.Thread | None = None
_l2_data: dict | None = None

# Simulated stock prices
_stock_prices = {
    "AAPL": 175.50,
    "MSFT": 378.25,
    "GOOGL": 141.80,
    "AMZN": 178.90,
    "TSLA": 248.50,
}


def _on_subscribe(tickers) -> None:
    """Called when new tickers are subscribed."""
    logger.info(f"LiveData: Subscribed to {list(tickers)}")


def _on_unsubscribe(tickers) -> None:
    """Called when tickers are unsubscribed."""
    logger.info(f"LiveData: Unsubscribed from {list(tickers)}")


def _cleanup() -> None:
    """Cleanup function called on server shutdown."""
    logger.info("LiveData: Shutting down data threads...")
    # Note: is_shutting_down() is already True when this callback runs
    if _data_thread and _data_thread.is_alive():
        _data_thread.join(timeout=2.0)
    if _l2_data_thread and _l2_data_thread.is_alive():
        _l2_data_thread.join(timeout=2.0)
    logger.info("LiveData: Cleanup complete.")


def _data_generation_thread() -> None:
    """Background thread that generates live price updates."""
    while not is_shutting_down():
        if _esm is None or not _esm.has_subscriptions():
            time.sleep(0.5)
            continue

        now = dt.datetime.now()

        # Update prices with random walk
        rows = []
        for ticker, price in _stock_prices.items():
            change = random.gauss(0, 0.5)
            new_price = max(1.0, price + change)
            _stock_prices[ticker] = new_price
            pct_change = (change / price) * 100
            rows.append({
                "ticker": ticker,
                "price": round(new_price, 2),
                "change": round(change, 2),
                "pct": round(pct_change, 2),
            })

        # Create grid update message (GridName must match FrameComponent name)
        grid_msg = {
            "MessageType": "grid",
            "GridName": "LivePrices",
            "UpdateId": "ticker",
            "Rows": rows,
        }

        # Create timestamp update message
        ts_msg = {
            "MessageType": "div",
            "DivId": "lastUpdate",
            "Html": f"Last Updated: {now.strftime('%H:%M:%S.%f')[:-4]}",
        }

        # Broadcast to all subscribers
        _esm.broadcast_event("prices", [grid_msg, ts_msg])

        time.sleep(0.5)  # Update every 500ms


def initialize() -> None:
    """Initialize LiveData Endpoints."""
    global _esm, _data_thread, _l2_esm, _l2_data_thread, _l2_data

    flapi_app = get_flapi()

    # ===================
    # Live Prices Setup
    # ===================
    _esm = EventStreamManager(
        "LiveData",
        modes=EventStreamTypes.GRID | EventStreamTypes.DIV,
        subscribe_func=_on_subscribe,
        unsubscribe_func=_on_unsubscribe,
        include_pause=True,
    )
    _esm.register(flapi_app)

    _data_thread = threading.Thread(target=_data_generation_thread, daemon=True)
    _data_thread.start()
    logger.info("LiveData: Started price data thread")

    register_endpoint(
        MODULE_NAME,
        "live_prices",
        live_prices_endpoint,
        ep_description="Live updating stock prices using SSE.",
    )

    # ===================
    # L2 Order Book Setup
    # ===================
    # Load L2 data
    l2_path = Path("sampleData/l2Frames.pkl.gz")
    if not l2_path.exists():
        raise FileNotFoundError(f"L2 data file not found at {l2_path}")

    with gzip.open(l2_path, "rb") as f:
        loaded_data = pickle.load(f)
    _l2_data = loaded_data
    logger.info(f"LiveData: Loaded L2 data with {len(loaded_data)} frames")

    _l2_esm = EventStreamManager(
        "L2Book",
        modes=EventStreamTypes.GRID | EventStreamTypes.DIV,
        subscribe_func=_on_subscribe,
        unsubscribe_func=_on_unsubscribe,
        include_pause=True,
    )
    _l2_esm.register(flapi_app)

    _l2_data_thread = threading.Thread(
        target=_l2_data_generation_thread, daemon=True
    )
    _l2_data_thread.start()
    logger.info("LiveData: Started L2 data thread")

    register_endpoint(
        MODULE_NAME,
        "l2_book",
        l2_book_endpoint,
        ep_description="Live L2 order book for BTCUSD.",
    )

    # Register cleanup
    register_shutdown_callback(_cleanup)


def live_prices_endpoint() -> FlapiPage:
    """Display live updating stock prices."""
    if _esm is None:
        return FlapiPage(
            title="Live Prices",
            objects=[HtmlComponent(html="<h2>Error: ESM not initialized</h2>")],
        )

    # Create empty DataFrame with correct columns for initial grid
    # Grid name must match GridName in broadcast_event ("LivePrices")
    initial_df = pd.DataFrame(columns=["ticker", "price", "change", "pct"])
    grid = FrameComponent(
        frame=initial_df,
        name="LivePrices",
        sortable=True,
        format_dict={
            "ticker": {"width": 70},
            "price": {"width": 80, "cellsformat": "D2"},
            "change": {"width": 80, "cellsformat": "D2"},
            "pct": {"name": "% Change", "width": 80, "cellsformat": "D2"},
        },
        format_number_tuples=[
            ('column === "change" || column === "pct"', "greencell"),
        ],
    )

    return FlapiPage(
        title="Live Prices",
        stream=(_esm, "prices"),
        objects=[
            HtmlComponent(html="<h2>Live Stock Prices</h2>"),
            HtmlComponent(
                html="<p>Real-time data streaming using Server-Sent Events.</p>"
            ),
            HtmlComponent(html='<div id="lastUpdate">Last Updated: --</div>'),
            grid,
        ],
    )


# =============================================================================
# L2 Order Book Endpoint
# =============================================================================


def _l2_data_generation_thread() -> None:
    """Background thread that streams L2 order book data."""
    if _l2_data is None:
        raise RuntimeError("L2 data thread started but _l2_data is None")

    while not is_shutting_down():
        if _l2_esm is None or not _l2_esm.has_subscriptions():
            time.sleep(0.1)
            continue

        now = dt.datetime.now()
        key = (now.second, now.microsecond // 100_000)

        if (df := _l2_data.get(key)) is None:
            time.sleep(0.1)
            continue

        # Create grid update message (GridName must match FrameComponent name)
        grid_msg = {
            "MessageType": "grid",
            "GridName": "L2Book",
            "UpdateId": "level",
            "Rows": df.to_dict(orient="records"),
        }

        # Create timestamp update message
        ts_msg = {
            "MessageType": "div",
            "DivId": "l2LastUpdate",
            "Html": f"Last Updated: {now.strftime('%H:%M:%S.%f')[:-5]}",
        }

        _l2_esm.broadcast_event("btcusd", [grid_msg, ts_msg])
        time.sleep(0.1)  # 100ms updates


def l2_book_endpoint() -> FlapiPage:
    """Display live L2 order book for BTCUSD."""
    if _l2_esm is None:
        err_html = "<h2>Error: L2 ESM not initialized</h2>"
        return FlapiPage(
            title="L2 Order Book",
            objects=[HtmlComponent(html=err_html)],
        )

    # Create empty DataFrame for initial grid (name must match GridName)
    cols = [
        "level", "bid_cum", "bid_size", "bid_price",
        "ask_price", "ask_size", "ask_cum",
    ]
    initial_df = pd.DataFrame(columns=cols)
    grid = FrameComponent(
        frame=initial_df,
        name="L2Book",
        sortable=False,
        format_dict={
            "level": {"name": "L", "width": 30},
            "bid_cum": {"name": "Bid Sum", "width": 80, "cellsformat": "D0"},
            "bid_size": {"name": "Bid Size", "width": 80, "cellsformat": "D0"},
            "bid_price": {"name": "Bid", "width": 90, "cellsformat": "D2"},
            "ask_price": {"name": "Ask", "width": 90, "cellsformat": "D2"},
            "ask_size": {"name": "Ask Size", "width": 80, "cellsformat": "D0"},
            "ask_cum": {"name": "Ask Sum", "width": 80, "cellsformat": "D0"},
        },
        format_tuples=[
            ('column === "level"', "levelcell"),
            ('column.startsWith("bid")', "bidcell"),
            ('column.startsWith("ask")', "askcell"),
        ],
    )

    # Custom CSS for L2 colors (could also use FlapiPage css parameter)
    l2_css = {
        ".bidcell": {"background-color": "#add8e6 !important"},
        ".askcell": {"background-color": "#ffc0cb !important"},
        ".levelcell": {
            "background-color": "#e0e0e0 !important",
            "font-weight": "bold",
        },
    }

    return FlapiPage(
        title="L2 Order Book",
        stream=(_l2_esm, "btcusd"),
        css=l2_css,
        objects=[
            HtmlComponent(html="<h2>BTCUSD Level 2 Order Book</h2>"),
            HtmlComponent(
                html="<p>Live order book data replayed from Binance.</p>"
            ),
            HtmlComponent(html='<div id="l2LastUpdate">Last Updated: --</div>'),
            grid,
        ],
    )
