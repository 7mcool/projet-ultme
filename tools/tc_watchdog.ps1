# tc_watchdog.ps1 — Veilleur Trading Central (mise a jour 2026-07-20 : cadence HORAIRE + drapeau VPS).
#
# Boucle residente SANS ADMIN (la tache planifiee MT5_TC_Refresh est verrouillee en contexte
# admin — Access is denied non eleve, teste). Lancee au logon via le dossier Startup, elle
# garantit, PC allume et marche ouvert, un fetch TC des que le dernier SUCCES
# (logs\tc_last_success.marker) date de plus de $FreshHours heure(s).
#
# 2026-07-20, choix utilisateur « TC chaque heure » :
#   - seuil de rattrapage    2 h -> 1 h  ($FreshHours)
#   - verification             2 min (le bouton Telegram ne doit pas sembler inactif)
#   - anti-doublon du fetch   2 h -> 50 min (tools\tc_fetch_task.cmd, aligne pour ne jamais
#     bloquer un rattrapage horaire : 50 < 60)
#   - week-end : regles existantes conservees (samedi entier + dimanche avant 21 h = pas de
#     fetch FX ; la crypto tolere un rattrapage a 4 h)
#
# CONTRAT PARTAGE K3 — DRAPEAU DE RAFRAICHISSEMENT :
#   Le bot Telegram ecrit <mt5_cmd_dir>/TC_REFRESH.flag (dossier tg_bridge, sa seule zone rw)
#   contenant l'epoch de la demande ; sources_watch.sh le pose aussi quand TC est perime.
#   A CHAQUE TOUR (2 min), ce veilleur lit le drapeau via ssh + docker exec (meme chemin que
#   tc_fetch_pw.py pour ecrire) : s'il est plus recent que le dernier succes -> fetch immediat,
#   puis SUPPRESSION du drapeau.
#
# Le fetch reste tools\tc_fetch_task.cmd (headful obligatoire -> une fenetre navigateur apparait
# ~30-60 s a chaque fetch).
#
# TACHE PLANIFIEE — passer MT5_TC_Refresh en cadence HORAIRE (a lancer UNE fois, en ADMIN) :
#   schtasks /Change /TN "MT5_TC_Refresh" /RI 60 /DU 24:00
#   (verification : schtasks /Query /TN "MT5_TC_Refresh" /V /FO LIST)

$ErrorActionPreference = 'Continue'
# Instance unique : si un veilleur tourne deja (logon precedent), on sort sans bruit.
$created = $false
$mutex = New-Object System.Threading.Mutex($false, 'Global\MT5_TC_Watchdog', [ref]$created)
if (-not $mutex.WaitOne(0)) { exit 0 }

$root = 'C:\Users\hp\Documents\PROJET_ULTME'
$marker = Join-Path $root 'logs\tc_last_success.marker'
$log = Join-Path $root 'logs\tc_watchdog.log'
$FreshHours = 1                      # 2026-07-20 : TC chaque heure
$WeekendCryptoFreshHours = 4
$WeekendCryptoEnabled = $true
$CheckSeconds = 120                  # tour de garde : fraicheur + drapeau K3

# --- Drapeau K3 cote VPS ---
$VpsHost = if ($env:TC_VPS_SSH) { $env:TC_VPS_SSH } else { 'vps-mt5' }
$Umed = if ($env:TC_UMED) { $env:TC_UMED } else { 'metatrader-5-umed-mt5-1' }
$Common = '/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files'
$FlagPath = "$Common/tg_bridge/TC_REFRESH.flag"
$FlagEnabled = $true

function Invoke-TcFetch([string]$why, [bool]$force = $false) {
    Add-Content $log "[$(Get-Date -Format s)] $why -> fetch"
    if ($force) {
        & cmd.exe /c "`"$root\tools\tc_fetch_task.cmd`" force"
    } else {
        & cmd.exe /c "`"$root\tools\tc_fetch_task.cmd`""
    }
    $rc = $LASTEXITCODE
    Add-Content $log "[$(Get-Date -Format s)] fetch rc=$rc"
    return $rc
}

# Lit l'epoch contenu dans TC_REFRESH.flag ; $null si absent, illisible ou VPS injoignable
# (un VPS injoignable ne doit JAMAIS empecher le rattrapage horaire normal ci-dessous).
function Get-TcRefreshFlag {
    if (-not $FlagEnabled) { return $null }
    try {
        $out = & ssh -o ConnectTimeout=10 -o BatchMode=yes $VpsHost "docker exec $Umed sh -c 'cat `"$FlagPath`" 2>/dev/null'" 2>$null
        if ($LASTEXITCODE -ne 0) { return $null }
        $txt = ($out | Out-String).Trim()
        if ($txt -match '^\d{9,}$') { return [double]$txt }
        return $null
    } catch { return $null }
}

function Remove-TcRefreshFlag {
    try {
        & ssh -o ConnectTimeout=10 -o BatchMode=yes $VpsHost "docker exec $Umed sh -c 'rm -f `"$FlagPath`"'" 2>$null | Out-Null
        Add-Content $log "[$(Get-Date -Format s)] drapeau TC_REFRESH.flag supprime"
    } catch {
        Add-Content $log "[$(Get-Date -Format s)] suppression du drapeau impossible : $_"
    }
}

Add-Content $log "[$(Get-Date -Format s)] veilleur demarre (seuil ${FreshHours}h, verification toutes les $($CheckSeconds/60) min, drapeau K3 actif=$FlagEnabled)"
while ($true) {
    $now = Get-Date
    $forexClosed = ($now.DayOfWeek -eq 'Saturday') -or ($now.DayOfWeek -eq 'Sunday' -and $now.Hour -lt 21)
    $marketClosed = $forexClosed -and -not $WeekendCryptoEnabled
    $activeFreshHours = if ($forexClosed) { $WeekendCryptoFreshHours } else { $FreshHours }
    $markerTime = if (Test-Path $marker) { (Get-Item $marker).LastWriteTime } else { $null }

    # 1) Demande explicite (bot Telegram ou sources_watch.sh) : elle passe avant tout.
    #    Le drapeau n'est consomme que s'il est PLUS RECENT que le dernier succes.
    $flagEpoch = Get-TcRefreshFlag
    if ($null -ne $flagEpoch) {
        $flagTime = [System.DateTimeOffset]::FromUnixTimeSeconds([long]$flagEpoch).LocalDateTime
        if (($null -eq $markerTime) -or ($flagTime -gt $markerTime)) {
            Invoke-TcFetch "demande de rafraichissement recue (drapeau du $($flagTime.ToString('s')))" $true | Out-Null
            Remove-TcRefreshFlag
            $markerTime = if (Test-Path $marker) { (Get-Item $marker).LastWriteTime } else { $null }
        } else {
            # Drapeau plus ancien que le dernier succes : la demande est deja satisfaite.
            Remove-TcRefreshFlag
        }
    }

    # 2) Rattrapage normal : dernier succes trop vieux, marche ouvert.
    if (-not $marketClosed) {
        $stale = ($null -eq $markerTime) -or ($markerTime -lt $now.AddHours(-$activeFreshHours))
        if ($stale) {
            Invoke-TcFetch "dernier succes > ${activeFreshHours}h" | Out-Null
        }
    }
    Start-Sleep -Seconds $CheckSeconds
}
