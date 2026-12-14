param(
    [Parameter(Mandatory = $true)][ValidateSet('staging', 'production')][string]$Environment,
    [Parameter(Mandatory = $true)][string]$KnownGoodImageRef,
    [Parameter(Mandatory = $true)][string]$Version,
    [Parameter(Mandatory = $true)][string]$Commit
)

$ErrorActionPreference = 'Stop'
Write-Host "Rollback is a redeploy of the known-good artifact; record detection and recovery times."
& "$PSScriptRoot/deploy.ps1" -Environment $Environment -ImageRef $KnownGoodImageRef -Version $Version -Commit $Commit
if ($LASTEXITCODE -ne 0) { throw 'Rollback deployment did not complete.' }
Write-Host 'Rollback verified by readiness, version, and business transaction smoke tests.'
