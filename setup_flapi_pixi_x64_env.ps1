param(
  [string]$EnvName = "pixi_312_flappy_x64"
)

$ErrorActionPreference = "Stop"
$SetupScript = Join-Path $HOME "bin\python_env_management\setup-new-pixi-env.ps1"
$IonbusChannel = "https://conda.anaconda.org/ionbus/"

if (-not (Test-Path $SetupScript)) {
  throw "Could not find setup-new-pixi-env.ps1 at $SetupScript"
}

Write-Host "Creating Pixi x64 environment: $EnvName"
Write-Host "======================================="

& $SetupScript $EnvName x64 `
  python=3.12 `
  pandas=2.2 `
  backports.strenum `
  python-build `
  conda-build `
  anaconda-client `
  dash=2.14 `
  duckdb=1 `
  a2wsgi `
  fastapi `
  flask=3 `
  ipython `
  markdown `
  matplotlib=3.8 `
  openpyxl=3.1 `
  plotly `
  pyarrow `
  pydantic-settings `
  pygments `
  pytest `
  python-multipart `
  twine `
  typing_extensions `
  uvicorn `
  waitress=2 `
  pyyaml `
  cryptography `
  eval-type-backport
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$ProjectDir = Join-Path $HOME "pixi_projects\$EnvName"
Push-Location $ProjectDir
try {
  pixi project channel add $IonbusChannel
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

  pixi add ionbus-utils
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

  pixi add --pypi flask-sock simple-websocket wsproto
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
finally {
  Pop-Location
}

Write-Host ""
Write-Host "Environment setup complete."
Write-Host "Run commands with:"
Write-Host "  $HOME\bin\python_env_management\run-env.bat $EnvName python -m pytest -q"
