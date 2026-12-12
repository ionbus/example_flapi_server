"""app.py

Main entry point for running the Example Flapi Server.
"""

from __future__ import annotations

import sys

from ionbus_flapi import get_flapi, initialize, register_endpoint_group, serve


if __name__ == "__main__":
    if len(sys.argv) < 2:  # noqa: PLR2004
        raise RuntimeError("Must provide .yaml config file")
    config_name = sys.argv[1]
    initialize(config_name)

    #################################
    # import endpoint modules here ##
    #################################
    import APIs.endpoints
    import Forms.endpoints
    import Grids.endpoints
    import Layout.endpoints
    import LiveData.endpoints
    import Plots.endpoints

    ##########################################
    # Call initialization of endpoints here ##
    ##########################################
    register_endpoint_group(
        APIs.endpoints.initialize,
        APIs.endpoints.MODULE_NAME,
        APIs.endpoints.HTML_DESCRIPTION,
    )
    if get_flapi().supports_dash:
        import Dash.endpoints

        register_endpoint_group(
            Dash.endpoints.initialize,
            Dash.endpoints.MODULE_NAME,
            Dash.endpoints.HTML_DESCRIPTION,
        )
    register_endpoint_group(
        Forms.endpoints.initialize,
        Forms.endpoints.MODULE_NAME,
        Forms.endpoints.HTML_DESCRIPTION,
    )
    register_endpoint_group(
        Grids.endpoints.initialize,
        Grids.endpoints.MODULE_NAME,
        Grids.endpoints.HTML_DESCRIPTION,
    )
    register_endpoint_group(
        Layout.endpoints.initialize,
        Layout.endpoints.MODULE_NAME,
        Layout.endpoints.HTML_DESCRIPTION,
    )
    register_endpoint_group(
        LiveData.endpoints.initialize,
        LiveData.endpoints.MODULE_NAME,
        LiveData.endpoints.HTML_DESCRIPTION,
    )
    register_endpoint_group(
        Plots.endpoints.initialize,
        Plots.endpoints.MODULE_NAME,
        Plots.endpoints.HTML_DESCRIPTION,
    )

    # start up server
    serve()
