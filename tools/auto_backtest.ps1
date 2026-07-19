<#
  auto_backtest.ps1 — Orchestrateur maitre : compile -> suite de backtests -> classement.
  Tout automatique, aucun ordre reel.
  Exemple :
    powershell -ExecutionPolicy Bypass -File tools\auto_backtest.ps1 -Symbols EURUSDm,GBPUSDm,USDJPYm -Deposits 1000 -Reopen
#>
param(
  [string]  $Symbols  = "EURUSDm,GBPUSDm,USDJPYm",
  [string]  $FromDate = "2026.03.01",
  [string]  $ToDate   = "2026.06.01",
  [string]  $Deposits = "1000,10",
  [int]     $Leverage = 2000,
  [switch]  $Reopen,
  [switch]  $SkipCompile
)
$tools = $PSScriptRoot

if (-not $SkipCompile) {
  Write-Host "### 1/3 COMPILATION ###" -ForegroundColor Magenta
  & powershell -ExecutionPolicy Bypass -File (Join-Path $tools "compile.ps1")
  if ($LASTEXITCODE -ne 0) { Write-Host "Compilation echouee -> arret." -ForegroundColor Red; exit 1 }
}

Write-Host "### 2/3 SUITE BACKTESTS ###" -ForegroundColor Magenta
$reopenArg = @{}; if ($Reopen) { $reopenArg = @{ Reopen = $true } }
& powershell -ExecutionPolicy Bypass -File (Join-Path $tools "run_suite.ps1") -Symbols "$Symbols" -FromDate $FromDate -ToDate $ToDate -Deposits "$Deposits" -Leverage $Leverage @reopenArg

Write-Host "### 3/3 CLASSEMENT ###" -ForegroundColor Magenta
& powershell -ExecutionPolicy Bypass -File (Join-Path $tools "rank_results.ps1")

Write-Host "`nTermine. Voir reports\CLASSEMENT.md" -ForegroundColor Green
