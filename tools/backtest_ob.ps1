<#
  backtest_ob.ps1 - Test deciSif du filtre de confluence Order Block sur EA_CHOCH_H4.
  Compare RequireOBContext OFF (baseline) vs ON, en P&L coste (commission), Model 1 (OHLC, rapide).
  Paires : EURUSDm,EURJPYm,XAUUSDm (OB generalise) + USDJPYm (controle). Fenetres : 3Y / DEV / TEST.
  Params figes = config validee : SL 2.0, RR 1.0, swing 2/2, commission 3.5.
  Isole chaque journal dans logs\runs\ob\<tag>.csv.
#>
param(
  [string]$Symbols = "EURUSDm,EURJPYm,XAUUSDm,USDJPYm",
  [int]   $Deposit = 1000,
  [int]   $Model   = 1,
  [double]$Commission = 3.5
)
$SymbolList = @($Symbols.Split(',') | ForEach-Object { $_.Trim() })
$Windows = @(
  @{ name = "3Y";   from = "2023.06.01"; to = "2026.06.01" },
  @{ name = "DEV";  from = "2023.06.01"; to = "2025.06.01" },
  @{ name = "TEST"; from = "2025.06.01"; to = "2026.06.01" }
)
$ObModes = @(0, 1)

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TerminalExe = "C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
$CommonCsv   = "C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\Common\Files\EA_CHOCH_H4_Journal.csv"
$RawDir      = Join-Path $ProjectRoot "reports\raw"
$ObDir       = Join-Path $ProjectRoot "logs\runs\ob"
foreach ($d in @($RawDir, $ObDir)) { if (-not (Test-Path $d)) { New-Item -ItemType Directory -Force -Path $d | Out-Null } }

$p = Get-Process -Name "terminal64" -ErrorAction SilentlyContinue
if ($p) { Write-Host "Fermeture du terminal..." -ForegroundColor Yellow; $p | Stop-Process -Force; Start-Sleep -Seconds 4 }

foreach ($sym in $SymbolList) {
 foreach ($w in $Windows) {
  foreach ($ob in $ObModes) {
    $obStr   = if ($ob -eq 1) { "true" } else { "false" }
    $fromTag = $w.from.Replace('.', ''); $toTag = $w.to.Replace('.', '')
    $tag = "EA_CHOCH_H4_OB${ob}_${sym}_$($w.name)_${fromTag}_${toTag}"
    $ini = Join-Path $RawDir "ob_$tag.ini"
    Write-Host "=== $tag ===" -ForegroundColor Cyan
    if (Test-Path $CommonCsv) { Remove-Item $CommonCsv -Force -ErrorAction SilentlyContinue }
@"
[Tester]
Expert=EA_CHOCH_H4.ex5
Symbol=$sym
Period=H4
Model=$Model
Optimization=0
FromDate=$($w.from)
ToDate=$($w.to)
ForwardMode=0
Deposit=$Deposit
Currency=USD
Leverage=2000
ExecutionMode=0
ProfitInPips=0
ShutdownTerminal=1
Visual=0
[TesterInputs]
RequireOBContext=$obStr
OB_ScanBars=6
SL_ATR_Multiplier=2.0
RiskReward=1.0
Swing_Left_Bars=2
Swing_Right_Bars=2
CommissionPerLotPerSide=$($Commission.ToString('0.0'))
"@ | Out-File -FilePath $ini -Encoding ascii -Force

    $proc = Start-Process -FilePath $TerminalExe -ArgumentList "/config:`"$ini`"" -PassThru
    if (-not $proc.WaitForExit(600000)) { Write-Host "  timeout, kill" -ForegroundColor Red; $proc | Stop-Process -Force }
    Start-Sleep -Seconds 2
    if (Test-Path $CommonCsv) { Copy-Item $CommonCsv (Join-Path $ObDir "$tag.csv") -Force }
    else { Write-Host "  (pas de journal produit)" -ForegroundColor DarkYellow }
  }
 }
}
Write-Host "Backtest OB termine -> $ObDir" -ForegroundColor Green
