$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$frontendUrl = "http://127.0.0.1:5173"

try {
    $response = Invoke-WebRequest -Uri $frontendUrl -UseBasicParsing -TimeoutSec 2
    if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
        Write-Output "Atbridge frontend is already running at http://127.0.0.1:5173"
        exit 0
    }
} catch {
    # The frontend is not responding; continue with the port check.
}

$listener = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue |
    Select-Object -First 1
if ($listener) {
    throw "Port 5173 is already in use by PID $($listener.OwningProcess). Stop that service or use another frontend port."
}

Push-Location (Join-Path $projectRoot "frontend")
try {
    npm.cmd run dev
} finally {
    Pop-Location
}
