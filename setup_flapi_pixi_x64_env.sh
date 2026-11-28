#!/usr/bin/env bash
set -euo pipefail

ENVNAME="${1:-pixi_312_flappy_x64}"
IONBUS_CHANNEL="https://conda.anaconda.org/ionbus/"

echo "Creating Pixi x64 environment: $ENVNAME"
echo "======================================="

~/bin/python_env_management/setup_new_pixi_env.sh "$ENVNAME" x64 \
  python=3.12 \
  pandas=2.2 \
  backports.strenum \
  python-build \
  conda-build \
  anaconda-client \
  dash=2.14 \
  duckdb=1 \
  a2wsgi \
  fastapi \
  flask=3 \
  ipython \
  markdown \
  matplotlib=3.8 \
  openpyxl=3.1 \
  plotly \
  pyarrow \
  pydantic-settings \
  pygments \
  pytest \
  python-multipart \
  twine \
  typing_extensions \
  uvicorn \
  waitress=2 \
  pyyaml \
  cryptography \
  eval-type-backport

cd "$HOME/pixi_projects/$ENVNAME"
pixi project channel add "$IONBUS_CHANNEL"
pixi add ionbus-utils
pixi add --pypi flask-sock simple-websocket wsproto

echo
echo "Environment setup complete."
echo "Run commands with:"
echo "  ~/bin/python_env_management/run_env.sh $ENVNAME python -m pytest -q"
