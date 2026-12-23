# Ionbus Flapi example server

To try the examples, use the installer included in Ionbus Flapi. It fetches the
endpoint code, data, styles and JavaScript libraries for you. Use a release
that includes the `--example` option.

```bash
python -m pip install "ionbus-flapi[example]"
python -m ionbus_flapi.setup_project my_demo --example
cd my_demo
python app.py config/local.yaml
```

Open [the example directory](http://127.0.0.1:5080/Example_Flapi/) to explore
APIs, Dash, forms, grids, layouts, live data and plots. The generated server
uses FastAPI and listens on the local machine. Setup requires internet access
to GitHub and the npm registry. No Git checkout or Node.js installation is
required.

To use a particular example revision, add `--ref TAG_OR_COMMIT` to the setup
command. Use a new destination each time. The installer leaves existing
directories untouched.
