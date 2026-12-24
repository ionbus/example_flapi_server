"""Prepare the checkout before tests import endpoint groups."""

from pathlib import Path

from ionbus_flapi.link_examples import ensure_links

ensure_links(Path(__file__).resolve().parents[1])
