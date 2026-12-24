[CmdletBinding()]
param(
    [string]$PostgresBin = "C:\Program Files\PostgreSQL\18\bin",
    [string]$PgHost = "localhost",
    [int]$Port = 5432,
    [string]$User = "atbridge_app",
    [string]$Database = "atbridge_test",
    [string]$Python = "python",
    [switch]$AllowExistingSchema
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$backendRoot = Join-Path $projectRoot "backend"
$psql = Join-Path $PostgresBin "psql.exe"
$pgIsReady = Join-Path $PostgresBin "pg_isready.exe"

if (-not (Test-Path $psql) -or -not (Test-Path $pgIsReady)) { throw "PostgreSQL client tools were not found under $PostgresBin." }
if ($Database -notmatch '^atbridge_(test|uat|staging)(?:_[a-z0-9-]+)?$') { throw "Refusing database '$Database'. Use an isolated atbridge_test, atbridge_uat or atbridge_staging database." }

& $pgIsReady -h $PgHost -p $Port
if ($LASTEXITCODE -ne 0) { throw "PostgreSQL is not accepting connections at $PgHost`:$Port." }

$tableCount = (& $psql -w -h $PgHost -p $Port -U $User -d $Database -At -c "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public';").Trim()
if ($LASTEXITCODE -ne 0) { throw "Could not authenticate to the isolated PostgreSQL database. Configure a secure .pgpass/PGPASSFILE entry; no password is accepted on the command line." }
if (-not $AllowExistingSchema -and [int]$tableCount -gt 0) { throw "Database '$Database' already contains $tableCount public tables. Use a fresh isolated database or pass -AllowExistingSchema for an upgrade test." }

$env:APP_ENV = "staging"
$env:DATABASE_URL = "postgresql+psycopg://${User}@${PgHost}:${Port}/${Database}"
$env:ALLOW_SQLITE_SMOKE = "false"

Push-Location $backendRoot
try {
    & $Python -m alembic -c alembic.ini upgrade head
    if ($LASTEXITCODE -ne 0) { throw "Alembic migration failed." }

    & $Python -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw "Backend PostgreSQL regression suite failed." }

    $schema = (& $psql -w -h $PgHost -p $Port -U $User -d $Database -At -c "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'; SELECT version_num FROM alembic_version;").Trim()
    if ($LASTEXITCODE -ne 0) { throw "PostgreSQL schema verification failed." }
    Write-Output "PostgreSQL validation passed for isolated database '$Database'."
    Write-Output $schema
} finally { Pop-Location }
