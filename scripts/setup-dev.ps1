param(
  [string]$BackendPython = "python"
)

$projectRoot = Split-Path -Parent $PSScriptRoot
$backendRoot = Join-Path $projectRoot "backend"
$frontendRoot = Join-Path $projectRoot "frontend"

if (-not (Test-Path (Join-Path $backendRoot ".env"))) {
  Copy-Item (Join-Path $backendRoot ".env.example") (Join-Path $backendRoot ".env")
}
Push-Location $backendRoot
try {
  & $BackendPython -m alembic -c alembic.ini upgrade head
} finally { Pop-Location }
Push-Location $frontendRoot
try { npm.cmd install } finally { Pop-Location }
