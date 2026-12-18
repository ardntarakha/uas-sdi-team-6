param(
    [Parameter(Mandatory = $true)][string]$BaseUrl,
    [ValidatePattern('^/')][string]$EndpointPath = '/health',
    [int]$Count = 100,
    [string]$OutputFile,
    [ValidateSet('local', 'staging', 'production')][string]$Environment = 'local',
    [string]$ContainerName
)

$ErrorActionPreference = 'Stop'
if ($Count -lt 100) { throw 'The project brief requires at least 100 valid requests.' }
$repoRoot = Split-Path -Parent $PSScriptRoot
$composeArgs = @('compose', '--project-directory', $repoRoot)
if ($Environment -eq 'staging') {
    $composeArgs += @('--project-name', 'team6-staging', '-f', (Join-Path $repoRoot 'compose.yaml'), '-f', (Join-Path $repoRoot 'compose.staging.yaml'))
} elseif ($Environment -eq 'production') {
    $composeArgs += @('--project-name', 'team6-production', '-f', (Join-Path $repoRoot 'compose.yaml'), '-f', (Join-Path $repoRoot 'compose.production.yaml'))
}
if ($ContainerName) {
    $containerOutput = [string](& docker inspect --format '{{.State.Running}}|{{.Id}}' $ContainerName)
    $dockerExitCode = $LASTEXITCODE
    $containerParts = $containerOutput.Trim().Split('|', 2)
    if (($null -ne $dockerExitCode -and $dockerExitCode -ne 0) -or $containerParts.Count -ne 2 -or $containerParts[0] -ne 'true') {
        throw "Container '$ContainerName' was not found or is not running."
    }
    $targetContainerId = $containerParts[1]
} else {
    $composeArgs += @('ps', '-q', 'web')
    $containerOutput = @(& docker @composeArgs)
    $dockerExitCode = $LASTEXITCODE
    $targetContainerId = ([string]($containerOutput | Select-Object -First 1)).Trim()
    if (($null -ne $dockerExitCode -and $dockerExitCode -ne 0) -or -not $targetContainerId) {
        throw "Could not find the web container for the '$Environment' Compose environment."
    }
}

$release = Invoke-RestMethod -Uri "$BaseUrl/version" -TimeoutSec 5
$requestUrl = "$($BaseUrl.TrimEnd('/'))$EndpointPath"
$latencies = [System.Collections.Generic.List[double]]::new()
$errors = 0
$timer = [System.Diagnostics.Stopwatch]::StartNew()
for ($i = 0; $i -lt $Count; $i++) {
    $requestTimer = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $null = Invoke-WebRequest -Uri $requestUrl -TimeoutSec 10 -UseBasicParsing
        $latencies.Add($requestTimer.Elapsed.TotalMilliseconds)
    } catch {
        $errors++
        $latencies.Add($requestTimer.Elapsed.TotalMilliseconds)
    }
}
$timer.Stop()
$ordered = @($latencies | Sort-Object)
$p95 = if ($ordered.Count) { $ordered[[Math]::Ceiling(0.95 * $ordered.Count) - 1] } else { 0 }
$stats = (& docker stats $targetContainerId --no-stream --format '{{.CPUPerc}}|{{.MemUsage}}' 2>$null | Select-Object -First 1)
$cpu = $null; $memory = $null
if ($stats -match '^([^|]+)\|(.+)$') { $cpu = $Matches[1]; $memory = $Matches[2] }
$result = [ordered]@{
    timestamp = (Get-Date).ToUniversalTime().ToString('o')
    commit = $release.commit
    version = $release.version
    environment = $Environment
    container_id = $targetContainerId
    url = $BaseUrl
    method = "GET $EndpointPath"
    request_count = $Count
    concurrency = 1
    successful = $Count - $errors
    errors = $errors
    error_rate_percent = [Math]::Round(100 * $errors / $Count, 2)
    throughput_requests_per_second = [Math]::Round($Count / $timer.Elapsed.TotalSeconds, 2)
    p95_ms = [Math]::Round($p95, 2)
    cpu_snapshot = $cpu
    memory_snapshot = $memory
    elapsed_seconds = [Math]::Round($timer.Elapsed.TotalSeconds, 2)
}
$json = $result | ConvertTo-Json -Depth 4
Write-Output $json
if ($OutputFile) { $json | Set-Content -LiteralPath $OutputFile -Encoding utf8 }
