<#
  rank_results.ps1 - Lit les journaux CSV des runs (logs\runs\*.csv), calcule les
  metriques par run et genere un classement compare.
  Sorties : reports\classement.csv + reports\CLASSEMENT.md
  Parsing manuel par index (le CSV MQL5 est UTF-16 ';' sans entete fiable).

  Index colonnes : 0 DateTime,1 Symbol,2 TF,3 Session,4 Signal,5 ScoreBuy,6 ScoreSell,
  7 EMA,8 Close,9 Structure,10 ATR,11 Entry,12 SL,13 TP,14 Lot,15 RiskUsedPct,16 Reason,
  17 TradesToday,18 DailyLoss,19 DD,20 Ticket,21 MinLot,22 LotStep,23 LotCalc,
  24 ReqRiskMinLot,25 ReqBalMinLot,26 SLDistPts,27 TickValue,28 TickSize,29 Spread,
  30 EntryBlocked,31 ExitPrice,32 ProfitClosed,33 ExitReason
#>
param(
  [string]$RunsDir = "C:\Users\hp\Documents\PROJET_ULTME\logs\runs"
)
$ReportsDir = "C:\Users\hp\Documents\PROJET_ULTME\reports"
if (-not (Test-Path $ReportsDir)) { New-Item -ItemType Directory -Force -Path $ReportsDir | Out-Null }

$rows = @()
$csvFiles = Get-ChildItem -Path $RunsDir -Filter "*.csv" -ErrorAction SilentlyContinue | Where-Object { $_.Name -ne "_suite_summary.csv" }

foreach ($f in $csvFiles) {
  $tag = [System.IO.Path]::GetFileNameWithoutExtension($f.Name)
  $deposit = 0.0; if ($tag -match "dep(\d+)") { $deposit = [double]$Matches[1] }

  $lines = Get-Content -Path $f.FullName -Encoding Unicode
  $profits = @(); $entryCount = 0; $sessions = @{}; $blocks = @{}

  foreach ($line in $lines) {
    if ($line -eq "" -or $line -like "DateTime*") { continue }
    $c = $line.Split(';')
    if ($c.Count -lt 34) { continue }
    $signal  = $c[4]
    $ticket  = $c[20]
    $session = $c[3]
    $blocked = $c[30]

    if ($signal -eq 'CLOSE') {
      $p = 0.0; [double]::TryParse(($c[32] -replace ',','.'), [ref]$p) | Out-Null
      $profits += $p
    }
    elseif (($signal -eq 'BUY' -or $signal -eq 'SELL') -and $ticket -ne '0' -and $ticket -ne '') {
      $entryCount++
      if ($sessions.ContainsKey($session)) { $sessions[$session]++ } else { $sessions[$session] = 1 }
    }
    if ($blocked -ne 'NONE' -and $blocked -ne '') {
      if ($blocks.ContainsKey($blocked)) { $blocks[$blocked]++ } else { $blocks[$blocked] = 1 }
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

  $sessStr = (($sessions.GetEnumerator() | Sort-Object Value -Descending | ForEach-Object { "$($_.Key):$($_.Value)" }) -join " ")
  $topBlock = ($blocks.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1)
  $topBlockStr = if ($topBlock) { "$($topBlock.Key)($($topBlock.Value))" } else { "" }

  $rows += [pscustomobject]@{
    Tag=$tag; Deposit=$deposit; Trades=$nTrades; WinPct=$winRate; Net=[math]::Round($net,2);
    NetPct=$netPct; PF=$pf; MaxDDPct=$maxDD; AvgWin=$avgWin; AvgLoss=$avgLoss;
    Entries=$entryCount; Sessions=$sessStr; TopBlock=$topBlockStr
  }
}

if ($rows.Count -eq 0) { Write-Host "Aucun run CSV trouve dans $RunsDir" -ForegroundColor Yellow; exit 0 }

$ranked = $rows | Sort-Object @{e='NetPct';Descending=$true}, @{e='PF';Descending=$true}, @{e='MaxDDPct';Descending=$false}
$ranked | Export-Csv -Path (Join-Path $ReportsDir "classement.csv") -NoTypeInformation -Encoding UTF8

$md = @()
$md += "# CLASSEMENT - Backtests EA_V1A"
$md += ""
$md += "Genere par tools\rank_results.ps1 depuis les journaux CSV (logs\runs\). Tri : Net% desc, PF desc, DD asc."
$md += ""
$md += "| # | Run | Depot | Trades | Win% | Net | Net% | PF | MaxDD% | GainMoy | PerteMoy | Sessions(entrees) | Blocage |"
$md += "|---|-----|------:|------:|-----:|----:|-----:|---:|------:|--------:|---------:|-------------------|---------|"
$i = 1
foreach ($r in $ranked) {
  $md += "| $i | $($r.Tag) | $($r.Deposit) | $($r.Trades) | $($r.WinPct) | $($r.Net) | $($r.NetPct) | $($r.PF) | $($r.MaxDDPct) | $($r.AvgWin) | $($r.AvgLoss) | $($r.Sessions) | $($r.TopBlock) |"
  $i++
}
$md += ""
$md += "Note : 0 trade + blocage LOT_TOO_SMALL = capital insuffisant pour le lot minimum (cf REGLES_V1)."
$md -join "`r`n" | Out-File -FilePath (Join-Path $ReportsDir "CLASSEMENT.md") -Encoding UTF8

Write-Host "Classement genere -> reports\CLASSEMENT.md" -ForegroundColor Green
$ranked | Format-Table Tag,Deposit,Trades,WinPct,Net,NetPct,PF,MaxDDPct -AutoSize
