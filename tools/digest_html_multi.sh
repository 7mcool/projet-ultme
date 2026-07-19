#!/bin/bash
# digest_html_multi.sh - Rapport email HTML PAR COMPTE (un email par compte/conteneur).
# Reprend la carte stylee de digest_html.sh mais decoupe par 'account' (col ajoutee par
# migrate_multi_account.sql). Periodes : daily | weekly | monthly | yearly.
# Lecture seule, demo+live forward-test. Inline CSS (compatible Gmail).
#
# Usage : digest_html_multi.sh {daily|weekly|monthly|yearly}
# Envoie 1 email par compte present (account_meta UNION comptes vus dans forward_trades).
# Le solde estime utilise account_meta.deposit (fallback 1000).
set +e
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/monitor.env" 2>/dev/null || . /opt/mt5-monitor/monitor.env
PERIOD="${1:-daily}"
case "$PERIOD" in
  daily)   INT="1 day";   LABEL="Aujourd'hui";   ICON="&#9728;&#65039;"; NEXT="rapport hebdomadaire (lundi)";;
  weekly)  INT="7 days";  LABEL="Cette semaine"; ICON="&#128197;";       NEXT="rapport mensuel (1er du mois)";;
  monthly) INT="1 month"; LABEL="Ce mois-ci";    ICON="&#128198;";       NEXT="rapport annuel (1er janvier)";;
  yearly)  INT="1 year";  LABEL="Cette annee";   ICON="&#127881;";       NEXT="prochain bilan annuel";;
  *)       INT="1 day";   LABEL="Aujourd'hui";   ICON="&#9728;&#65039;"; NEXT="rapport hebdomadaire";;
esac
PG(){ docker exec -i "${PG_CONTAINER:-trading-pg-db-1}" psql -U trading -d trading -tAF'|' -c "$1" 2>/dev/null; }

# Liste des comptes a rapporter : meta UNION comptes ayant trade dans la fenetre.
ACCOUNTS=$(PG "SELECT account FROM account_meta
               UNION
               SELECT DISTINCT account FROM forward_trades
                 WHERE account IS NOT NULL AND ingest_at >= now() - interval '$INT'
               ORDER BY 1;")
[ -z "$ACCOUNTS" ] && ACCOUNTS="live-8haa"

# Construit + envoie un email pour UN compte.
build_and_send() {
  local ACC="$1"
  local META DEP ALABEL ISLIVE
  META=$(PG "SELECT coalesce(label,'$ACC'), coalesce(deposit,1000), coalesce(is_live,false) FROM account_meta WHERE account='$ACC';")
  ALABEL=$(echo "$META"|cut -d'|' -f1); DEP=$(echo "$META"|cut -d'|' -f2); ISLIVE=$(echo "$META"|cut -d'|' -f3)
  [ -z "$ALABEL" ] && ALABEL="$ACC"; [ -z "$DEP" ] && DEP=1000
  local WHERE="reason='CLOSE' AND account='$ACC' AND ingest_at >= now() - interval '$INT'"
  local TAGLIVE; [ "$ISLIVE" = "t" ] && TAGLIVE="<span style='background:#e0443b;color:#fff;font-size:10px;padding:2px 7px;border-radius:8px;letter-spacing:.5px'>LIVE</span>" || TAGLIVE="<span style='background:#5a6b7a;color:#fff;font-size:10px;padding:2px 7px;border-radius:8px;letter-spacing:.5px'>DEMO</span>"

  local ROW NET N WINS LOSS WP REST PCT BAL POS COL TINT SIGN ARROW BEST WORST
  ROW=$(PG "SELECT coalesce(round(sum(profit)::numeric,2),0), count(*), coalesce(count(*) FILTER (WHERE profit>0),0) FROM forward_trades WHERE $WHERE;")
  NET=$(echo "$ROW"|cut -d'|' -f1); N=$(echo "$ROW"|cut -d'|' -f2); WINS=$(echo "$ROW"|cut -d'|' -f3)
  N=${N:-0}; WINS=${WINS:-0}; NET=${NET:-0}; LOSS=$((N-WINS))
  WP=0; [ "$N" -gt 0 ] && WP=$(awk "BEGIN{printf \"%.0f\",100*$WINS/$N}")
  REST=$((100-WP))
  PCT=$(awk "BEGIN{printf \"%+.1f\",100*$NET/$DEP}")
  BAL=$(awk "BEGIN{printf \"%.2f\",$DEP+$NET}")
  POS=$(awk "BEGIN{print ($NET>=0)?1:0}")
  COL=$([ "$POS" = 1 ] && echo "#15994f" || echo "#e0443b")
  TINT=$([ "$POS" = 1 ] && echo "#e8f7ee" || echo "#fdecea")
  SIGN=$([ "$POS" = 1 ] && echo "+" || echo "")
  ARROW=$([ "$POS" = 1 ] && echo "&#9650;" || echo "&#9660;")
  BEST=$(PG "SELECT symbol||'  '||to_char(profit,'FM+0.00')||' \$' FROM forward_trades WHERE $WHERE ORDER BY profit DESC LIMIT 1;")
  WORST=$(PG "SELECT symbol||'  '||to_char(profit,'FM+0.00')||' \$' FROM forward_trades WHERE $WHERE ORDER BY profit ASC LIMIT 1;")

  local i=0 ROWS=""
  while IFS='|' read -r sym cnt net; do
    [ -z "$sym" ] && continue
    i=$((i+1)); local bg; bg=$([ $((i%2)) -eq 0 ] && echo "#f7fafc" || echo "#ffffff")
    local p c s; p=$(awk "BEGIN{print ($net>=0)?1:0}"); c=$([ "$p" = 1 ] && echo "#15994f" || echo "#e0443b"); s=$([ "$p" = 1 ] && echo "+" || echo "")
    ROWS="$ROWS<tr style='background:$bg'><td style='padding:11px 16px;font-weight:600;color:#2b3a4a'>$sym</td><td style='padding:11px 16px;text-align:center;color:#8a98a8'>$cnt</td><td style='padding:11px 16px;text-align:right;color:$c;font-weight:700'>$s$net&nbsp;\$</td></tr>"
  done < <(PG "SELECT symbol, count(*), round(sum(profit)::numeric,2) FROM forward_trades WHERE $WHERE GROUP BY symbol ORDER BY sum(profit) DESC;")
  [ -z "$ROWS" ] && ROWS="<tr><td colspan='3' style='padding:22px;color:#9aa7b4;text-align:center;font-style:italic'>Aucun trade termine sur la periode</td></tr>"

  local BAR
  if [ "$N" -gt 0 ]; then
    BAR="<table width='100%' cellpadding='0' cellspacing='0' style='border-radius:7px;overflow:hidden;border-collapse:collapse'><tr><td height='12' width='${WP}%' style='background:#15994f;font-size:0;line-height:0'>&nbsp;</td><td height='12' width='${REST}%' style='background:#e0443b;font-size:0;line-height:0'>&nbsp;</td></tr></table>"
  else
    BAR="<div style='height:12px;background:#e3e9ef;border-radius:7px'></div>"
  fi

  local HTML="<!DOCTYPE html><html><head><meta charset='UTF-8'></head>
<body style='margin:0;padding:0;background:#eceff3'>
<table width='100%' cellpadding='0' cellspacing='0' style='background:#eceff3;padding:24px 0'><tr><td align='center'>
<table width='560' cellpadding='0' cellspacing='0' style='max-width:560px;background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 6px 24px rgba(20,40,70,.10);font-family:Segoe UI,Arial,Helvetica,sans-serif'>
  <tr><td style='background:#10314f;background:linear-gradient(135deg,#10314f 0%,#1f7a8c 100%);padding:26px 28px'>
    <div style='color:#9fc7d4;font-size:12px;letter-spacing:2px;text-transform:uppercase'>Rapport Trading &middot; $TAGLIVE</div>
    <div style='color:#ffffff;font-size:22px;font-weight:700;margin-top:4px'>$ALABEL</div>
    <div style='color:#cfe0e6;font-size:15px;margin-top:2px'>$ICON&nbsp; $LABEL</div>
  </td></tr>
  <tr><td style='padding:26px 28px 8px'>
    <table width='100%' cellpadding='0' cellspacing='0' style='background:$TINT;border-radius:14px'><tr><td style='padding:22px;text-align:center'>
      <div style='color:#7b8794;font-size:13px;letter-spacing:.5px'>Resultat de la periode</div>
      <div style='color:$COL;font-size:40px;font-weight:800;line-height:1.1;margin:4px 0'>$SIGN$NET&nbsp;\$</div>
      <div style='display:inline-block;color:$COL;font-size:15px;font-weight:600'>$ARROW $PCT %</div>
      <div style='color:#90a0b0;font-size:13px;margin-top:10px'>Solde estime : <b style='color:#2b3a4a'>$BAL \$</b> &nbsp;&middot;&nbsp; depart $DEP \$</div>
    </td></tr></table>
  </td></tr>
  <tr><td style='padding:14px 28px 4px'>
    <table width='100%' cellpadding='0' cellspacing='0'><tr>
      <td width='33%' style='text-align:center;padding:8px'><div style='font-size:24px;font-weight:800;color:#2b3a4a'>$N</div><div style='font-size:12px;color:#90a0b0'>trades</div></td>
      <td width='33%' style='text-align:center;padding:8px;border-left:1px solid #eef2f6;border-right:1px solid #eef2f6'><div style='font-size:24px;font-weight:800;color:#15994f'>$WINS</div><div style='font-size:12px;color:#90a0b0'>gagnes</div></td>
      <td width='33%' style='text-align:center;padding:8px'><div style='font-size:24px;font-weight:800;color:#e0443b'>$LOSS</div><div style='font-size:12px;color:#90a0b0'>perdus</div></td>
    </tr></table>
  </td></tr>
  <tr><td style='padding:6px 28px 18px'>
    <div style='font-size:12px;color:#90a0b0;margin-bottom:6px'>Taux de reussite &middot; <b style='color:#2b3a4a'>$WP %</b></div>
    $BAR
  </td></tr>
  <tr><td style='padding:4px 28px 8px'>
    <div style='font-size:13px;font-weight:700;color:#2b3a4a;margin-bottom:8px'>Detail par marche</div>
    <table width='100%' cellpadding='0' cellspacing='0' style='border-collapse:collapse;border:1px solid #eef2f6;border-radius:10px;overflow:hidden;font-size:14px'>
      <tr style='background:#10314f'><td style='padding:10px 16px;color:#cfe0e6;font-size:12px;text-transform:uppercase;letter-spacing:.5px'>Marche</td><td style='padding:10px 16px;color:#cfe0e6;font-size:12px;text-align:center'>Trades</td><td style='padding:10px 16px;color:#cfe0e6;font-size:12px;text-align:right'>Resultat</td></tr>
      $ROWS
    </table>
  </td></tr>
  <tr><td style='padding:8px 28px 22px'>
    <table width='100%' cellpadding='0' cellspacing='0'><tr>
      <td width='49%' style='padding:14px;background:#e8f7ee;border-radius:12px'><div style='font-size:11px;color:#5a9c74;text-transform:uppercase;letter-spacing:.5px'>Meilleur trade</div><div style='font-size:15px;font-weight:700;color:#15994f;margin-top:3px'>${BEST:-n/a}</div></td>
      <td width='2%'></td>
      <td width='49%' style='padding:14px;background:#fdecea;border-radius:12px'><div style='font-size:11px;color:#b06a64;text-transform:uppercase;letter-spacing:.5px'>Pire trade</div><div style='font-size:15px;font-weight:700;color:#e0443b;margin-top:3px'>${WORST:-n/a}</div></td>
    </tr></table>
  </td></tr>
  <tr><td style='background:#f7fafc;padding:16px 28px;border-top:1px solid #eef2f6'>
    <div style='font-size:12px;color:#90a0b0'>&#128279; Prochain : $NEXT</div>
    <div style='font-size:11px;color:#b3bdc7;margin-top:6px'>Compte : $ALABEL ($ACC) &mdash; rapport automatique, lecture seule.$([ "$ISLIVE" = "t" ] && echo " ARGENT REEL — espérance mesurée, pas de promesse." || echo " Compte demo — aucune somme reelle engagee.")</div>
  </td></tr>
</table>
</td></tr></table>
</body></html>"

  local EML="/tmp/digest_html_${ACC}.eml"
  {
    printf 'From: Rapport Trading <%s>\r\n' "$SMTP_USER"
    printf 'To: %s\r\n' "$SMTP_TO"
    printf 'Subject: [Trading][%s] %s : %s%s $ (%s%% reussite)\r\n' "$ALABEL" "$LABEL" "$SIGN" "$NET" "$WP"
    printf 'MIME-Version: 1.0\r\n'
    printf 'Content-Type: text/html; charset=UTF-8\r\n\r\n'
    printf '%s\r\n' "$HTML"
  } > "$EML"
  curl -s --max-time 30 --url "smtps://$SMTP_HOST:$SMTP_PORT" --ssl-reqd --mail-from "$SMTP_USER" --mail-rcpt "$SMTP_TO" --user "$SMTP_USER:$SMTP_PASS" -T "$EML"
  echo "digest_html_multi($PERIOD,$ACC) exit=$?"
  rm -f "$EML"
}

printf '%s\n' "$ACCOUNTS" | while IFS= read -r acc; do
  acc="$(printf '%s' "$acc"|tr -d '[:space:]')"; [ -z "$acc" ] && continue
  build_and_send "$acc"
done
