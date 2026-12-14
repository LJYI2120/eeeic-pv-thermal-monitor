$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$icon = Join-Path $root "assets\icon.ico"
$webDist = Join-Path $root "web\dist"
Push-Location $root
try {
    python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }
    python -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw "Tests failed." }
    python main.py --smoke-test
    if ($LASTEXITCODE -ne 0) { throw "Smoke test failed." }
    Push-Location "web"
    try {
        npm.cmd ci
        if ($LASTEXITCODE -ne 0) { throw "Frontend dependency installation failed." }
        npm.cmd run build
        if ($LASTEXITCODE -ne 0) { throw "Frontend build failed." }
    }
    finally {
        Pop-Location
    }
    python -m PyInstaller `
        --noconfirm `
        --clean `
        --onefile `
        --windowed `
        --name "EEEIC_PV_Thermal_Monitor" `
        --icon $icon `
        --add-data "$webDist;web_dist" `
        --distpath "dist" `
        --workpath "build" `
        --specpath "build" `
        "main.py"
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }
    Write-Host "Build complete: $root\dist\EEEIC_PV_Thermal_Monitor.exe"
}
finally {
    Pop-Location
}
