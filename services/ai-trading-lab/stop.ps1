$ErrorActionPreference = "Stop"
$serviceRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$envPath = Join-Path $serviceRoot ".env"
$dataLine = Get-Content -LiteralPath $envPath | Where-Object { $_ -match '^ATL_DATA_DIR=' } | Select-Object -First 1
if (-not $dataLine) {
    throw "ATL_DATA_DIR is missing from .env"
}
$dataDir = $dataLine.Substring($dataLine.IndexOf('=') + 1).Trim()
if (-not [System.IO.Path]::IsPathRooted($dataDir)) {
    $dataDir = Join-Path $serviceRoot $dataDir
}
$pidFile = Join-Path $dataDir "runner.pid"
$stopFile = Join-Path $dataDir "STOP_REQUEST"
if (-not (Test-Path -LiteralPath $pidFile)) {
    Write-Output "AI Trading Lab is not running."
    exit 0
}
$runnerPid = [int](Get-Content -LiteralPath $pidFile)
Set-Content -LiteralPath $stopFile -Value "1" -Encoding ascii
for ($i = 0; $i -lt 15; $i++) {
    if (-not (Get-Process -Id $runnerPid -ErrorAction SilentlyContinue)) {
        Write-Output "AI Trading Lab stopped cleanly."
        exit 0
    }
    Start-Sleep -Seconds 1
}
Stop-Process -Id $runnerPid -Force
Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
Write-Output "AI Trading Lab was forced to stop after the grace period."

