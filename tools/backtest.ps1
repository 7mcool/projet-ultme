<#
  backtest.ps1 — Lance un backtest Strategy Tester de MT5 Exness en ligne de commande (/config).
  Usage :
    powershell -ExecutionPolicy Bypass -File tools\backtest.ps1 -Symbol EURUSD -FromDate 2026.03.01 -ToDate 2026.06.01
    powershell -ExecutionPolicy Bypass -File tools\backtest.ps1 -Symbol XAUUSDm -CloseRunning -Reopen

  PREREQUIS IMPORTANT (sinon "symbol not exist") :
    Le testeur headless tourne hors-ligne et ne peut sélectionner que des symboles
    DEJA PRESENTS dans le Market Watch + dont l'historique a été téléchargé une fois.
    -> Dans MT5 : Market Watch -> clic droit -> "Afficher tout", puis ouvrir une fois
       un graphique du symbole (ou laisser un backtest GUI télécharger l'historique).
    Une seule instance du terminal Exness peut tourner : -CloseRunning ferme l'instance
    ouverte avant le test (-Reopen la rouvre après).

  SECURITE : l'EA bloque tout ordre réel (AllowDemoOnly). Backtest/démo uniquement.
#>
# NB Exness : les symboles ont le suffixe "m" -> EURUSDm, GBPUSDm, USDJPYm, XAUUSDm.
param(
  [Parameter(Mandatory=$true)][string]$Symbol,
  [string]$Period   = "H1",
  [string]$FromDate = "2026.03.01",
  [string]$ToDate   = "2026.06.01",
  [int]   $Deposit  = 10,
  [int]   $Leverage = 500,
  [int]   $Model    = 1,            # 0=every tick, 1=1 min OHLC, 2=open prices, 4=real ticks
  [string]$Expert   = "EA_V1A.ex5",
  [switch]$CloseRunning,
  [switch]$Reopen
)

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$TerminalExe = "C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
$DataDir     = "C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\53785E099C927DB68A545C249CDBCE06"
$RawDir      = Join-Path $ProjectRoot "reports\raw"
if (-not (Test-Path $RawDir)) { New-Item -ItemType Directory -Force -Path $RawDir | Out-Null }

$tag        = "$Symbol`_$Period`_$($FromDate.Replace('.',''))_$($ToDate.Replace('.',''))"
$iniPath    = Join-Path $RawDir "tester_$tag.ini"
$reportBase = Join-Path $RawDir "EA_V1A_$tag"
$reportHtml = "$reportBase.html"

$wasRunning = $false
$running = Get-Process -Name "terminal64" -ErrorAction SilentlyContinue
if ($running) {
  $wasRunning = $true
  if ($CloseRunning) {
    Write-Host "Fermeture du terminal Exness en cours..." -ForegroundColor Yellow
    $running | Stop-Process -Force
    Start-Sleep -Seconds 4
  } else {
    Write-Host "[BLOQUE] Le terminal Exness tourne deja. MT5 ignore /config tant qu'une instance est ouverte." -ForegroundColor Red
    Write-Host "Relancez avec -CloseRunning (et -Reopen pour le rouvrir apres)." -ForegroundColor Yellow
    exit 2
  }
}

# Config testeur
@"
[Tester]
Expert=$Expert
Symbol=$Symbol
Period=$Period
Model=$Model
Optimization=0
FromDate=$FromDate
ToDate=$ToDate
ForwardMode=0
Deposit=$Deposit
Currency=USD
Leverage=$Leverage
ExecutionMode=0
ProfitInPips=0
Report=$reportBase
ReplaceReport=1
ShutdownTerminal=1
Visual=0
"@ | Out-File -FilePath $iniPath -Encoding ascii -Force

if (Test-Path $reportHtml) { Remove-Item $reportHtml -Force }
Write-Host "=== Lancement backtest $Symbol $Period ($FromDate -> $ToDate, depot $Deposit) ===" -ForegroundColor Cyan
Start-Process -FilePath $TerminalExe -ArgumentList "/config:`"$iniPath`""

$deadline = (Get-Date).AddSeconds(150)
while ((Get-Date) -lt $deadline) {
  if (Test-Path $reportHtml) { break }
  Start-Sleep -Seconds 2
}

$logDir = Join-Path $DataDir "Tester\logs"
$lastLog = Get-ChildItem -Path $logDir -Filter "*.log" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending | Select-Object -First 1

if (Test-Path $reportHtml) {
  Write-Host "[OK] Rapport genere -> $reportHtml" -ForegroundColor Green
} else {
  Write-Host "[ECHEC] Pas de rapport. Dernieres lignes du log testeur :" -ForegroundColor Red
  if ($lastLog) {
    (Get-Content $lastLog.FullName -Encoding Unicode | Select-Object -Last 12) | ForEach-Object { Write-Host "   $_" }
    if ((Get-Content $lastLog.FullName -Encoding Unicode | Out-String) -match "not exist|cannot select symbol") {
      Write-Host "INDICE : symbole absent du Market Watch / historique non telecharge. Voir PREREQUIS en tete du script." -ForegroundColor Yellow
    }
  }
}

if ($Reopen -and $wasRunning) {
  Write-Host "Reouverture du terminal Exness..." -ForegroundColor Cyan
  Start-Process -FilePath $TerminalExe
}
