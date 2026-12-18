param(
    [Parameter(Mandatory = $true)][ValidateSet('backup', 'restore')][string]$Action,
    [Parameter(Mandatory = $true)][ValidateSet('staging', 'production')][string]$Environment,
    [string]$BackupFile
)

$ErrorActionPreference = 'Stop'
$overlay = if ($Environment -eq 'staging') { 'compose.staging.yaml' } else { 'compose.production.yaml' }
$project = "team6-$Environment"
$port = if ($Environment -eq 'staging') { '5001' } else { '5000' }
$env:HOST_PORT = $port
$env:APP_ENV = $Environment
$compose = @('compose', '--project-name', $project, '-f', 'compose.yaml', '-f', $overlay)
$root = Split-Path -Parent $PSScriptRoot
$backupDir = Join-Path $root 'backups'
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

if ($Action -eq 'backup') {
    $fileName = "${Environment}-$(Get-Date -Format 'yyyyMMdd-HHmmss').sqlite3"
    $target = Join-Path $backupDir $fileName
    $container = (& docker @compose ps -q web).Trim()
    if (-not $container) { throw "No running $Environment container found." }
    & docker @compose exec -T web python -m app.ops backup /data/loans.sqlite3 /tmp/backup.sqlite3
    if ($LASTEXITCODE -ne 0) { throw 'SQLite backup or integrity check failed.' }
    & docker cp "${container}:/tmp/backup.sqlite3" $target
    if ($LASTEXITCODE -ne 0) { throw 'Could not copy backup from the container.' }
    Write-Host "Backup created and integrity-checked: $target"
    return
}

if (-not $BackupFile) { throw 'For restore, provide -BackupFile with a backup path.' }
$source = (Resolve-Path -LiteralPath $BackupFile).Path
$container = (& docker @compose ps -q web).Trim()
if (-not $container) { throw "No $Environment container found; deploy the environment first." }
$inspection = (& docker inspect $container | ConvertFrom-Json)[0]
$volume = ($inspection.Mounts | Where-Object Destination -eq '/data' | Select-Object -First 1).Name
$image = $inspection.Config.Image
if (-not $volume -or -not $image) { throw 'Could not identify the persistent volume and deployed image.' }
$release = Invoke-RestMethod -Uri $(if ($Environment -eq 'staging') { 'http://127.0.0.1:5001/version' } else { 'http://127.0.0.1:5000/version' }) -TimeoutSec 5

& docker @compose stop web
if ($LASTEXITCODE -ne 0) { throw 'Could not stop the application before restore.' }
$restoreContainer = (& docker create --mount "type=volume,source=$volume,target=/data" --entrypoint python $image -m app.ops restore /tmp/backup.sqlite3 /data/loans.sqlite3).Trim()
if ($LASTEXITCODE -ne 0 -or -not $restoreContainer) { throw 'Could not create the restore helper container.' }
& docker cp $source "${restoreContainer}:/tmp/backup.sqlite3"
if ($LASTEXITCODE -ne 0) {
    & docker rm $restoreContainer | Out-Null
    throw 'Could not copy the backup into the restore helper container.'
}
& docker start --attach $restoreContainer
$restoreExitCode = $LASTEXITCODE
& docker rm $restoreContainer | Out-Null
if ($restoreExitCode -ne 0) { throw 'Restore or SQLite integrity check failed.' }
$env:IMAGE_REF = $image
$env:APP_VERSION = $release.version
$env:APP_COMMIT = $release.commit
$env:APP_ENV = $Environment
$env:HOST_PORT = if ($Environment -eq 'staging') { '5001' } else { '5000' }
$env:FAULT_INJECTION_ENABLED = if ($Environment -eq 'staging') { 'true' } else { 'false' }
& docker @compose up -d --no-build web
if ($LASTEXITCODE -ne 0) { throw 'Could not restart application after restore.' }
Write-Host "Restore completed from $source. Verify /ready and the expected record before closing the drill."
