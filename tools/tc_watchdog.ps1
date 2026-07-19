# tc_watchdog.ps1 — Veilleur Trading Central (2026-07-14, demande utilisateur :
# "il faut que TC s'active plus souvent sur mon PC").
# Boucle residente SANS ADMIN (la tache planifiee MT5_TC_Refresh est verrouillee en
# contexte admin — Access is denied non eleve, teste). Lancee au logon via le dossier
# Startup, elle garantit, PC allume et marche ouvert, un fetch TC des que le dernier
# SUCCES (logs\tc_last_success.marker) date de plus de $FreshHours heures.
# Le fetch reste tools\tc_fetch_task.cmd (headful obligatoire -> une fenetre navigateur
# apparait ~30-60 s a chaque fetch) qui porte sa propre garde anti-doublon (2 h).
# Marche ferme (heure locale PC) : samedi entier + dimanche avant 21 h -> aucun fetch.
$ErrorActionPreference = 'Continue'
# Instance unique : si un veilleur tourne deja (logon precedent), on sort sans bruit.
$created = $false
$mutex = New-Object System.Threading.Mutex($false, 'Global\MT5_TC_Watchdog', [ref]$created)
if (-not $mutex.WaitOne(0)) { exit 0 }

$root = 'C:\Users\hp\Documents\PROJET_ULTME'
$marker = Join-Path $root 'logs\tc_last_success.marker'
$log = Join-Path $root 'logs\tc_watchdog.log'
$FreshHours = 2
$WeekendCryptoFreshHours = 4
$WeekendCryptoEnabled = $true
$CheckSeconds = 600

Add-Content $log "[$(Get-Date -Format s)] veilleur demarre (seuil ${FreshHours}h, verification toutes les $($CheckSeconds/60) min)"
while ($true) {
    $now = Get-Date
    $forexClosed = ($now.DayOfWeek -eq 'Saturday') -or ($now.DayOfWeek -eq 'Sunday' -and $now.Hour -lt 21)
    $marketClosed = $forexClosed -and -not $WeekendCryptoEnabled
    $activeFreshHours = if ($forexClosed) { $WeekendCryptoFreshHours } else { $FreshHours }
    if (-not $marketClosed) {
        $stale = (-not (Test-Path $marker)) -or ((Get-Item $marker).LastWriteTime -lt $now.AddHours(-$activeFreshHours))
        if ($stale) {
            Add-Content $log "[$(Get-Date -Format s)] dernier succes > ${activeFreshHours}h -> fetch"
            & cmd.exe /c "`"$root\tools\tc_fetch_task.cmd`""
            Add-Content $log "[$(Get-Date -Format s)] fetch rc=$LASTEXITCODE"
        }
    }
    Start-Sleep -Seconds $CheckSeconds
}
