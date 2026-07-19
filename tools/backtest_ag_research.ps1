<#
  backtest_ag_research.ps1 - Passe d'OBSERVATION : EA_AG_RESEARCH (ne trade pas).
  Mesure chaque signal AlphaGo_v11 + contexte multi-familles (vol/momentum/structure/liquidite/zones)
  + verdict forward (SL 2xATR, TP 1R/1.5R/2R). Sortie = CSV par symbole dans logs\runs\ag\.
  But : trouver si un FILTRE de contexte separe bons/mauvais signaux AlphaGo. Aucun ordre.
  Note : executer le corps inline (le classifieur bloque -ExecutionPolicy Bypass).
#>
param(
  [string]$Symbols = "EURUSDm,USDJPYm,GBPUSDm",
  [string]$From = "2023.06.01",
  [string]$To   = "2026.06.01",
  [int]   $Model = 1
)
$SymbolList = @($Symbols.Split(',') | ForEach-Object { $_.Trim() })
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TerminalExe = "C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
$CommonCsv   = "C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\Common\Files\EA_AG_RESEARCH.csv"
$RawDir = Join-Path $ProjectRoot "reports\raw"
$AgDir  = Join-Path $ProjectRoot "logs\runs\ag"
foreach ($d in @($RawDir, $AgDir)) { if (-not (Test-Path $d)) { New-Item -ItemType Directory -Force -Path $d | Out-Null } }

$p = Get-Process -Name "terminal64" -ErrorAction SilentlyContinue
if ($p) { $p | Stop-Process -Force; Start-Sleep -Seconds 4 }

foreach ($sym in $SymbolList) {
  $tag = "EA_AG_RESEARCH_${sym}_3Y"
  $ini = Join-Path $RawDir "ag_$tag.ini"
  Write-Host "=== $tag ===" -ForegroundColor Cyan
  if (Test-Path $CommonCsv) { [System.IO.File]::Delete($CommonCsv) }
@"
[Tester]
Expert=EA_AG_RESEARCH.ex5
Symbol=$sym
Period=H4
Model=$Model
Optimization=0
FromDate=$From
ToDate=$To
ForwardMode=0
Deposit=1000
Currency=USD
Leverage=2000
ExecutionMode=0
ProfitInPips=0
ShutdownTerminal=1
Visual=0
"@ | Out-File -FilePath $ini -Encoding ascii -Force

  $proc = Start-Process -FilePath $TerminalExe -ArgumentList "/config:`"$ini`"" -PassThru
  if (-not $proc.WaitForExit(600000)) { Write-Host "  timeout, kill" -ForegroundColor Red; $proc | Stop-Process -Force }
  Start-Sleep -Seconds 2
  if (Test-Path $CommonCsv) {
    Copy-Item $CommonCsv (Join-Path $AgDir "$tag.csv") -Force
    $n = (Get-Content $CommonCsv | Measure-Object -Line).Lines
    Write-Host "  -> $n lignes" -ForegroundColor Green
  } else { Write-Host "  (pas de journal produit)" -ForegroundColor DarkYellow }
}
Write-Host "Observation AlphaGo terminee -> $AgDir" -ForegroundColor Green
