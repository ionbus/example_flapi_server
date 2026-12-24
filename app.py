"""Run the bundled examples with this checkout's config and static files."""

import sys
from pathlib import Path

from ionbus_flapi import initialize, serve
from ionbus_flapi.examples.app import register_examples
from ionbus_flapi.link_examples import ensure_links

if __name__ == "__main__":
    if len(sys.argv) < 2:  # noqa: PLR2004
        raise RuntimeError("Must provide .yaml config file")
    ensure_links(Path(__file__).resolve().parent)
    initialize(sys.argv[1])
    register_examples()
    serve()
