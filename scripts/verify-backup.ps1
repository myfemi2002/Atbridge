[CmdletBinding()]
param([Parameter(Mandatory = $true)][string]$BackupDirectory, [string]$PostgresBin = "C:\Program Files\PostgreSQL\18\bin")

$ErrorActionPreference = "Stop"
$directory = [IO.Path]::GetFullPath($BackupDirectory)
$manifestPath = Join-Path $directory "manifest.json"
if (-not (Test-Path $manifestPath)) { throw "Backup manifest not found: $manifestPath" }
$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
foreach ($artifact in $manifest.artifacts) {
    $path = Join-Path $directory $artifact.path
    if (-not (Test-Path $path)) { throw "Missing backup artifact: $($artifact.path)" }
    $hash = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
    if ($hash -ne $artifact.sha256) { throw "SHA-256 mismatch for $($artifact.path)" }
    if ([int64](Get-Item -LiteralPath $path).Length -ne [int64]$artifact.bytes) { throw "Size mismatch for $($artifact.path)" }
    if ($artifact.path -eq "database.dump") {
        $restoreTool = Join-Path $PostgresBin "pg_restore.exe"
        & $restoreTool --list $path | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "PostgreSQL dump catalogue validation failed." }
    }
}
Write-Output "Backup manifest, artifact hashes and PostgreSQL dump catalogue are valid: $directory"
