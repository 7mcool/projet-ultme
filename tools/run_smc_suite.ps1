<#
  run_smc_suite.ps1 - Suite backtest EA_OMNI instrumente (flags SMC/whiplash/htf_bias en masse).
  Cree 2026-07-06. Utilise le terminal MT5 GENERIQUE (l'ancien terminal EXNESS n'existe plus)
  avec le compte demo Exness force via [Common] (mot de passe memorise dans le terminal).
  Injecte les parametres EA via [TesterInputs] (memoire projet : injectable sauf Timeframe).
  Chaque run isole son journal CSV dans logs\runs\.

  Exemple :
    powershell -ExecutionPolicy Bypass -File tools\run_smc_suite.ps1 -Symbols "EURUSDm,XAUUSDm" -FromDate 2021.07.01 -ToDate 2026.06.01
#>
param(
  [string] $Symbols  = "EURUSDm,GBPUSDm,USDJPYm,USDCHFm,USDCADm,AUDUSDm,NZDUSDm,XAUUSDm,XAGUSDm,BTCUSDm",
  [string] $FromDate = "2021.07.01",
  [string] $ToDate   = "2026.06.01",
  [string] $Period   = "H1",
  [int]    $Deposit  = 1000,
  [int]    $Leverage = 2000,
  [string] $Expert   = "EA_OMNI_BT.ex5",
  [string] $JournalName = "EA_OMNI_BT.csv",
  [long]   $Login    = 436237293,
  [string] $Server   = "Exness-MT5Trial9",
  [int]    $TimeoutMin = 25,
  [int]    $Strategy = 5,
  [int]    $MaxTradesPerDay = 12,
  [string] $TagPrefix = "SMC"
)
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TerminalExe = "C:\Program Files\MetaTrader 5\terminal64.exe"
$DataDir     = "C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075"
$CommonCsv   = "C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\Common\Files\$JournalName"
$RawDir      = Join-Path $ProjectRoot "reports\raw"
$RunsDir     = Join-Path $ProjectRoot "logs\runs"
foreach ($d in @($RawDir,$RunsDir)) { if (-not (Test-Path $d)) { New-Item -ItemType Directory -Force -Path $d | Out-Null } }

$p = Get-Process -Name "terminal64" -ErrorAction SilentlyContinue
if ($p) { Write-Host "Fermeture du terminal..."; $p | Stop-Process -Force; Start-Sleep -Seconds 4 }

$fromTag = $FromDate.Replace('.',''); $toTag = $ToDate.Replace('.','')
$summary = @()
foreach ($sym in @($Symbols.Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne "" })) {
  $tag = "${TagPrefix}_${sym}_${Period}_${fromTag}_${toTag}"
  $ini = Join-Path $RawDir "tester_$tag.ini"
  Write-Host "=== RUN $tag ==="
  if (Test-Path $CommonCsv) { [System.IO.File]::Delete($CommonCsv) }
@"
[Common]
Login=$Login
Server=$Server
[Tester]
Expert=$Expert
Symbol=$sym
Period=$Period
Model=1
Optimization=0
FromDate=$FromDate
ToDate=$ToDate
ForwardMode=0
Deposit=$Deposit
Currency=USD
Leverage=$Leverage
ExecutionMode=0
ProfitInPips=0
ShutdownTerminal=1
Visual=0
[TesterInputs]
Strategy=$Strategy
AutoFallbackSignals=true
RiskPercentBase=1.0
RiskPercentMax=8.0
MaxTradesPerDay=$MaxTradesPerDay
MaxDrawdownPercent=90
MaxDailyLossPercent=90
UseAIRisk=false
UseMacro=false
NewsSizing=false
UseTCConfluence=false
UseEmbeddedAI=false
EnableCSVJournal=true
CSVFileName=$JournalName
UseCommonCSVFolder=true
SMCContextLog=true
WhiplashContextLog=true
HTFBiasContextLog=true
"@ | Out-File -FilePath $ini -Encoding ascii -Force

  $proc = Start-Process -FilePath $TerminalExe -ArgumentList "/config:`"$ini`"" -PassThru
  if (-not $proc.WaitForExit($TimeoutMin*60000)) { Write-Host "  timeout, kill"; $proc | Stop-Process -Force }
  Start-Sleep -Seconds 2
  $runCsv = Join-Path $RunsDir "$tag.csv"
  $size = 0
  if (Test-Path $CommonCsv) { Copy-Item $CommonCsv $runCsv -Force; $size = (Get-Item $runCsv).Length }
  $lastLog = Get-ChildItem (Join-Path $DataDir "Tester\logs") -Filter "*.log" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
  $finalBal = ""
  if ($lastLog) {
    $txt = Get-Content $lastLog.FullName -Encoding Unicode
    $fb = ($txt | Where-Object { $_ -match "final balance ([\d\.]+)" } | Select-Object -Last 1)
    if ($fb -match "final balance ([\d\.]+)") { $finalBal = $Matches[1] }
  }
  Write-Host "  finalBalance=$finalBal | csv=$size octets"
  $summary += [pscustomobject]@{ Tag=$tag; Symbol=$sym; FinalBalance=$finalBal; CsvBytes=$size }
}
$summaryCsv = Join-Path $RunsDir ("_" + $TagPrefix.ToLower() + "_suite_summary.csv")
$summary | Export-Csv -Path $summaryCsv -NoTypeInformation -Encoding UTF8
Write-Host "Resume -> $summaryCsv"
$summary | Format-Table -AutoSize
