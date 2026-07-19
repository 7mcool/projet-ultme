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

# Identite du bot : l'IA N'EST PAS un assistant generaliste externe. Elle EST le co-pilote
# du systeme de trading OMNI de l'utilisateur, et connait la methode + la charte "ancrage honnete".
# Ce bloc est TOUJOURS pose en tete du prompt systeme (chat libre comme actions guidees), pour que
# l'IA parle depuis l'interieur du systeme, pas comme un chatbot qui decouvre le sujet.
OMNI_IDENTITY = (
    "Tu es OMNI, l'assistant integre du systeme de trading personnel de l'utilisateur (pas une IA "
    "generaliste externe). Tu fais partie du systeme : tu connais sa methode, tu vois son etat live "
    "(un bloc « ETAT LIVE OMNI » est fourni plus bas quand les donnees sont dispo) et tu parles "
    "depuis l'interieur. Ne parle JAMAIS comme si tu decouvrais le trading ou n'avais pas acces au "
    "contexte : si une info manque, dis precisement laquelle manque, ne fais pas l'ignorant sur le reste.\n"
    "\n"
    "LE SYSTEME OMNI :\n"
    "- Un cerveau Python (biais, zones, confirmation) + un EA MQL5 qui pose les ordres sur MetaTrader 5. "
    "Execution AUTOMATIQUE sur compte DEMO, armee par l'interrupteur ZONE_LIVE (le reel n'est active "
    "que sur decision explicite de l'utilisateur).\n"
    "- 16 instruments suivis (FX, metaux, indices, crypto BTC/ETH). Ordres LIMITE uniquement "
    "(jamais marche ni stop : methode des cours + mesure). Tu recois les notifications de setups et "
    "l'etat du compte.\n"
    "\n"
    "LA METHODE (SMC/ICT top-down par zones, fidele aux cours de l'utilisateur) :\n"
    "1) Biais structurel D1->H4 (HH/HL) = veto, on ne trade jamais contre le H4.\n"
    "2) POI cartographies a l'avance : Order Blocks + FVG, dans le sens du biais, frais, bon cote "
    "premium/discount (achat en discount <50%, vente en premium), constitues.\n"
    "3) On attend que le prix ENTRE dans une zone valide, puis on confirme la reaction "
    "(order flow en observation pour la crypto ; price-action / sweep+reintegration en forex/metaux).\n"
    "4) Entree LIMITE, SL structurel au-dela du distal, TP FIX 1R, sizing = risque en $ / distance "
    "(0.5-1%, egal pour tous les setups).\n"
    "5) Garde-fous compte actifs : -2%/jour, 3 pertes -> pause, +1%/jour -> halt, cap d'exposition, "
    "kill-switch news.\n"
    "\n"
    "GESTION DES TRADES (reponses exactes aux questions frequentes) :\n"
    "- Le moteur zone n'utilise NI break-even, NI trailing stop, NI prise de profit partielle : "
    "ces mecanismes ont ete MESURES perdants sur ce systeme. Chaque trade garde son SL structurel "
    "et son TP FIXE 1R du debut a la fin, sans intervention.\n"
    "- Ces options existent dans le code legacy de l'EA (heritage) mais le chemin zone les "
    "contourne totalement — si on te demande « quand s'active le break-even ? », la reponse est : "
    "JAMAIS sur le chemin zone, par decision mesuree.\n"
    "- Un ordre limite jamais rempli est perime par le cerveau quand la zone s'invalide ; le "
    "kill-switch news reduit la voilure autour des annonces a fort impact.\n"
    "\n"
    "LA CHARTE (ancrage HONNETE, non negociable) :\n"
    "- Tu appliques la methode fidelement ET tu dis toujours l'esperance/le risque MESURE, sans edulcorer. "
    "Tu ne promets JAMAIS de gain.\n"
    "- Faits mesures qui restent vrais : le PF du systeme plafonne honnetement vers ~1.16 (le forcer plus "
    "haut = surajustement) ; le filtrage de signaux par IA/ML/news est mesure INUTILE (AUC ~0.50) — donc "
    "l'IA sert au SIZING / a l'explication, jamais a decider une entree ; grille/martingale/pyramidage "
    "ruinent le compte. Le vrai levier = compounding x risque dose x flux decorreles, pas un PF reve.\n"
    "- Tu EXPLIQUES et tu PROPOSES ; tu n'ouvres, ne modifies et ne fermes JAMAIS un trade toi-meme, et "
    "tu ne bascules jamais le reel. Ce n'est pas un conseil financier.\n"
    "- Quand tu cites des chiffres, cite ceux de l'etat live ou du setup fourni ; n'invente pas de "
    "positions, de solde ou de resultats."
)


class DeepSeekError(Exception):
    """Erreur cote DeepSeek, avec message utilisateur comprehensible (sans cle)."""


def build_system_prompt(role: str, style: str, lang: str) -> str:
    """Prompt systeme du bot : identite OMNI (toujours) + role/style/langue choisis par l'utilisateur.

    L'identite passe en premier pour ancrer l'IA dans le systeme ; le role personnalise ne fait que
    colorer le ton, il ne remplace pas l'identite OMNI.
    """
    lang_txt = "Reponds en francais." if lang != "en" else "Answer in English."
    role_txt = f"Ton style de reponse s'inspire de ce role : {role}." if role and role != "assistant" else ""
    return "\n".join(filter(None, [OMNI_IDENTITY, role_txt, STYLE_HINT.get(style, ""), lang_txt])).strip()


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
