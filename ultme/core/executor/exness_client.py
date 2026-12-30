"""
Exness Trading API — Client Python complet.
Gère l'authentification, les ordres, les positions, les quotes.
"""

import os
import time
import hmac
import hashlib
import json
import httpx
from typing import Optional
from loguru import logger
from dotenv import load_dotenv

load_dotenv()


class ExnessClient:
    """
    Client pour l'API Trading Exness.
    Auth : Bearer token (api_key) + signature HMAC-SHA256 sur chaque requête.
    """

    BASE_URL   = os.getenv("EXNESS_API_BASE", "https://api.exness.com")
    ALT_URL    = os.getenv("EXNESS_API_BASE_ALT", "https://api.exness-api.com")
    API_KEY    = os.getenv("EXNESS_API_KEY", "")
    API_SECRET = os.getenv("EXNESS_API_SECRET", "")
    ACCOUNT_ID = os.getenv("EXNESS_ACCOUNT_ID", "")
    ENV        = os.getenv("EXNESS_ENV", "demo")

    # Chemin confirmé par probe: /trading/v2/* retourne 429 (auth), /v1/* retourne 404
    _api_prefix: str = "/trading/v2"
    _auth_style: str = "bearer"   # bearer | hmac | x-api-key

    def __init__(self):
        if not self.API_KEY:
            raise ValueError("EXNESS_API_KEY manquant dans .env")
        self._client = httpx.Client(timeout=15)
        self._base = self.BASE_URL

    # ------------------------------------------------------------------ #
    #  Authentification                                                    #
    # ------------------------------------------------------------------ #

    def _headers(self, method: str = "GET", path: str = "/") -> dict:
        ts  = str(int(time.time() * 1000))
        hdrs = {
            "Content-Type": "application/json",
            "Accept":       "application/json",
        }
        if self.ACCOUNT_ID:
            hdrs["X-Account-Id"] = self.ACCOUNT_ID

        if self._auth_style == "bearer":
            hdrs["Authorization"] = f"Bearer {self.API_KEY}"

        elif self._auth_style == "hmac":
            msg = ts + method.upper() + path
            sig = hmac.new(
                self.API_SECRET.encode(),
                msg.encode(),
                hashlib.sha256,
            ).hexdigest()
            hdrs["Authorization"]    = f"Bearer {self.API_KEY}"
            hdrs["X-Auth-Timestamp"] = ts
            hdrs["X-Auth-Signature"] = sig

        elif self._auth_style == "x-api-key":
            hdrs["X-API-Key"] = self.API_KEY

        return hdrs

    def _url(self, path: str) -> str:
        return f"{self._base}{self._api_prefix}{path}"

    def _get(self, path: str) -> dict:
        url   = self._url(path)
        hdrs  = self._headers("GET", self._api_prefix + path)
        r     = self._client.get(url, headers=hdrs)
        logger.debug(f"GET {url} → {r.status_code}")
        return self._parse(r)

    def _post(self, path: str, body: dict) -> dict:
        url   = self._url(path)
        hdrs  = self._headers("POST", self._api_prefix + path)
        r     = self._client.post(url, headers=hdrs, json=body)
        logger.debug(f"POST {url} {body} → {r.status_code}")
        return self._parse(r)

    def _delete(self, path: str) -> dict:
        url   = self._url(path)
        hdrs  = self._headers("DELETE", self._api_prefix + path)
        r     = self._client.delete(url, headers=hdrs)
        logger.debug(f"DELETE {url} → {r.status_code}")
        return self._parse(r)

    def _patch(self, path: str, body: dict) -> dict:
        url   = self._url(path)
        hdrs  = self._headers("PATCH", self._api_prefix + path)
        r     = self._client.patch(url, headers=hdrs, json=body)
        logger.debug(f"PATCH {url} {body} → {r.status_code}")
        return self._parse(r)

    @staticmethod
    def _parse(r: httpx.Response) -> dict:
        try:
            data = r.json()
        except Exception:
            data = {"raw": r.text}
        if r.status_code not in (200, 201, 204):
            raise APIError(r.status_code, data)
        return data

    # ------------------------------------------------------------------ #
    #  Compte                                                              #
    # ------------------------------------------------------------------ #

    def get_account(self) -> dict:
        """Retourne infos compte : balance, equity, margin."""
        return self._get("/accounts")

    def get_balance(self) -> float:
        """Retourne le solde disponible."""
        acc = self.get_account()
        # Adapte selon la structure réelle de l'API
        return float(
            acc.get("balance") or
            acc.get("data", {}).get("balance") or
            acc.get("account", {}).get("balance") or
            0.0
        )

    # ------------------------------------------------------------------ #
    #  Instruments et quotes                                               #
    # ------------------------------------------------------------------ #

    def get_instruments(self) -> list:
        """Liste tous les instruments disponibles."""
        return self._get("/instruments")

    def get_quote(self, symbol: str) -> dict:
        """Prix bid/ask temps réel pour un symbole."""
        return self._get(f"/quotes/{symbol}")

    def get_quotes(self, symbols: list) -> list:
        """Prix pour plusieurs symboles."""
        syms = ",".join(symbols)
        return self._get(f"/quotes?symbols={syms}")

    # ------------------------------------------------------------------ #
    #  Ordres                                                              #
    # ------------------------------------------------------------------ #

    def place_market_order(
        self,
        symbol:    str,
        side:      str,          # "buy" | "sell"
        volume:    float,        # en lots
        sl:        Optional[float] = None,
        tp:        Optional[float] = None,
        comment:   str = "ULTME",
    ) -> dict:
        """Place un ordre au marché avec SL/TP."""
        body = {
            "symbol":  symbol,
            "side":    side.lower(),
            "type":    "market",
            "volume":  volume,
            "comment": comment,
        }
        if sl: body["stop_loss"]   = sl
        if tp: body["take_profit"] = tp
        logger.info(f"ORDER {side.upper()} {symbol} vol={volume} sl={sl} tp={tp}")
        return self._post("/orders", body)

    def place_limit_order(
        self,
        symbol:    str,
        side:      str,
        volume:    float,
        price:     float,
        sl:        Optional[float] = None,
        tp:        Optional[float] = None,
        comment:   str = "ULTME",
    ) -> dict:
        """Place un ordre limite (entrée différée)."""
        body = {
            "symbol":  symbol,
            "side":    side.lower(),
            "type":    "limit",
            "volume":  volume,
            "price":   price,
            "comment": comment,
        }
        if sl: body["stop_loss"]   = sl
        if tp: body["take_profit"] = tp
        logger.info(f"LIMIT {side.upper()} {symbol} @ {price} vol={volume} sl={sl} tp={tp}")
        return self._post("/orders", body)

    def cancel_order(self, order_id: str) -> dict:
        """Annule un ordre en attente."""
        return self._delete(f"/orders/{order_id}")

    def get_orders(self) -> list:
        """Liste les ordres ouverts / en attente."""
        return self._get("/orders")

    # ------------------------------------------------------------------ #
    #  Positions                                                           #
    # ------------------------------------------------------------------ #

    def get_positions(self) -> list:
        """Liste toutes les positions ouvertes."""
        data = self._get("/positions")
        if isinstance(data, list):
            return data
        return data.get("positions") or data.get("data") or []

    def close_position(self, position_id: str) -> dict:
        """Ferme une position par son ID."""
        return self._delete(f"/positions/{position_id}")

    def modify_position(
        self,
        position_id: str,
        sl: Optional[float] = None,
        tp: Optional[float] = None,
    ) -> dict:
        """Modifie SL/TP d'une position ouverte."""
        body = {}
        if sl is not None: body["stop_loss"]   = sl
        if tp is not None: body["take_profit"] = tp
        return self._patch(f"/positions/{position_id}", body)

    # ------------------------------------------------------------------ #
    #  Utilitaires                                                         #
    # ------------------------------------------------------------------ #

    def close(self):
        self._client.close()

    def __enter__(self): return self
    def __exit__(self, *_): self.close()


class APIError(Exception):
    def __init__(self, status: int, data: dict):
        self.status = status
        self.data   = data
        super().__init__(f"API {status}: {data}")


# ------------------------------------------------------------------ #
#  Test rapide en ligne de commande                                    #
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    from loguru import logger
    logger.add("logs/api_test.log", level="DEBUG")

    client = ExnessClient()
    print("=== Test connexion Exness API ===")
    print(f"Env     : {client.ENV}")
    print(f"Account : {client.ACCOUNT_ID}")

    try:
        acc = client.get_account()
        print(f"[OK] Compte OK : {acc}")
    except APIError as e:
        print(f"[ERR] Erreur {e.status} : {e.data}")
        print("-> Colle cette erreur pour qu'on ajuste l'auth")
