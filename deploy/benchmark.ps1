param(
    [string]$BaseUrl = 'http://127.0.0.1:8000',
    [int]$Count = 100,
    [string]$OutputFile
)

$ErrorActionPreference = 'Stop'
if ($Count -lt 100) { throw 'The project brief requires at least 100 valid requests.' }
$release = Invoke-RestMethod -Uri "$BaseUrl/version" -TimeoutSec 5
$latencies = [System.Collections.Generic.List[double]]::new()
$errors = 0
$timer = [System.Diagnostics.Stopwatch]::StartNew()
for ($i = 0; $i -lt $Count; $i++) {
    $requestTimer = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $null = Invoke-WebRequest -Uri "$BaseUrl/" -TimeoutSec 10 -UseBasicParsing
        $latencies.Add($requestTimer.Elapsed.TotalMilliseconds)
    } catch {
        $errors++
        $latencies.Add($requestTimer.Elapsed.TotalMilliseconds)
    }
}
$timer.Stop()
$ordered = @($latencies | Sort-Object)
$p95 = if ($ordered.Count) { $ordered[[Math]::Ceiling(0.95 * $ordered.Count) - 1] } else { 0 }
$stats = (& docker stats --no-stream --format '{{.CPUPerc}}|{{.MemUsage}}' 2>$null | Select-Object -First 1)
$cpu = $null; $memory = $null
if ($stats -match '^([^|]+)\|(.+)$') { $cpu = $Matches[1]; $memory = $Matches[2] }
$result = [ordered]@{
    timestamp = (Get-Date).ToUniversalTime().ToString('o')
    commit = $release.commit
    version = $release.version
    url = $BaseUrl
    method = 'GET /'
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
