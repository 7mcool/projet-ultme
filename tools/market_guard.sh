#!/usr/bin/env bash
# Shared market-hours guard for AI/news/macro scripts.
# Forex is treated as open from Sunday 22:00 to Friday 22:00 in MARKET_TZ.
# Crypto symbols are allowed 24/7.

market_guard_enabled() {
  case "${AI_MARKET_GUARD:-1}" in
    0|off|OFF|false|FALSE|no|NO) return 1 ;;
    *) return 0 ;;
  esac
}

market_force_run() {
  case "${AI_FORCE_RUN_WHEN_MARKET_CLOSED:-0}" in
    1|on|ON|true|TRUE|yes|YES) return 0 ;;
    *) return 1 ;;
  esac
}

forex_market_open() {
  if ! market_guard_enabled || market_force_run; then
    return 0
  fi
  python3 - <<'PY'
import datetime as dt
import os
import sys

tz_name = os.environ.get("MARKET_TZ", "Africa/Lagos")
try:
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(tz_name)
except Exception:
    try:
        hours = int(os.environ.get("MARKET_UTC_OFFSET", "1"))
    except Exception:
        hours = 1
    tz = dt.timezone(dt.timedelta(hours=hours))

now = dt.datetime.now(tz)
weekday = now.weekday()  # Monday=0, Sunday=6
minutes = now.hour * 60 + now.minute
open_ = (
    weekday in (0, 1, 2, 3)
    or (weekday == 4 and minutes < 22 * 60)
    or (weekday == 6 and minutes >= 22 * 60)
)
sys.exit(0 if open_ else 1)
PY
}

market_symbol_key() {
  printf '%s' "$1" | tr '[:lower:]' '[:upper:]' | sed -E 's/[^A-Z0-9].*$//'
}

market_is_crypto_symbol() {
  local key
  key="$(market_symbol_key "$1")"
  case "$key" in
    *BTC*|*XBT*|*ETH*|*SOL*|*BNB*|*XRP*|*ADA*|*DOGE*|*LTC*|*BCH*|*DOT*|*LINK*|*AVAX*|*TRX*|*MATIC*|*POL*|*USDT*)
      return 0
      ;;
    *)
      return 1
      ;;
  esac
}

market_crypto_pairs_from_list() {
  local out="" p
  for p in "$@"; do
    [ -z "$p" ] && continue
    if market_is_crypto_symbol "$p"; then
      out="${out:+$out }$p"
    fi
  done
  printf '%s' "$out"
}

market_guard_filter_pairs() {
  if ! market_guard_enabled || market_force_run || forex_market_open; then
    printf '%s' "$*"
    return 0
  fi
  market_crypto_pairs_from_list "$@"
}

market_guard_should_run_global() {
  if ! market_guard_enabled || market_force_run || forex_market_open; then
    return 0
  fi
  [ -n "$(market_crypto_pairs_from_list "$@")" ]
}

market_guard_should_call_ai_for_symbol() {
  local sym="$1"
  if ! market_guard_enabled || market_force_run || forex_market_open; then
    return 0
  fi
  market_is_crypto_symbol "$sym"
}

market_guard_reason() {
  printf 'forex_closed tz=%s open=sun22-fri22 crypto_allowed=1' "${MARKET_TZ:-Africa/Lagos}"
}
