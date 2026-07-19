<#
  compile.ps1 — Compile un EA/indicateur MQL5 via le MetaEditor d'Exness, en ligne de commande.
  Usage :
    powershell -ExecutionPolicy Bypass -File tools\compile.ps1
    powershell -ExecutionPolicy Bypass -File tools\compile.ps1 -Source "src\EA_V1A.mq5"
  Retourne le code 0 si 0 erreur, 1 sinon.
#>
param(
  [string]$Source = "src\EA_V1A.mq5"
)

$ErrorActionPreference = "Stop"

# --- Chemins ---
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$MetaEditor  = "C:\Program Files\MetaTrader 5\MetaEditor64.exe"
$TerminalRoot = Join-Path $env:APPDATA "MetaQuotes\Terminal"
$ExpertsDir = Get-ChildItem -Path $TerminalRoot -Directory -ErrorAction SilentlyContinue |
  ForEach-Object {
    $p = Join-Path $_.FullName "MQL5\Experts"
    if (Test-Path $p) { Get-Item $p }
  } |
  Sort-Object LastWriteTime -Descending |
  Select-Object -First 1 -ExpandProperty FullName

$SrcPath = Join-Path $ProjectRoot $Source
if (-not (Test-Path $SrcPath)) { Write-Host "[ERREUR] Source introuvable: $SrcPath" -ForegroundColor Red; exit 1 }
if (-not (Test-Path $MetaEditor)) { Write-Host "[ERREUR] MetaEditor introuvable: $MetaEditor" -ForegroundColor Red; exit 1 }
if (-not $ExpertsDir) { Write-Host "[ERREUR] Dossier MQL5\\Experts introuvable sous $TerminalRoot" -ForegroundColor Red; exit 1 }

$Name    = [System.IO.Path]::GetFileName($SrcPath)
$Deployed = Join-Path $ExpertsDir $Name
$Ex5      = [System.IO.Path]::ChangeExtension($Deployed, ".ex5")
$LogFile  = [System.IO.Path]::ChangeExtension($Deployed, ".compile.log")

function Copy-LocalIncludes {
  param(
    [Parameter(Mandatory = $true)][string]$SourceFile,
    [Parameter(Mandatory = $true)][string]$DestinationDirectory,
    [Parameter(Mandatory = $true)]
    [AllowEmptyCollection()]
    [System.Collections.Generic.HashSet[string]]$Visited
  )

  $resolvedSource = (Resolve-Path -LiteralPath $SourceFile).Path
  if (-not $Visited.Add($resolvedSource)) { return }

  $sourceDirectory = Split-Path -Parent $resolvedSource
  foreach ($line in Get-Content -LiteralPath $resolvedSource) {
    if ($line -notmatch '^\s*#include\s+"([^"]+)"') { continue }

    $includeRelative = $Matches[1].Replace('/', [IO.Path]::DirectorySeparatorChar)
    $includeSource = Join-Path $sourceDirectory $includeRelative
    if (-not (Test-Path -LiteralPath $includeSource -PathType Leaf)) {
      throw "Include local introuvable: '$includeRelative' reference par '$resolvedSource'"
    }

    $includeDestination = Join-Path $DestinationDirectory $includeRelative
    $includeDestinationDirectory = Split-Path -Parent $includeDestination
    New-Item -ItemType Directory -Path $includeDestinationDirectory -Force | Out-Null
    Copy-Item -LiteralPath $includeSource -Destination $includeDestination -Force
    Write-Host "[OK] Include deploye -> $includeDestination" -ForegroundColor DarkGreen

    Copy-LocalIncludes `
      -SourceFile $includeSource `
      -DestinationDirectory $includeDestinationDirectory `
      -Visited $Visited
  }
}

Write-Host "=== Deploiement vers Experts ===" -ForegroundColor Cyan
Copy-Item -Path $SrcPath -Destination $Deployed -Force
$visitedIncludes = [System.Collections.Generic.HashSet[string]]::new(
  [System.StringComparer]::OrdinalIgnoreCase
)
Copy-LocalIncludes `
  -SourceFile $SrcPath `
  -DestinationDirectory $ExpertsDir `
  -Visited $visitedIncludes
if (Test-Path $Ex5)     { Remove-Item $Ex5 -Force }
if (Test-Path $LogFile) { Remove-Item $LogFile -Force }

Write-Host "=== Compilation (MetaEditor CLI) ===" -ForegroundColor Cyan
# /compile lance MetaEditor, /log ecrit un log UTF-16
$proc = Start-Process -FilePath $MetaEditor -ArgumentList @("/compile:`"$Deployed`"", "/log:`"$LogFile`"") -PassThru -WindowStyle Hidden
# Attendre la ligne Result du compilateur. Le log peut rester silencieux plus
# d'une seconde pendant "generating code", ce qui ne signifie pas qu'il a fini.
$deadline = (Get-Date).AddSeconds(120)
$resultLine = $null
while ((Get-Date) -lt $deadline) {
  if (Test-Path $LogFile) {
    $currentLog = Get-Content -LiteralPath $LogFile -Encoding Unicode | Out-String
    $resultLine = ($currentLog -split "`r?`n" | Where-Object { $_ -match "^Result:" } | Select-Object -Last 1)
    if ($resultLine) { break }
  }
  if ($proc.HasExited -and -not (Test-Path $LogFile)) {
    break
  }
  Start-Sleep -Milliseconds 500
}

if (-not (Test-Path $LogFile)) { Write-Host "[ERREUR] Pas de log de compilation produit." -ForegroundColor Red; exit 1 }

# Le log MetaEditor est en UTF-16
$logText = Get-Content -Path $LogFile -Encoding Unicode | Out-String
$resultLine = ($logText -split "`r?`n" | Where-Object { $_ -match "^Result:" } | Select-Object -Last 1)
$logText -split "`r?`n" | Where-Object { $_ -match "error|warning|Result:" } | ForEach-Object { Write-Host $_ }

if (-not $resultLine) {
  Write-Host "[ERREUR] Compilation interrompue ou expiree: aucune ligne Result dans le log." -ForegroundColor Red
  exit 1
}

if (Test-Path $Ex5) {
  $RepoEx5 = [System.IO.Path]::ChangeExtension($SrcPath, ".ex5")
  Copy-Item -Path $Ex5 -Destination $RepoEx5 -Force
  Write-Host "[OK] EA compile -> $Ex5" -ForegroundColor Green
  Write-Host "[OK] Copie repo -> $RepoEx5" -ForegroundColor Green
} else {
  Write-Host "[ERREUR] Resultat annonce mais aucun .ex5 genere." -ForegroundColor Red
  exit 1
}

if ($resultLine -match "(\d+)\s+errors") {
  $errCount = [int]$Matches[1]
  if ($errCount -eq 0) { Write-Host "COMPILATION OK (0 erreur)" -ForegroundColor Green; exit 0 }
  else { Write-Host "COMPILATION ECHEC ($errCount erreurs)" -ForegroundColor Red; exit 1 }
}
exit 0
