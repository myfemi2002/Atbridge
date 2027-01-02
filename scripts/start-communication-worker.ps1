$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$backendRoot = Join-Path $projectRoot "backend"

Push-Location $backendRoot
try {
    python -m app.communication_worker --interval 30
} finally {
    Pop-Location
}
