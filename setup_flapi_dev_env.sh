#!/usr/bin/env bash
# Setup script for pixi_313_flappy_dev environment
# Installs all dependencies for local ionbus_flapi development

set -euo pipefail

ENVNAME="pixi_313_flappy_dev"
IONBUS_CHANNEL="https://conda.anaconda.org/ionbus/"

echo "Creating Pixi environment: $ENVNAME"
echo "==========================================="

# Create the base environment with conda packages
~/bin/python_env_management/setup_new_pixi_env.sh "$ENVNAME" \
  python=3.13 \
  pandas=2.2 \
  backports.strenum \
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
  typing_extensions \
  uvicorn \
  waitress=2 \
  pyyaml \
  cryptography \
  eval-type-backport

echo ""
echo "Adding ionbus channel and packages..."
echo "==========================================="

# Activate the environment (no cd needed after activate-env)
source ~/bin/python_env_management/activate_env.sh "$ENVNAME"

# Add ionbus channel to the project
pixi project channel add "$IONBUS_CHANNEL"

# Install ionbus-utils from ionbus channel
pixi add ionbus-utils

# Install PyPI packages
pixi add --pypi flask-sock simple-websocket wsproto

echo ""
echo "✓ Environment setup complete!"
echo ""
echo "To activate the environment later, use:"
echo "  activate-env $ENVNAME"
echo ""
echo "To run Python directly from this machine:"
echo "  ~/bin/python_env_management/run_env.sh $ENVNAME python script.py"
