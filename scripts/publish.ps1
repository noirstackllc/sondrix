param([switch]$Upload)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
  python -m build
  python -m twine check dist/*
  if ($Upload) {
    if (-not $env:TWINE_PASSWORD) {
      throw 'Set TWINE_PASSWORD to a PyPI API token (TWINE_USERNAME defaults to __token__).'
    }
    if (-not $env:TWINE_USERNAME) { $env:TWINE_USERNAME = '__token__' }
    python -m twine upload dist/*
  } else {
    Write-Host 'Artifacts built in dist/. Run with -Upload to publish to PyPI.'
  }
} finally {
  Pop-Location
}
