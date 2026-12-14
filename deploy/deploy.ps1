param(
    [Parameter(Mandatory = $true)][ValidateSet('staging', 'production')][string]$Environment,
    [Parameter(Mandatory = $true)][string]$ImageRef,
    [Parameter(Mandatory = $true)][string]$Version,
    [Parameter(Mandatory = $true)][string]$Commit
)

$ErrorActionPreference = 'Stop'
$overlay = if ($Environment -eq 'staging') { 'compose.staging.yaml' } else { 'compose.production.yaml' }
$project = "team6-$Environment"
$port = if ($Environment -eq 'staging') { 5001 } else { 5000 }
$env:IMAGE_REF = $ImageRef
$env:APP_VERSION = $Version
$env:APP_COMMIT = $Commit
$env:APP_ENV = $Environment
$env:HOST_PORT = "$port"
$env:STAGING_PORT = '5001'
$env:PRODUCTION_PORT = '5000'
$env:FAULT_INJECTION_ENABLED = if ($Environment -eq 'staging') { 'true' } else { 'false' }
$compose = @('compose', '--project-name', $project, '-f', 'compose.yaml', '-f', $overlay)

Write-Host "Pulling immutable release artifact: $ImageRef"
& docker @compose pull web
if ($LASTEXITCODE -ne 0) { throw 'Image pull failed.' }

Write-Host "Deploying $Environment with recreate strategy."
& docker @compose up -d --no-build --force-recreate --remove-orphans web
if ($LASTEXITCODE -ne 0) { throw 'Compose deployment failed.' }

$baseUrl = "http://127.0.0.1:$port"
$ready = $false
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    try {
        $probe = Invoke-RestMethod -Uri "$baseUrl/ready" -TimeoutSec 3
        if ($probe.status -eq 'ready') { $ready = $true; break }
    } catch { Start-Sleep -Seconds 2 }
}
if (-not $ready) { throw 'Readiness smoke test failed.' }

$versionInfo = Invoke-RestMethod -Uri "$baseUrl/version" -TimeoutSec 5
if ($versionInfo.version -ne $Version -or $versionInfo.commit -ne $Commit) {
    throw "Version smoke test mismatch: got $($versionInfo.version) / $($versionInfo.commit)."
}
$transaction = Invoke-RestMethod -Method Post -Uri "$baseUrl/ops/smoke" -TimeoutSec 10
if ($transaction.status -ne 'ok' -or $transaction.transaction -ne 'loan-return-roundtrip') {
    throw 'Business transaction smoke test failed.'
}

Write-Host "Deployment smoke tests passed: $Environment $Version ($Commit) at $baseUrl"
Write-Host "Artifact: $ImageRef"
