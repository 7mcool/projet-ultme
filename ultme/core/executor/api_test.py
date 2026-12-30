"""
Test de connexion Exness Trading API.
Lance avec : python -m ultme.core.executor.api_test

Ce script teste toutes les combinaisons d'auth possibles et affiche
exactement ce que l'API répond — pour trouver le bon format.
"""

import os
import time
import hmac
import hashlib
import json
import httpx
from dotenv import load_dotenv

load_dotenv()

API_KEY    = os.getenv("EXNESS_API_KEY", "")
API_SECRET = os.getenv("EXNESS_API_SECRET", "")
ACCOUNT_ID = os.getenv("EXNESS_ACCOUNT_ID", "")

BASES = [
    "https://api.exness.com",
    "https://api.exness-api.com",
]

PATHS = [
    "/v1/accounts",
    "/api/v1/accounts",
    "/trading/v1/accounts",
    "/v2/accounts",
    "/accounts",
    "/v1/account",
    "/v1/user",
]


def _sign(secret: str, message: str) -> str:
    return hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()


def try_request(base: str, path: str, auth_style: str) -> dict:
    url = base + path
    ts  = str(int(time.time() * 1000))

    if auth_style == "bearer":
        headers = {"Authorization": f"Bearer {API_KEY}"}
    elif auth_style == "x-api-key":
        headers = {"X-API-Key": API_KEY}
    elif auth_style == "hmac_ts":
        sig = _sign(API_SECRET, ts + "GET" + path)
        headers = {
            "X-Auth-Key":       API_KEY,
            "X-Auth-Timestamp": ts,
            "X-Auth-Signature": sig,
        }
    elif auth_style == "hmac_key_ts":
        msg = API_KEY + ts
        sig = _sign(API_SECRET, msg)
        headers = {
            "Authorization":    f"Bearer {API_KEY}",
            "X-Timestamp":      ts,
            "X-Signature":      sig,
        }
    elif auth_style == "basic":
        import base64
        cred = base64.b64encode(f"{API_KEY}:{API_SECRET}".encode()).decode()
        headers = {"Authorization": f"Basic {cred}"}
    else:
        headers = {}

    headers["Content-Type"] = "application/json"
    headers["Accept"]       = "application/json"
    if ACCOUNT_ID:
        headers["X-Account-Id"] = ACCOUNT_ID

    try:
        r = httpx.get(url, headers=headers, timeout=10)
        return {
            "url":    url,
            "auth":   auth_style,
            "status": r.status_code,
            "body":   r.text[:500],
        }
    except Exception as e:
        return {"url": url, "auth": auth_style, "status": "ERR", "body": str(e)}


def main():
    if not API_KEY:
        print("ERREUR : EXNESS_API_KEY manquant dans .env")
        return

    print(f"API Key  : {API_KEY[:20]}...")
    print(f"Account  : {ACCOUNT_ID}")
    print("=" * 70)

    results = []
    auth_styles = ["bearer", "x-api-key", "hmac_ts", "hmac_key_ts", "basic"]

    for base in BASES:
        for path in PATHS[:3]:           # test 3 paths par base
            for auth in auth_styles[:3]: # test 3 méthodes d'auth
                r = try_request(base, path, auth)
                results.append(r)
                symbol = "✅" if r["status"] == 200 else ("⚠️ " if str(r["status"]).startswith("4") else "❌")
                print(f"{symbol} {r['status']:>5}  {auth:<15}  {r['url']}")
                if r["status"] == 200:
                    print(f"       → SUCCÈS! Body: {r['body'][:200]}")
                elif str(r["status"]) not in ("404", "ERR"):
                    print(f"       → {r['body'][:150]}")

    print("\n" + "=" * 70)
    hits = [r for r in results if r["status"] == 200]
    if hits:
        print(f"✅ TROUVÉ! {len(hits)} combinaison(s) qui marchent:")
        for h in hits:
            print(f"   Base     : {h['url'].rsplit('/', 1)[0]}")
            print(f"   Path     : {h['url'].rsplit('/', 1)[1]}")
            print(f"   Auth     : {h['auth']}")
    else:
        print("Aucun 200 — vérifie les clés ou colle ici le premier message d'erreur non-404.")


if __name__ == "__main__":
    main()
