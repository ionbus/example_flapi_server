# Ionbus Flapi example server

Ionbus Flapi includes the example code and sample data. To create a writable
copy and download the browser libraries from npm, choose a new directory.

```bash
python -m pip install "ionbus-flapi[example]"
python -m ionbus_flapi.setup_project my_demo --example
cd my_demo
python app.py config/local.yaml
```

Open [the example directory](http://127.0.0.1:5080/Example_Flapi/) to explore
APIs, Dash, forms, grids, layouts, live data and plots. The generated server
uses FastAPI and listens on the local machine. You can read the
examples in `ionbus_flapi/examples` without downloading anything.

## Developing in this checkout

With the example dependencies installed, run these commands from the repository
root on macOS, Windows or Linux.

```bash
git submodule update --init
python -m ionbus_flapi.link_examples
python app.py config/robyn.yaml
```

The Robyn config requires Robyn. You can also use `config/windows_fastapi.yaml`
or `config/macos_fastapi.yaml` with FastAPI.

The launcher and tests also run the link setup automatically. Run the script
directly if you want the folders available in your editor before startup.
It links each endpoint group and `sampleData` to `ionbus_flapi/examples`.
The checkout keeps its own launcher, server configs and static assets.

- macOS and Linux use relative directory symlinks.
- Windows tries native symlinks first and falls back to directory junctions.
  For native links, run the script once in an elevated terminal or enable
  Developer Mode before the first run. Run the server normally afterward.
- Existing correct links are reused. If a directory is in the way, inspect it
  and move it aside before retrying. This can happen after upgrading a checkout
  that still contains Python cache directories.

Git ignores these local links. Edits through them change the files in the
submodule. Commit and push changes in `ionbus_flapi` first, then commit the
updated submodule reference in this repository. After testing new browser
library versions, copy `static/flapi-assets/versions.json` to
`ionbus_flapi/examples/asset_versions.json` to ship those versions with the demo.
