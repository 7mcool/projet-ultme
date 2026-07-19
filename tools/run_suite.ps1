<#
  run_suite.ps1 — Suite de backtests MT5 Exness 100% automatisee (headless /config).
  - Ferme le terminal, enchaine les backtests (symbole x depot x periode),
    isole le journal CSV de chaque run, puis rouvre le terminal.
  - Aucune manipulation manuelle. Aucun ordre reel (l'EA bloque le reel hors testeur).

  NB Exness : symboles suffixes "m" (EURUSDm, GBPUSDm, USDJPYm, XAUUSDm).
  NB capital : a 10$ l'EA ne peut pas ouvrir 0.01 lot EURUSD (marge ~11.66$ > equity)
               -> 0 trade. Pour EVALUER la strategie, utiliser un depot realiste (>=500$).

  Exemples :
    powershell -ExecutionPolicy Bypass -File tools\run_suite.ps1
    powershell -ExecutionPolicy Bypass -File tools\run_suite.ps1 -Symbols EURUSDm,GBPUSDm -Deposits 1000,10 -Reopen
#>
param(
  [string]  $Symbols  = "EURUSDm,GBPUSDm,USDJPYm",   # liste separee par virgules
  [string]  $FromDate = "2026.03.01",
  [string]  $ToDate   = "2026.06.01",
  [string]  $Periods  = "",                            # "from:to;from:to" (prioritaire sur FromDate/ToDate)
  [string]  $Deposits = "1000",                        # liste separee par virgules
  [string]  $Period   = "H1",
  [int]     $Leverage = 2000,
  [int]     $Model    = 1,
  [string]  $Expert   = "EA_V1A.ex5",
  [string]  $JournalName = "EA_V1A_Journal.csv",       # nom du journal CSV ecrit par l'EA (Common\Files)
  [long]    $Login    = 436237293,                     # compte force via [Common] (mdp memorise terminal)
  [string]  $Server   = "Exness-MT5Trial9",
  [switch]  $Reopen
)
$SymbolList  = @($Symbols.Split(',')  | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne "" })
$DepositList = @($Deposits.Split(',') | ForEach-Object { [int]$_.Trim() })
$PeriodList = @()
if ($Periods -ne "") {
  foreach ($pp in $Periods.Split(';')) {
    $ab = $pp.Split(':'); if ($ab.Count -eq 2) { $PeriodList += ,@($ab[0].Trim(), $ab[1].Trim()) }
  }
} else { $PeriodList += ,@($FromDate, $ToDate) }

$ProjectRoot = Split-Path -Parent $PSScriptRoot
# 2026-07-06 : l'ancien terminal "MetaTrader 5 EXNESS" (data 53785E09...) n'existe plus.
# La chaine utilise desormais le terminal generique + compte Exness force via [Common].
$TerminalExe = "C:\Program Files\MetaTrader 5\terminal64.exe"
$DataDir     = "C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075"
$CommonCsv   = "C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\Common\Files\$JournalName"
$RawDir      = Join-Path $ProjectRoot "reports\raw"
$RunsDir     = Join-Path $ProjectRoot "logs\runs"
foreach ($d in @($RawDir,$RunsDir)) { if (-not (Test-Path $d)) { New-Item -ItemType Directory -Force -Path $d | Out-Null } }

# Fermer le terminal (requis pour /config)
$wasRunning = $false
$p = Get-Process -Name "terminal64" -ErrorAction SilentlyContinue
if ($p) { $wasRunning = $true; Write-Host "Fermeture du terminal..." -ForegroundColor Yellow; $p | Stop-Process -Force; Start-Sleep -Seconds 4 }

$summary = @()

foreach ($per in $PeriodList) {
 $FromDate = $per[0]; $ToDate = $per[1]
 $fromTag = $FromDate.Replace('.',''); $toTag = $ToDate.Replace('.','')
 $exLabel = [System.IO.Path]::GetFileNameWithoutExtension($Expert)
 foreach ($sym in $SymbolList) {
  foreach ($dep in $DepositList) {
    $tag = "${exLabel}_${sym}_${Period}_dep${dep}_${fromTag}_${toTag}"
    $ini = Join-Path $RawDir "tester_$tag.ini"
    Write-Host "=== RUN $tag ===" -ForegroundColor Cyan

    if (Test-Path $CommonCsv) { Remove-Item $CommonCsv -Force -ErrorAction SilentlyContinue }

@"
[Common]
Login=$Login
Server=$Server
[Tester]
Expert=$Expert
Symbol=$sym
Period=$Period
Model=$Model
Optimization=0
FromDate=$FromDate
ToDate=$ToDate
ForwardMode=0
Deposit=$dep
Currency=USD
Leverage=$Leverage
ExecutionMode=0
ProfitInPips=0
ShutdownTerminal=1
Visual=0
"@ | Out-File -FilePath $ini -Encoding ascii -Force

    $proc = Start-Process -FilePath $TerminalExe -ArgumentList "/config:`"$ini`"" -PassThru
    if (-not $proc.WaitForExit(1200000)) { Write-Host "  timeout, kill" -ForegroundColor Red; $proc | Stop-Process -Force }
    Start-Sleep -Seconds 2

    # Isoler le journal de ce run
    $runCsv = Join-Path $RunsDir "$tag.csv"
    if (Test-Path $CommonCsv) { Copy-Item $CommonCsv $runCsv -Force }

    # Lire le resume dans le log testeur
    $logDir  = Join-Path $DataDir "Tester\logs"
    $lastLog = Get-ChildItem -Path $logDir -Filter "*.log" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    $finalBal = ""; $onTester = ""; $trades = ""
    if ($lastLog) {
      $txt = Get-Content $lastLog.FullName -Encoding Unicode
      $fb = ($txt | Where-Object { $_ -match "final balance ([\d\.]+)" } | Select-Object -Last 1)
      if ($fb -match "final balance ([\d\.]+)") { $finalBal = $Matches[1] }
      $ot = ($txt | Where-Object { $_ -match "OnTester result ([\-\d\.]+)" } | Select-Object -Last 1)
      if ($ot -match "OnTester result ([\-\d\.]+)") { $onTester = $Matches[1] }
      $td = ($txt | Where-Object { $_ -match "tradesOpened=(\d+)" } | Select-Object -Last 1)
      if ($td -match "tradesOpened=(\d+)") { $trades = $Matches[1] }
    }
    Write-Host "  finalBalance=$finalBal | tradesOpened=$trades | OnTester=$onTester | csv=$runCsv"
    $summary += [pscustomobject]@{ Tag=$tag; Symbol=$sym; Deposit=$dep; FinalBalance=$finalBal; TradesOpened=$trades; OnTester=$onTester; Csv=$runCsv }
  }
 }
}

$summaryCsv = Join-Path $RunsDir "_suite_summary.csv"
$summary | Export-Csv -Path $summaryCsv -NoTypeInformation -Encoding UTF8
Write-Host "`nResume suite -> $summaryCsv" -ForegroundColor Green
$summary | Format-Table -AutoSize

if ($Reopen -and $wasRunning) { Write-Host "Reouverture du terminal..." -ForegroundColor Cyan; Start-Process -FilePath $TerminalExe }
