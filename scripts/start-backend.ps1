$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$healthUrl = "http://127.0.0.1:8000/api/v1/health"

try {
    $health = Invoke-RestMethod -Uri $healthUrl -TimeoutSec 2
    if ($health.service -eq "atbridge-loan-api") {
        Write-Output "Atbridge backend is already running at http://localhost:8000"
        exit 0
    }
} catch {
    # No Atbridge API is responding yet; continue with the port check.
}

$listener = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
    Select-Object -First 1
if ($listener) {
    throw "Port 8000 is already in use by PID $($listener.OwningProcess). Stop that service or use another API port."
}

Push-Location (Join-Path $projectRoot "backend")
try {
    python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
} finally {
    Pop-Location
}
