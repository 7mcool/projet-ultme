"""Réglages réglables À LA MAIN : description, bornes, saisie libre, rendu d'écran.

Module PUR (aucun import aiogram) : les handlers Telegram ne font qu'afficher ce qu'il
calcule et lui repasser le texte tapé par l'utilisateur. Tout est donc testable sans bot.

Demande utilisateur (20/07) : « je veux pouvoir SAISIR MES MODIFS… être INDÉPENDANT ».
Chaque réglage listé ici a donc :
- un LIBELLÉ et un EFFET en une phrase (ce que ça change vraiment) ;
- des BORNES explicites, répétées dans le message d'erreur quand une saisie est refusée ;
- une VALEUR ACTUELLE lue à chaud (jamais mise en cache) ;
- une saisie libre : `parse()` valide, `apply()` écrit dans le magasin d'overrides.

Les réglages « brain » atterrissent dans BRAIN_OVERRIDES.json, relu à chaud par le cerveau
(aucun redémarrage) ; les réglages « bot » dans bot_overrides.json, relu à chaque usage.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import overrides, texts
from .config import settings


@dataclass(frozen=True)
class Spec:
    key: str
    store: str            # "bot" (bot_overrides.json) | "brain" (BRAIN_OVERRIDES.json)
    label: str            # libellé court affiché à l'écran
    effect: str           # ce que ça change, en UNE phrase
    kind: str             # "hours" | "int" | "float" | "switch01"
    default: object       # valeur appliquée quand rien n'est posé (= défaut du service)
    code: str = ""        # code COURT pour les callbacks Telegram (budget 64 octets)
    short: str = ""       # libellé COMPACT des boutons (un bouton trop long est tronqué)
    unit: str = ""        # suffixe d'affichage ("%", …)
    bounds_hint: str = ""     # précision ajoutée aux bornes (ex. sens d'une valeur sentinelle)
    example: str = ""     # exemple de saisie valide, montré dans l'invite
    settings_attr: str = ""   # défaut lu à chaud dans la config du bot, si applicable
    presets: tuple = field(default_factory=tuple)   # raccourcis proposés en boutons
    preset_labels: tuple = field(default_factory=tuple)   # libellés des raccourcis (sinon auto)


SPECS: dict[str, Spec] = {
    # --- 🛡️ Risque & plafonds ---------------------------------------------------------
    "strategy_cluster_max_positions": Spec(
        key="strategy_cluster_max_positions", code="pos", store="brain",
        kind="int", default=4, short="Positions",
        label="Positions simultanées max",
        effect="au-delà de ce nombre de positions REMPLIES, le cerveau ne prend plus rien.",
        example="4", presets=("2", "4", "6", "10")),
    "strategy_max_aggregate_r": Spec(
        key="strategy_max_aggregate_r", code="arisk", store="brain",
        kind="float", default=10.0, unit="%", short="Risque total",
        label="Plafond de risque total rempli",
        effect="somme des risques ouverts au-delà de laquelle le cerveau se met en pause.",
        example="6", presets=("4", "6", "10")),
    "manual_risk_default": Spec(
        key="manual_risk_default", code="mrisk", store="bot",
        kind="float", default=0.5, unit="%", short="Risque manuel",
        label="Risque par défaut des prises manuelles",
        effect="le % du compte proposé en premier quand TU prends un signal à la main.",
        example="0.5", presets=("0.25", "0.5", "1.0")),

    # --- 📡 Envoi des signaux d'étude (contrat cerveau) --------------------------------
    "strategy_signal_windows": Spec(
        key="strategy_signal_windows", code="swin", store="brain", kind="hours",
        short="Fenêtres",
        default="00:05,04:05,08:05,12:05,16:05,20:05",
        label="Fenêtres d'envoi (heures UTC)",
        effect="les seuls moments où les signaux d'étude partent ; entre deux, rien n'est envoyé.",
        example="08:05,12:05,16:05",
        presets=("00:05,04:05,08:05,12:05,16:05,20:05", "08:05,12:05,16:05,20:05", "08:05,20:05")),
    "strategy_signal_max_per_window": Spec(
        key="strategy_signal_max_per_window", code="smax", store="brain",
        kind="int", default=3, short="Par fenêtre",
        label="Nombre de signaux par fenêtre",
        effect="combien de signaux détaillés partent à chaque rendez-vous ; le reste en résumé.",
        example="3", presets=("1", "3", "5", "10")),
    "strategy_signal_min_score": Spec(
        key="strategy_signal_min_score", code="smin", store="brain",
        kind="int", default=50, short="Qualité min",
        label="Seuil de qualité",
        effect="un signal sous ce score n'est pas envoyé (il reste mesuré en shadow).",
        example="50", presets=("0", "40", "50", "70")),
    "strategy_signal_quiet": Spec(
        key="strategy_signal_quiet", code="squiet", store="brain",
        kind="switch01", default=0, short="Silence",
        label="Mode silencieux",
        effect="1 = plus aucun signal d'étude n'est envoyé, la mesure continue en coulisse.",
        example="0", presets=("0", "1"),
        preset_labels=("🔔 Envoyer les signaux", "🔕 Silence (mesure seule)")),

    # --- ⚖️ Le juge de la mesure (contrat cerveau G3) -----------------------------------
    "strategy_gate_hour_utc": Spec(
        key="strategy_gate_hour_utc", code="ghour", store="brain",
        kind="hour_utc", default=6, short="Heure du juge",
        bounds_hint="-1 = le juge ne passe jamais tout seul, seulement à la demande",
        label="Heure du passage du juge (UTC)",
        effect="l'heure à laquelle le juge relit toutes les mesures et rend ses verdicts.",
        example="6", presets=("6", "12", "22", "-1"),
        preset_labels=("Juge à 06:20 UTC (matin)", "Juge à 12:20 UTC", "Juge à 22:20 UTC",
                       "Jamais tout seul (à la demande)")),
    "strategy_gate_min_n": Spec(
        key="strategy_gate_min_n", code="gmin", store="brain",
        kind="int", default=30, short="Seuil du juge",
        label="Trades exigés avant un verdict",
        effect="tant qu'un panier n'a pas ce nombre de trades résolus, il reste EN MESURE.",
        example="30", presets=("20", "30", "50", "100")),

    # --- 🎙️ Briefs & rappels -----------------------------------------------------------
    "voice_brief_hours": Spec(
        key="voice_brief_hours", code="vhours", store="bot", kind="hours",
        default="07:00,13:00,20:00", short="Briefs",
        settings_attr="voice_brief_hours",
        label="Heures des briefs vocaux",
        effect="heures locales (UTC+1) auxquelles le brief vocal part tout seul.",
        example="07:00,13:00,20:00",
        presets=("07:00,13:00,20:00", "07:00,20:00", "08:00,13:00,20:00")),
    "trades_report_hours": Spec(
        key="trades_report_hours", code="thours", store="bot", kind="hours",
        default="07:00", short="Rappel trades",
        settings_attr="trades_report_hours",
        label="Heures du rappel « tes trades »",
        effect="heures locales du récapitulatif écrit : positions, ordres, état du compte.",
        example="07:00,20:00", presets=("07:00", "06:30", "07:00,20:00")),
}


@dataclass(frozen=True)
class Group:
    name: str
    title: str
    intro: str
    keys: tuple


GROUPS: dict[str, Group] = {
    "risk": Group(
        name="risk", title="🛡️ <b>Risque &amp; plafonds</b>",
        intro="Appliqué à chaud par le cerveau au cycle suivant (≤ 1 min), sans redémarrage.",
        keys=("strategy_cluster_max_positions", "strategy_max_aggregate_r",
              "manual_risk_default")),
    "signals": Group(
        name="signals", title="📡 <b>Envoi des signaux</b>",
        intro=("Les signaux d'étude ne partent plus en continu : ils sont regroupés à des "
               "<b>rendez-vous fixes</b>. À chaque rendez-vous, les <b>meilleurs d'abord</b> "
               "en détail, le reste en <b>résumé</b>. Rien n'est perdu : tout continue d'être "
               "mesuré, même ce qui n'est pas envoyé."),
        keys=("strategy_signal_windows", "strategy_signal_max_per_window",
              "strategy_signal_min_score", "strategy_signal_quiet")),
    "gate": Group(
        name="gate", title="⚖️ <b>Le juge de la mesure</b>",
        intro=("Le juge relit les trades RÉSOLUS de chaque panier (brique + horizon) et dit "
               "lesquels gardent le droit de piloter un ordre. Sous le seuil, aucun retrait "
               "a priori : le panier reste <b>en mesure</b>. Au-dessus, un panier perdant est "
               "<b>rétrogradé</b> — il continue d'être mesuré, il ne décide plus. "
               "Les verdicts se lisent dans 🧪 Modules."),
        keys=("strategy_gate_hour_utc", "strategy_gate_min_n")),
    "voice": Group(
        name="voice", title="🎙️ <b>Briefs &amp; voix</b>",
        intro="Appliqué immédiatement, sans redémarrage.",
        keys=("voice_brief_hours", "trades_report_hours")),
}


CODES: dict[str, str] = {sp.code: k for k, sp in SPECS.items()}
assert len(CODES) == len(SPECS), "codes de callback en double"


def by_code(code: str) -> str | None:
    """Code court d'un bouton → clé du réglage (None si le bouton est inconnu/périmé)."""
    return CODES.get(code)


def preset(key: str, index: str | int) -> str | None:
    """Raccourci n° i d'un réglage (le callback ne porte JAMAIS la valeur : budget 64 octets)."""
    try:
        return SPECS[key].presets[int(index)]
    except (KeyError, ValueError, TypeError, IndexError):
        return None


def preset_label(key: str, index: int) -> str:
    """Libellé du bouton raccourci : explicite pour un interrupteur, « Court : valeur » sinon."""
    spec = SPECS[key]
    if index < len(spec.preset_labels):
        return spec.preset_labels[index]
    return f"{spec.short} : {spec.presets[index]}{spec.unit}"


# --- bornes ------------------------------------------------------------------------------

def _rule(key: str):
    spec = SPECS[key]
    bounds = overrides.BOT_BOUNDS if spec.store == "bot" else overrides.BRAIN_BOUNDS
    if key not in bounds:
        raise KeyError(f"borne manquante pour {key}")
    return bounds[key]


def bounds_label(key: str) -> str:
    """Bornes en clair — RÉPÉTÉES telles quelles dans chaque message d'erreur."""
    spec = SPECS[key]
    rule = _rule(key)
    if overrides.is_hours_rule(rule):
        return (f"format HH:MM séparés par des virgules — de 1 à "
                f"{overrides.hours_max(rule)} créneaux")
    if spec.kind == "switch01":
        return "0 (envoyer les signaux) ou 1 (silence)"
    lo, hi = rule
    what = "nombre entier" if key in overrides.INT_KEYS else "nombre"
    txt = f"un {what} entre {overrides._num(lo)} et {overrides._num(hi)}"
    return f"{txt} ({spec.bounds_hint})" if spec.bounds_hint else txt


# --- valeurs actuelles -------------------------------------------------------------------

def default_of(key: str):
    spec = SPECS[key]
    if spec.settings_attr:
        return getattr(settings, spec.settings_attr, spec.default)
    return spec.default


def current(key: str):
    """Valeur appliquée MAINTENANT (fichier relu à chaud), défaut du service si rien n'est posé."""
    spec = SPECS[key]
    if spec.store == "bot":
        return overrides.bot_get(key, default_of(key))
    val = overrides.brain_all().get(key, "__absent__")
    if val == "__absent__":
        return default_of(key)
    try:
        overrides._check(overrides.BRAIN_BOUNDS, key, val)
    except ValueError:
        return default_of(key)              # valeur cassée dans le fichier : on montre le défaut
    return val


def is_default(key: str) -> bool:
    if SPECS[key].store == "bot":
        return key not in overrides._read(overrides._BOT_PATH)
    return key not in overrides.brain_all()


def format_value(key: str) -> str:
    spec = SPECS[key]
    val = current(key)
    if spec.kind == "switch01":
        return "1 — 🔕 silence" if int(val) == 1 else "0 — 🔔 envoi normal"
    if spec.kind == "hour_utc":
        # Une heure brute (« 6 ») ne dit pas quand ça tombe : on montre l'heure réelle du
        # passage, et le sens de la sentinelle -1 plutôt qu'un chiffre muet.
        hour = int(val)
        return ("-1 — jamais tout seul (à la demande)" if hour < 0
                else f"{hour} — passage à {hour:02d}:20 UTC")
    return f"{val}{spec.unit}"


# --- saisie libre ------------------------------------------------------------------------

_YES = {"1", "oui", "on", "silence", "vrai", "true"}
_NO = {"0", "non", "off", "normal", "faux", "false"}


def parse(key: str, raw) -> object:
    """Texte tapé par l'utilisateur → valeur valide, ou ValueError avec les BORNES en clair."""
    if key not in SPECS:
        raise ValueError("réglage inconnu")
    spec = SPECS[key]
    rule = _rule(key)
    txt = str(raw).strip()
    if not txt:
        raise ValueError(f"Rien de saisi. Attendu : {bounds_label(key)}.")
    if overrides.is_hours_rule(rule):
        try:
            return overrides.normalize_hours(txt, overrides.hours_max(rule))
        except ValueError as exc:
            raise ValueError(f"{exc}. Attendu : {bounds_label(key)} "
                             f"(exemple : {spec.example}).") from None
    if spec.kind == "switch01":
        low = txt.lower()
        if low in _YES:
            return 1
        if low in _NO:
            return 0
        raise ValueError(f"« {txt} » n'est pas compris. Attendu : {bounds_label(key)}.")
    try:
        val = float(txt.replace(",", ".").replace("%", "").replace(" ", ""))
    except ValueError:
        raise ValueError(f"« {txt} » n'est pas un nombre. Attendu : {bounds_label(key)} "
                         f"(exemple : {spec.example}).") from None
    if key in overrides.INT_KEYS:
        if val != int(val):
            raise ValueError(f"« {txt} » n'est pas entier. Attendu : {bounds_label(key)}.")
        val = int(val)
    lo, hi = rule
    if not (lo <= val <= hi):
        raise ValueError(f"« {txt} » est hors bornes. Attendu : {bounds_label(key)}.")
    return val


def apply(key: str, value) -> None:
    """Écrit la valeur (re-vérifiée par overrides : la borne est appliquée deux fois)."""
    if SPECS[key].store == "bot":
        overrides.bot_set(key, value)
    else:
        overrides.brain_set(key, value)


def set_from_text(key: str, raw) -> object:
    """parse + apply : le chemin unique de la saisie libre. ValueError = rien n'a été écrit."""
    value = parse(key, raw)
    apply(key, value)
    return value


# --- rendu ------------------------------------------------------------------------------

def prompt(key: str) -> str:
    """Invite de saisie : valeur actuelle, effet, bornes, exemple — tout est dit avant d'écrire."""
    # Libellés/effets/bornes = textes MAISON (aucun caractère HTML) : on ne les échappe pas,
    # sinon les apostrophes s'affichent en &#x27;. Seules les VALEURS lues sur disque le sont.
    spec = SPECS[key]
    return (
        f"✍️ <b>{spec.label}</b>\n\n"
        f"• Valeur actuelle : <b>{texts.esc(format_value(key))}</b>\n"
        f"• Effet : {spec.effect}\n"
        f"• Bornes : {bounds_label(key)}\n"
        f"• Exemple : <code>{texts.esc(spec.example)}</code>\n\n"
        "Écris ta valeur ci-dessous. Rien n'est modifié tant qu'elle n'est pas valide — "
        "une valeur refusée te laisse dans la saisie."
    )


def setting_lines(key: str) -> str:
    spec = SPECS[key]
    tag = "" if not is_default(key) else " <i>(défaut)</i>"
    return (f"• <b>{spec.label}</b> : <code>{texts.esc(format_value(key))}</code>{tag}\n"
            f"   ↳ {spec.effect}\n"
            f"   ↳ bornes : {bounds_label(key)}")


def render_group(name: str, extra: str = "") -> str:
    """Écran complet d'une rubrique : valeur actuelle + bornes + effet de CHAQUE réglage."""
    grp = GROUPS[name]
    parts = [grp.title, "", grp.intro, ""]
    if extra:
        parts += [extra, ""]
    parts.append("\n\n".join(setting_lines(k) for k in grp.keys))
    parts += ["", "✍️ « Saisir ma valeur » ouvre l'écriture libre : tu tapes ce que tu veux, "
                  "dans les bornes."]
    return "\n".join(parts)


def group_of(key: str) -> str:
    for name, grp in GROUPS.items():
        if key in grp.keys:
            return name
    return "risk"
