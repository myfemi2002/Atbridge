[CmdletBinding()]
param(
    [string]$PostgresBin = "C:\Program Files\PostgreSQL\18\bin",
    [string]$PgHost = "localhost",
    [int]$Port = 5432,
    [string]$User = "atbridge_app",
    [string]$Database = "atbridge_staging",
    [string]$OutputRoot = "backups",
    [string]$DocumentStorage = "backend\private_uploads"
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$dumpTool = Join-Path $PostgresBin "pg_dump.exe"
if (-not (Test-Path $dumpTool)) { throw "pg_dump.exe was not found under $PostgresBin." }
if ($Database -notmatch '^atbridge_(test|uat|staging)(?:_[a-z0-9-]+)?$') { throw "Refusing backup target '$Database'. Use an explicitly non-production database." }

$outputPath = [IO.Path]::GetFullPath((Join-Path $projectRoot $OutputRoot))
New-Item -ItemType Directory -Force -Path $outputPath | Out-Null
$backupId = [DateTime]::UtcNow.ToString("yyyyMMdd-HHmmssZ")
$backupDirectory = Join-Path $outputPath "atbridge-$Database-$backupId"
New-Item -ItemType Directory -Path $backupDirectory | Out-Null
$dumpPath = Join-Path $backupDirectory "database.dump"

& $dumpTool --no-password --format=custom --no-owner --host=$PgHost --port=$Port --username=$User --dbname=$Database --file=$dumpPath
if ($LASTEXITCODE -ne 0) { Remove-Item -LiteralPath $backupDirectory -Recurse -Force; throw "Database backup failed. Configure .pgpass/PGPASSFILE; passwords are never accepted in this script." }

$artifacts = @(@{ name = "database.dump"; path = "database.dump"; sha256 = (Get-FileHash -LiteralPath $dumpPath -Algorithm SHA256).Hash; bytes = (Get-Item -LiteralPath $dumpPath).Length })
$docPath = [IO.Path]::GetFullPath((Join-Path $projectRoot $DocumentStorage))
if (Test-Path $docPath) {
    $docItems = @(Get-ChildItem -LiteralPath $docPath -Force)
    if ($docItems.Count -gt 0) {
        $documentArchive = Join-Path $backupDirectory "private-documents.zip"
        Compress-Archive -Path (Join-Path $docPath '*') -DestinationPath $documentArchive -CompressionLevel Optimal
        $artifacts += @{ name = "private-documents.zip"; path = "private-documents.zip"; sha256 = (Get-FileHash -LiteralPath $documentArchive -Algorithm SHA256).Hash; bytes = (Get-Item -LiteralPath $documentArchive).Length }
    }
}

$manifest = [ordered]@{ backup_id = $backupId; created_at_utc = [DateTime]::UtcNow.ToString("o"); database = $Database; host = $PgHost; port = $Port; schema_revision = "see alembic_version in restored database"; artifacts = $artifacts }
$manifestPath = Join-Path $backupDirectory "manifest.json"
$manifest | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $manifestPath -Encoding UTF8
Write-Output "Backup created at $backupDirectory"
Write-Output "Verify with scripts\verify-backup.ps1 -BackupDirectory '$backupDirectory'"
