# Install the project venv and put `doctk` on PATH.
# Run once from the project (or anywhere):  .\scripts\install.ps1

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path $PSScriptRoot -Parent
Set-Location $projectRoot

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Error "uv is not on PATH. Install it from https://docs.astral.sh/uv/ then re-run this script."
}

# Documents/ is often OneDrive-backed; hardlinks fail there.
$env:UV_LINK_MODE = "copy"

Write-Host "Syncing project environment..."
uv sync --extra dev

Write-Host "Installing doctk as a uv tool (editable)..."
uv tool install --editable --force .

$binDir = Join-Path $env:USERPROFILE ".local\bin"
$doctkCmd = Get-Command doctk -ErrorAction SilentlyContinue
if (-not $doctkCmd) {
    $exe = Join-Path $binDir "doctk.exe"
    if (Test-Path $exe) {
        Write-Host ""
        Write-Host "doctk is installed at: $exe"
        Write-Host "That folder is not on PATH in this session."
        Write-Host "Run this, then open a new terminal:"
        Write-Host "  uv tool update-shell"
        Write-Host ""
        Write-Host "Or add this folder to PATH:"
        Write-Host "  $binDir"
    } else {
        Write-Host "uv tool install finished, but doctk.exe was not found."
        Write-Host "Try: uv tool run doctk --help"
    }
} else {
    Write-Host ""
    Write-Host "doctk is on PATH: $($doctkCmd.Source)"
    Write-Host "Try:  doctk --help"
}

Write-Host ""
Write-Host "In this repo you can also run:"
Write-Host "  uv run doctk --help"
Write-Host "  uv run pytest"
