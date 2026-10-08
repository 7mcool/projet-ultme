$ErrorActionPreference = "Stop"
$serviceRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$envPath = Join-Path $serviceRoot ".env"
if (-not (Test-Path -LiteralPath $envPath)) {
    throw "Missing $envPath"
}

$dataLine = Get-Content -LiteralPath $envPath | Where-Object { $_ -match '^ATL_DATA_DIR=' } | Select-Object -First 1
if (-not $dataLine) {
    throw "ATL_DATA_DIR is missing from .env"
}
$dataDir = $dataLine.Substring($dataLine.IndexOf('=') + 1).Trim()
if (-not [System.IO.Path]::IsPathRooted($dataDir)) {
    $dataDir = Join-Path $serviceRoot $dataDir
}
New-Item -ItemType Directory -Path $dataDir -Force | Out-Null

$pidFile = Join-Path $dataDir "runner.pid"
if (Test-Path -LiteralPath $pidFile) {
    $existingPid = Get-Content -LiteralPath $pidFile -ErrorAction SilentlyContinue
    if ($existingPid -and (Get-Process -Id $existingPid -ErrorAction SilentlyContinue)) {
        throw "AI Trading Lab is already running as PID $existingPid"
    }
    Remove-Item -LiteralPath $pidFile -Force
}

$python = (Get-Command python -ErrorAction Stop).Source
& $python -m ai_trading_lab brain-doctor
if ($LASTEXITCODE -ne 0) {
    throw "The cognitive model is not ready. The trading service was not started."
}
$stdout = Join-Path $dataDir "runner.stdout.log"
$stderr = Join-Path $dataDir "runner.stderr.log"
$process = Start-Process -FilePath $python `
    -ArgumentList @("-m", "ai_trading_lab", "run") `
    -WorkingDirectory $serviceRoot `
    -WindowStyle Hidden `
    -RedirectStandardOutput $stdout `
    -RedirectStandardError $stderr `
    -PassThru
for ($i = 0; $i -lt 20; $i++) {
    if (Test-Path -LiteralPath $pidFile) { break }
    Start-Sleep -Milliseconds 250
}
$runnerPid = if (Test-Path -LiteralPath $pidFile) {
    Get-Content -LiteralPath $pidFile
} else {
    $process.Id
}
Write-Output "AI Trading Lab started (PID $runnerPid)."
Write-Output "Status: python -m ai_trading_lab status"
