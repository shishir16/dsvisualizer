# Build dsvisualizer Windows executable with PyInstaller
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

if (-not (Test-Path "venv\Scripts\python.exe")) {
    Write-Host "Creating venv..."
    python -m venv venv
}

& "venv\Scripts\pip.exe" install -r requirements.txt

$PyInstaller = "venv\Scripts\pyinstaller.exe"
& $PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --name "DataSetVisualizer" `
    --paths "$Root" `
    --hidden-import pyreadstat `
    --collect-all pyreadstat `
    "$Root\run.py"

Write-Host ""
Write-Host "Done. Executable: $Root\dist\DataSetVisualizer\DataSetVisualizer.exe"
Write-Host "(one-folder build; copy the whole DataSetVisualizer folder to distribute)"