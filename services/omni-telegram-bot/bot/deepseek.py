"""Client DeepSeek (API compatible OpenAI). Aucune cle n'apparait dans les logs."""
from __future__ import annotations

import asyncio
import logging

import httpx

from .config import settings

log = logging.getLogger("omni.deepseek")

STYLE_HINT = {
    "court": "Reponds de facon tres concise (2-4 phrases).",
    "normal": "Reponds clairement et sans bavardage.",
    "detaille": "Reponds de facon detaillee et structuree.",
}


class DeepSeekError(Exception):
    """Erreur cote DeepSeek, avec message utilisateur comprehensible (sans cle)."""


def build_system_prompt(role: str, style: str, lang: str) -> str:
    lang_txt = "Reponds en francais." if lang != "en" else "Answer in English."
    role_txt = f"Tu agis comme : {role}." if role else ""
    return " ".join(filter(None, [role_txt, STYLE_HINT.get(style, ""), lang_txt])).strip()


async def ask(
    messages: list[dict],
    *,
    model: str | None = None,
    timeout: int | None = None,
    temperature: float = 0.4,
    max_tokens: int = 1400,
) -> str:
    if not settings.deepseek_api_key:
        raise DeepSeekError("Cle DeepSeek absente. Renseigne DEEPSEEK_API_KEY dans le .env.")

    model = model or settings.deepseek_model
    timeout = timeout or settings.request_timeout_s
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    headers = {
        "Authorization": f"Bearer {settings.deepseek_api_key}",
        "Content-Type": "application/json",
    }

    last_err = "inconnue"
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(base_url=settings.deepseek_base_url, timeout=timeout) as client:
                r = await client.post("/chat/completions", json=payload, headers=headers)
            if r.status_code == 200:
                data = r.json()
                content = (data["choices"][0]["message"].get("content") or "").strip()
                if not content:
                    raise DeepSeekError("DeepSeek a renvoye une reponse vide. Reformule ta question.")
                return content
            if r.status_code in (429, 500, 502, 503, 504):
                last_err = f"HTTP {r.status_code}"
                await asyncio.sleep(1.5 * (attempt + 1))
                continue
            # Erreur non recuperable : message clair, sans exposer la cle
            detail = ""
            try:
                detail = str(r.json().get("error", {}).get("message", ""))[:160]
            except Exception:
                pass
            raise DeepSeekError(f"DeepSeek a refuse la requete (HTTP {r.status_code}). {detail}".strip())
        except httpx.TimeoutException:
            last_err = "delai depasse"
            await asyncio.sleep(1.0 * (attempt + 1))
        except httpx.HTTPError as e:
            last_err = type(e).__name__
            log.warning("DeepSeek http error: %s", type(e).__name__)
            await asyncio.sleep(1.0 * (attempt + 1))

    raise DeepSeekError(f"DeepSeek est indisponible ({last_err}). Reessaie dans un moment.")


async def healthcheck() -> tuple[bool, str]:
    """Petit test de connexion. Ne revele jamais la cle."""
    try:
        out = await ask(
            [{"role": "user", "content": "Reponds uniquement: OK"}],
            timeout=20,
            max_tokens=8,
        )
        return True, out
    except DeepSeekError as e:
        return False, str(e)
