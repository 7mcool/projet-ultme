"""
Exness Trading API — Client Python avec authentification Ed25519.

Flux :
  1. Gateway : GET /v1/trading/access-point?account_id=X  → access_point URL
  2. Access point : toutes les opérations de trading signées EXN-*

Auth : 6 headers EXN-* avec signature Ed25519 sur chaque requête.
"""

import os
import time
import json
import hashlib
import base64
import uuid
import httpx
from typing import Optional
from loguru import logger
from dotenv import load_dotenv

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    _HAS_CRYPTO = True
except ImportError:
    _HAS_CRYPTO = False

load_dotenv()


def _b64u(data: bytes) -> str:
    """Unpadded base64url."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


class ExnessClient:
    """
    Client Exness Trading API avec:
    - Découverte automatique de l'access point
    - Signature Ed25519 sur chaque requête (headers EXN-*)
    - Idempotency key pour les ordres POST
    """

    GATEWAY   = os.getenv("EXNESS_API_BASE", "https://api.exness.com")
    API_KEY   = os.getenv("EXNESS_API_KEY", "")
    API_SEC   = os.getenv("EXNESS_API_SECRET", "")
    ACCT_ID   = os.getenv("EXNESS_ACCOUNT_ID", "")
    ENV       = os.getenv("EXNESS_ENV", "demo")

    def __init__(self):
        if not self.API_KEY:
            raise ValueError("EXNESS_API_KEY manquant dans .env")
        if not _HAS_CRYPTO:
            raise RuntimeError("pip install cryptography")

        # Parse le secret hex -> clé privée Ed25519
        # Format attendu : 128 hex chars (64 bytes NaCl : seed||public)
        # ou 64 hex chars (32 bytes : seed seul)
        sec_bytes = bytes.fromhex(self.API_SEC)
        seed = sec_bytes[:32]  # Les 32 premiers bytes = graine Ed25519
        self._priv = Ed25519PrivateKey.from_private_bytes(seed)

        self._client       = httpx.Client(timeout=15)
        self._access_point: Optional[str] = None

    # ------------------------------------------------------------------ #
    #  Authentification Ed25519                                            #
    # ------------------------------------------------------------------ #

    def _sign(self, method: str, path: str, body: bytes = b"", idem: str = "") -> dict:
        """
        Construit les 6 headers EXN-* pour une requête signée.

        path : chemin + query string, sans scheme ni host.
               Ex : '/v1/trading/accounts/123/snapshot'
        """
        ts    = int(time.time() * 1000)   # integer milliseconds
        bhash = _b64u(hashlib.sha256(body).digest())

        # Ordre et types exacts requis par l'API Exness
        payload = {
            "api_key":         self.API_KEY,
            "idempotency_key": idem,
            "timestamp":       ts,          # int, pas string
            "sign_version":    1,           # int 1, pas string "1"
            "method":          method.upper(),
            "path":            path,
            "body_hash":       bhash,
        }
        payload_json  = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        payload_bytes = payload_json.encode("utf-8")
        sig = _b64u(self._priv.sign(payload_bytes))

        return {
            "EXN-API-KEY":         self.API_KEY,
            "EXN-TIMESTAMP":       str(ts),
            "EXN-SIGN-VERSION":    "1",
            "EXN-DATA":            _b64u(payload_bytes),   # base64url du JSON
            "EXN-SIGN":            sig,
            "EXN-IDEMPOTENCY-KEY": idem,
            "Content-Type":        "application/json",
            "Accept":              "application/json",
        }

    # ------------------------------------------------------------------ #
    #  Découverte de l'access point                                        #
    # ------------------------------------------------------------------ #

    def _discover_ap(self) -> str:
        """GET /v1/trading/access-point?account_id=X → URL de l'access point."""
        path = f"/v1/trading/access-point?account_id={self.ACCT_ID}"
        hdrs = self._sign("GET", path)
        r = self._client.get(self.GATEWAY + path, headers=hdrs)
        logger.debug(f"AP discovery {r.status_code}: {r.text[:200]}")
        self._parse_or_raise(r)
        data = r.json()
        # La réponse peut contenir 'access_point' ou 'url'
        return data.get("access_point") or data.get("url") or data.get("host") or data

    def _ap(self) -> str:
        """Retourne l'access point (découvert si nécessaire)."""
        if not self._access_point:
            self._access_point = self._discover_ap()
            logger.info(f"Access point : {self._access_point}")
        return self._access_point

    # ------------------------------------------------------------------ #
    #  Helpers HTTP                                                        #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _parse_or_raise(r: httpx.Response) -> dict:
        try:
            data = r.json()
        except Exception:
            data = {"raw": r.text}
        if r.status_code not in (200, 201, 202, 204):
            raise APIError(r.status_code, data)
        return data

    def _get(self, ap_path: str) -> dict:
        base = self._ap()
        hdrs = self._sign("GET", ap_path)
        r = self._client.get(base + ap_path, headers=hdrs)
        logger.debug(f"GET {ap_path} -> {r.status_code}")
        return self._parse_or_raise(r)

    def _post(self, ap_path: str, body: dict) -> dict:
        base  = self._ap()
        body_bytes = json.dumps(body, separators=(",", ":")).encode()
        idem  = f"ULTME-{uuid.uuid4().hex[:20]}"
        hdrs  = self._sign("POST", ap_path, body_bytes, idem)
        r = self._client.post(base + ap_path, headers=hdrs, content=body_bytes)
        logger.debug(f"POST {ap_path} -> {r.status_code}")
        return self._parse_or_raise(r)

    def _delete(self, ap_path: str) -> dict:
        base  = self._ap()
        idem  = f"ULTME-{uuid.uuid4().hex[:20]}"
        hdrs  = self._sign("DELETE", ap_path, b"", idem)
        r = self._client.delete(base + ap_path, headers=hdrs)
        logger.debug(f"DELETE {ap_path} -> {r.status_code}")
        return self._parse_or_raise(r)

    def _delete_with_body(self, ap_path: str, body: dict) -> dict:
        """DELETE avec corps JSON — utilisé pour partial close (volume partiel)."""
        base       = self._ap()
        body_bytes = json.dumps(body, separators=(",", ":")).encode()
        idem       = f"ULTME-{uuid.uuid4().hex[:20]}"
        hdrs       = self._sign("DELETE", ap_path, body_bytes, idem)
        r = self._client.request("DELETE", base + ap_path, headers=hdrs, content=body_bytes)
        logger.debug(f"DELETE+body {ap_path} -> {r.status_code}")
        return self._parse_or_raise(r)

    def _patch(self, ap_path: str, body: dict) -> dict:
        base  = self._ap()
        body_bytes = json.dumps(body, separators=(",", ":")).encode()
        idem  = f"ULTME-{uuid.uuid4().hex[:20]}"
        hdrs  = self._sign("PATCH", ap_path, body_bytes, idem)
        r = self._client.patch(base + ap_path, headers=hdrs, content=body_bytes)
        logger.debug(f"PATCH {ap_path} -> {r.status_code}")
        return self._parse_or_raise(r)

    # ------------------------------------------------------------------ #
    #  Compte                                                              #
    # ------------------------------------------------------------------ #

    def get_account(self) -> dict:
        """Snapshot complet : compte + positions + ordres."""
        return self._get(f"/v1/trading/accounts/{self.ACCT_ID}/snapshot")

    def get_balance(self) -> float:
        """Balance depuis le snapshot (account_state.balance)."""
        data = self.get_account()
        # Structure réelle : {"account_state": {"balance": "20", ...}, "orders": [], "positions": []}
        state = data.get("account_state", {})
        for key in ("balance", "equity", "free_margin"):
            if key in state:
                return float(state[key])
        # Fallback direct
        for key in ("balance", "equity"):
            if key in data:
                return float(data[key])
        return 0.0

    # ------------------------------------------------------------------ #
    #  Instruments                                                         #
    # ------------------------------------------------------------------ #

    def get_instruments(self) -> list:
        return self._get(f"/v1/configuration/accounts/{self.ACCT_ID}/instruments")

    def get_quote(self, symbol: str) -> dict:
        return self._get(f"/v1/configuration/accounts/{self.ACCT_ID}/instruments/{symbol}/conditions")

    # ------------------------------------------------------------------ #
    #  Positions (ordres marché)                                           #
    # ------------------------------------------------------------------ #

    def get_positions(self) -> list:
        """Positions depuis le snapshot (snapshot.positions)."""
        data = self.get_account()
        if isinstance(data, list):
            return data
        # Structure réelle : {"account_state": {...}, "positions": [...], "orders": [...]}
        positions = data.get("positions") or data.get("open_positions") or []
        return positions if isinstance(positions, list) else []

    def close_position(self, position_id: str) -> dict:
        return self._delete(f"/v1/trading/accounts/{self.ACCT_ID}/positions/{position_id}")

    def modify_sltp(self, order_id: str, sl: Optional[float] = None, tp: Optional[float] = None) -> dict:
        """Modifie SL/TP via l'ordre sltp (PATCH /orders/{order_id})."""
        body = {}
        if sl is not None: body["stop_loss_price"]   = str(sl)
        if tp is not None: body["take_profit_price"] = str(tp)
        return self._patch(f"/v1/trading/accounts/{self.ACCT_ID}/orders/{order_id}", body)

    def modify_position(self, position_id: str, sl: Optional[float] = None, tp: Optional[float] = None) -> dict:
        """Modifie SL/TP d'une position en trouvant son ordre sltp dans le snapshot."""
        snap = self.get_account()
        orders = snap.get("orders") or []
        sltp_order = next(
            (o for o in orders if o.get("position_id") == str(position_id) and o.get("order_type") == "sltp"),
            None
        )
        if sltp_order:
            return self.modify_sltp(sltp_order["order_id"], sl=sl, tp=tp)
        # Fallback : POST un nouvel ordre sltp
        body: dict = {"position_id": str(position_id), "order_type": "sltp"}
        if sl is not None: body["stop_loss_price"]   = str(sl)
        if tp is not None: body["take_profit_price"] = str(tp)
        return self._post(f"/v1/trading/accounts/{self.ACCT_ID}/orders", body)

    def place_market_order(
        self,
        symbol:  str,
        side:    str,          # "buy" | "sell"
        volume:  float,
        sl:      Optional[float] = None,
        tp:      Optional[float] = None,
        comment: str = "ULTME",
    ) -> dict:
        """Ouvre une position marché (POST /positions → 202 + operation_id)."""
        body: dict = {
            "instrument": symbol,
            "side":       side.upper(),
            "volume":     str(volume),
            "comment":    comment,
        }
        if sl is not None: body["stop_loss_price"]   = str(sl)
        if tp is not None: body["take_profit_price"] = str(tp)
        logger.info(f"MARKET {side.upper()} {symbol} vol={volume} sl={sl} tp={tp}")
        result = self._post(f"/v1/trading/accounts/{self.ACCT_ID}/positions", body)
        # Le résultat est 202 avec operation_id — on le retourne directement
        return result

    def place_limit_order(
        self,
        symbol:  str,
        side:    str,
        volume:  float,
        price:   float,
        sl:      Optional[float] = None,
        tp:      Optional[float] = None,
        comment: str = "ULTME",
    ) -> dict:
        body: dict = {
            "instrument": symbol,
            "side":       side.upper(),
            "volume":     str(volume),
            "price":      str(price),
            "type":       "LIMIT",
            "comment":    comment,
        }
        if sl is not None: body["stop_loss_price"]   = str(sl)
        if tp is not None: body["take_profit_price"] = str(tp)
        logger.info(f"LIMIT {side.upper()} {symbol} @ {price} vol={volume}")
        return self._post(f"/v1/trading/accounts/{self.ACCT_ID}/orders", body)

    def cancel_order(self, order_id: str) -> dict:
        return self._delete(f"/v1/trading/accounts/{self.ACCT_ID}/orders/{order_id}")

    def get_orders(self) -> list:
        data = self.get_account()
        return data.get("orders") or data.get("pending_orders") or []

    def get_operation(self, operation_id: str) -> dict:
        """Statut d'une opération asynchrone (202 → poll ici)."""
        return self._get(f"/v1/trading/accounts/{self.ACCT_ID}/operations/{operation_id}")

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
#  Test rapide                                                         #
# ------------------------------------------------------------------ #

if __name__ == "__main__":
    import sys
    logger.remove()
    logger.add(sys.stderr, level="DEBUG")

    client = ExnessClient()
    print("=== Test connexion Exness API (Ed25519) ===")
    print(f"Key  : {client.API_KEY[:25]}...")
    print(f"Acct : {client.ACCT_ID}")
    print(f"GW   : {client.GATEWAY}")

    try:
        print("\n[1/3] Decouverte access point...")
        ap = client._discover_ap()
        print(f"  Access point : {ap}")
    except APIError as e:
        print(f"[ERR] {e.status} : {e.data}")
        sys.exit(1)

    try:
        print("\n[2/3] Snapshot compte...")
        snap = client.get_account()
        print(f"  Snapshot OK : {str(snap)[:300]}")
    except APIError as e:
        print(f"[ERR] {e.status} : {e.data}")

    try:
        print("\n[3/3] Balance...")
        bal = client.get_balance()
        print(f"  Balance : ${bal:.2f}")
    except Exception as e:
        print(f"[ERR] Balance : {e}")

    client.close()
