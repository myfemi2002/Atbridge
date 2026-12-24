[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$BackupDirectory,
    [Parameter(Mandatory = $true)][string]$TargetDatabase,
    [string]$PostgresBin = "C:\Program Files\PostgreSQL\18\bin",
    [string]$PgHost = "localhost",
    [int]$Port = 5432,
    [string]$User = "atbridge_app",
    [string]$DocumentRestoreRoot = "restored-private-storage",
    [switch]$ConfirmRestore
)

$ErrorActionPreference = "Stop"
if (-not $ConfirmRestore) { throw "Restoration is destructive to the target database. Re-run with -ConfirmRestore after creating an isolated empty target." }
if ($TargetDatabase -notmatch '^atbridge_(test|uat|staging)(?:_[a-z0-9-]+)?$' -or $TargetDatabase -match '(prod|production|dev)$') { throw "Refusing target '$TargetDatabase'. Restore only into an isolated test/UAT/staging database." }
$directory = [IO.Path]::GetFullPath($BackupDirectory)
$manifestPath = Join-Path $directory "manifest.json"
$dumpPath = Join-Path $directory "database.dump"
if (-not (Test-Path $manifestPath) -or -not (Test-Path $dumpPath)) { throw "A verified backup directory with manifest.json and database.dump is required." }

& (Join-Path $PSScriptRoot "verify-backup.ps1") -BackupDirectory $directory -PostgresBin $PostgresBin
& (Join-Path $PostgresBin "pg_restore.exe") --no-password --exit-on-error --no-owner --host=$PgHost --port=$Port --username=$User --dbname=$TargetDatabase $dumpPath
if ($LASTEXITCODE -ne 0) { throw "PostgreSQL restore failed. The target was not intentionally dropped or cleaned." }

$archive = Join-Path $directory "private-documents.zip"
if (Test-Path $archive) {
    $restoreRoot = [IO.Path]::GetFullPath($DocumentRestoreRoot)
    if (Test-Path $restoreRoot) { throw "Refusing to overwrite existing document restore path: $restoreRoot" }
    New-Item -ItemType Directory -Path $restoreRoot | Out-Null
    Expand-Archive -LiteralPath $archive -DestinationPath $restoreRoot
}
Write-Output "Restore completed into isolated database '$TargetDatabase'. Run Alembic/schema and financial verification before using it."
