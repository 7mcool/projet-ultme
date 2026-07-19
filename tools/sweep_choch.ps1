<#
  sweep_choch.ps1 - Balayage de robustesse des parametres de EA_CHOCH_H4 via [TesterInputs].
  Grille : SL_ATR_Multiplier {1.5,2.0,2.5} x RiskReward {1.0,1.5} x Swing {2,3}.
  Symboles EURUSDm,USDJPYm ; fenetre 3 ans ; commission 3.5 active ; Model 1 (OHLC 1-min, rapide).
  Isole chaque journal dans logs\runs\sweep\<tag>.csv.
#>
param(
  [string]$Symbols  = "EURUSDm,USDJPYm",
  [string]$FromDate = "2023.06.01",
  [string]$ToDate   = "2026.06.01",
  [int]   $Deposit  = 1000,
  [int]   $Model    = 1,
  [double]$Commission = 3.5
)
$SymbolList = @($Symbols.Split(',') | ForEach-Object { $_.Trim() })
$SLset = @(1.5, 2.0, 2.5)
$RRset = @(1.0, 1.5)
$SWset = @(2, 3)

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TerminalExe = "C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
$CommonCsv   = "C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\Common\Files\EA_CHOCH_H4_Journal.csv"
$RawDir      = Join-Path $ProjectRoot "reports\raw"
$SweepDir    = Join-Path $ProjectRoot "logs\runs\sweep"
foreach ($d in @($RawDir,$SweepDir)) { if (-not (Test-Path $d)) { New-Item -ItemType Directory -Force -Path $d | Out-Null } }

$p = Get-Process -Name "terminal64" -ErrorAction SilentlyContinue
if ($p) { Write-Host "Fermeture du terminal..." -ForegroundColor Yellow; $p | Stop-Process -Force; Start-Sleep -Seconds 4 }

$fromTag = $FromDate.Replace('.',''); $toTag = $ToDate.Replace('.','')
foreach ($sym in $SymbolList) {
 foreach ($sl in $SLset) {
  foreach ($rr in $RRset) {
   foreach ($sw in $SWset) {
    $slTag = ($sl.ToString('0.0') -replace '\.','')
    $rrTag = ($rr.ToString('0.0') -replace '\.','')
    $tag = "EA_CHOCH_H4_SWEEP_${sym}_dep${Deposit}_sl${slTag}_rr${rrTag}_sw${sw}_${fromTag}_${toTag}"
    $ini = Join-Path $RawDir "sweep_$tag.ini"
    Write-Host "=== $tag ===" -ForegroundColor Cyan
    if (Test-Path $CommonCsv) { Remove-Item $CommonCsv -Force -ErrorAction SilentlyContinue }
@"
[Tester]
Expert=EA_CHOCH_H4.ex5
Symbol=$sym
Period=H4
Model=$Model
Optimization=0
FromDate=$FromDate
ToDate=$ToDate
ForwardMode=0
Deposit=$Deposit
Currency=USD
Leverage=2000
ExecutionMode=0
ProfitInPips=0
ShutdownTerminal=1
Visual=0
[TesterInputs]
SL_ATR_Multiplier=$($sl.ToString('0.0'))
RiskReward=$($rr.ToString('0.0'))
Swing_Left_Bars=$sw
Swing_Right_Bars=$sw
CommissionPerLotPerSide=$($Commission.ToString('0.0'))
"@ | Out-File -FilePath $ini -Encoding ascii -Force

    $proc = Start-Process -FilePath $TerminalExe -ArgumentList "/config:`"$ini`"" -PassThru
    if (-not $proc.WaitForExit(600000)) { Write-Host "  timeout, kill" -ForegroundColor Red; $proc | Stop-Process -Force }
    Start-Sleep -Seconds 2
    if (Test-Path $CommonCsv) { Copy-Item $CommonCsv (Join-Path $SweepDir "$tag.csv") -Force }
   }
  }
 }
}
Write-Host "Balayage termine -> $SweepDir" -ForegroundColor Green
