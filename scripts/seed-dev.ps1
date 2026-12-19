$projectRoot = Split-Path -Parent $PSScriptRoot
Push-Location (Join-Path $projectRoot "backend")
try { python -m app.seed } finally { Pop-Location }
