<#
  rank_choch.ps1 - Lit les journaux CSV des runs CHoCH H4 (logs\runs\EA_CHOCH_H4_*.csv),
  calcule les metriques P&L par run et genere un classement.
  Format CSV (16 colonnes, ';', UTF-16) :
   0 DateTime,1 Symbol,2 TF,3 Session,4 Dir,5 Entry,6 SL,7 TP,8 Lot,9 RiskPct,
   10 Spread,11 ATR,12 Reason,13 ExitReason,14 Profit,15 ExitPrice
  Lignes CLOSE => Reason=CLOSE, Profit=col14. Lignes entree => Reason=ENTER_BUY/ENTER_SELL.
  Sorties : reports\classement_choch.csv + reports\CLASSEMENT_CHOCH.md
#>
param(
  [string]$RunsDir = "C:\Users\hp\Documents\PROJET_ULTME\logs\runs",
  [string]$Filter  = "EA_CHOCH_H4_*"
)
$ReportsDir = "C:\Users\hp\Documents\PROJET_ULTME\reports"
if (-not (Test-Path $ReportsDir)) { New-Item -ItemType Directory -Force -Path $ReportsDir | Out-Null }

$rows = @()
$csvFiles = Get-ChildItem -Path $RunsDir -Filter "$Filter.csv" -ErrorAction SilentlyContinue | Where-Object { $_.Name -ne "_suite_summary.csv" }

foreach ($f in $csvFiles) {
  $tag = [System.IO.Path]::GetFileNameWithoutExtension($f.Name)
  $deposit = 0.0; if ($tag -match "dep(\d+)") { $deposit = [double]$Matches[1] }

  $lines = Get-Content -Path $f.FullName -Encoding Unicode
  $profits = @(); $entryCount = 0; $tpCount = 0; $slCount = 0

  foreach ($line in $lines) {
    if ($line -eq "" -or $line -like "DateTime*") { continue }
    $c = $line.Split(';')
    if ($c.Count -lt 16) { continue }
    $reason  = $c[12]
    $exitR   = $c[13]

    if ($reason -eq 'CLOSE') {
      $p = 0.0; [double]::TryParse(($c[14] -replace ',','.'), [ref]$p) | Out-Null
      $profits += $p
      if ($exitR -eq 'EXIT_TP') { $tpCount++ } elseif ($exitR -eq 'EXIT_SL') { $slCount++ }
    }
    elseif ($reason -eq 'ENTER_BUY' -or $reason -eq 'ENTER_SELL') {
      $entryCount++
    }
  }

  $nTrades = $profits.Count
  $net = 0.0; foreach ($p in $profits) { $net += $p }
  $wins = @($profits | Where-Object { $_ -gt 0 })
  $losses = @($profits | Where-Object { $_ -lt 0 })
  $grossWin = 0.0; foreach ($w in $wins) { $grossWin += $w }
  $grossLoss = 0.0; foreach ($l in $losses) { $grossLoss += [math]::Abs($l) }
  $winRate = if ($nTrades -gt 0) { [math]::Round(100.0 * $wins.Count / $nTrades, 1) } else { 0 }
  $pf = if ($grossLoss -gt 0) { [math]::Round($grossWin / $grossLoss, 2) } elseif ($grossWin -gt 0) { 999 } else { 0 }

  $bal = $deposit; $peak = $deposit; $maxDD = 0.0
  foreach ($p in $profits) {
    $bal += $p
    if ($bal -gt $peak) { $peak = $bal }
    if ($peak -gt 0) { $dd = ($peak - $bal) / $peak * 100.0; if ($dd -gt $maxDD) { $maxDD = $dd } }
  }
  $maxDD = [math]::Round($maxDD, 2)
  $netPct = if ($deposit -gt 0) { [math]::Round($net / $deposit * 100.0, 2) } else { 0 }
  $avgWin = if ($wins.Count -gt 0) { [math]::Round($grossWin / $wins.Count, 2) } else { 0 }
  $avgLoss = if ($losses.Count -gt 0) { [math]::Round($grossLoss / $losses.Count, 2) } else { 0 }
  $expR = if ($nTrades -gt 0 -and $avgLoss -gt 0) { [math]::Round($net / $nTrades / $avgLoss, 3) } else { 0 }

  $rows += [pscustomobject]@{
    Tag=$tag; Deposit=$deposit; Trades=$nTrades; WinPct=$winRate; Net=[math]::Round($net,2);
    NetPct=$netPct; PF=$pf; MaxDDPct=$maxDD; AvgWin=$avgWin; AvgLoss=$avgLoss;
    TP=$tpCount; SL=$slCount; Entries=$entryCount; ExpR=$expR
  }
}

if ($rows.Count -eq 0) { Write-Host "Aucun run CHoCH trouve dans $RunsDir" -ForegroundColor Yellow; exit 0 }

$ranked = $rows | Sort-Object Tag
$ranked | Export-Csv -Path (Join-Path $ReportsDir "classement_choch.csv") -NoTypeInformation -Encoding UTF8

$md = @()
$md += "# CLASSEMENT CHoCH H4 - Backtests avec couts reels"
$md += ""
$md += "Genere par tools\rank_choch.ps1 depuis les journaux CSV (logs\runs\). Risque FIXE 1%."
$md += "ExpR = esperance par trade en multiples de R (Net / nTrades / PerteMoyenne)."
$md += ""
$md += "| Run | Depot | Trades | Win% | Net | Net% | PF | MaxDD% | TP | SL | GainMoy | PerteMoy | ExpR |"
$md += "|-----|------:|-------:|-----:|----:|-----:|---:|-------:|---:|---:|--------:|---------:|-----:|"
foreach ($r in $ranked) {
  $md += "| $($r.Tag) | $($r.Deposit) | $($r.Trades) | $($r.WinPct) | $($r.Net) | $($r.NetPct) | $($r.PF) | $($r.MaxDDPct) | $($r.TP) | $($r.SL) | $($r.AvgWin) | $($r.AvgLoss) | $($r.ExpR) |"
}
$md -join "`r`n" | Out-File -FilePath (Join-Path $ReportsDir "CLASSEMENT_CHOCH.md") -Encoding UTF8

Write-Host "Classement genere -> reports\CLASSEMENT_CHOCH.md" -ForegroundColor Green
$ranked | Format-Table Tag,Trades,WinPct,Net,NetPct,PF,MaxDDPct,ExpR -AutoSize
