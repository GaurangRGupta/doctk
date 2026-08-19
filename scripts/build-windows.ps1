# Build a portable Windows x64 doctk.exe for GitHub Releases / winget.
# Run from the repo:  .\scripts\build-windows.ps1

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path $PSScriptRoot -Parent
Set-Location $projectRoot

$env:UV_LINK_MODE = "copy"

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Error "uv is not on PATH."
}

uv sync --extra dev

$version = (uv run python -c "from doctk import __version__; print(__version__)").Trim()
if (-not $version) {
    Write-Error "Could not read doctk.__version__"
}

$helper = Join-Path $projectRoot "src\doctk\lo_helper.py"
if (-not (Test-Path $helper)) {
    Write-Error "Missing $helper"
}

$dist = Join-Path $projectRoot "dist"
New-Item -ItemType Directory -Path $dist -Force | Out-Null

Write-Host "Building doctk $version (one-file, x64)..."
uv run pyinstaller `
    --noconfirm `
    --clean `
    --onefile `
    --console `
    --name doctk `
    --add-data "$helper;." `
    --hidden-import docx `
    --hidden-import lxml `
    --hidden-import docxcompose `
    --hidden-import typer `
    --collect-data docx `
    --collect-submodules lxml `
    (Join-Path $projectRoot "src\doctk\__main__.py")

$built = Join-Path $dist "doctk.exe"
if (-not (Test-Path $built)) {
    Write-Error "PyInstaller did not produce $built"
}

$named = Join-Path $dist "doctk-$version-windows-x64.exe"
Copy-Item -Force $built $named

Write-Host ""
Write-Host "Built:"
Write-Host "  $built"
Write-Host "  $named"
Write-Host ""
Write-Host "Smoke:"
& $named --version
