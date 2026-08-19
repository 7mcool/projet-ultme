"""Configuration Order Flow, lue depuis l'environnement (.env)."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


def _parse_kv(raw: str, cast):
    """« H4:1.0,H1:0.6 » → {"H4": 1.0, "H1": 0.6}. Une paire illisible est ignorée sans lever :
    un réglage mal tapé ne doit jamais empêcher le cerveau de démarrer."""
    out: dict = {}
    for part in (raw or "").replace(";", ",").split(","):
        if ":" not in part:
            continue
        k, v = part.split(":", 1)
        try:
            out[k.strip().upper()] = cast(v.strip())
        except (TypeError, ValueError):
            continue
    return out


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False)

    crypto_exchange: str = "binance"
    crypto_market: str = "spot"
    crypto_symbols: str = "BTCUSDT,ETHUSDT"

    crypto_candle_seconds: int = 60
    crypto_orderbook_depth: int = 20
    crypto_ob_imbalance_levels: int = 10
    crypto_imbalance_ratio: float = 3.0
    crypto_big_trade_quote: float = 100000.0
    crypto_big_trade_pctl: float = 99.0
    crypto_speed_window_s: int = 10

    crypto_max_rest_requests_per_minute: int = 60
    crypto_max_ws_subscriptions: int = 50
    crypto_reconnect_delay_ms: int = 1000
    crypto_max_reconnect_delay_ms: int = 30000
    crypto_data_retention_hours: int = 168

    crypto_alert_cooldown_s: int = 600
    crypto_score_weights: str = "delta:0.25,cvd:0.2,ob:0.25,speed:0.1,bigtrade:0.2"
    # Alertes MINIMALES par defaut (demande user : juste l'essentiel) :
    crypto_alert_score_min: int = 70          # n'alerte que si |score| >= 70 (pression forte)
    crypto_alert_ob_enabled: bool = False     # alerte "pression carnet" OFF (trop frequente)
    crypto_alert_bigtrade_min: float = 0.0    # alerte gros-trade OFF (0). >0 = seuil en devise de cotation

    crypto_database_url: str = ""
    crypto_telegram_bot_token: str = ""
    crypto_telegram_chat_id: str = ""
    # Pont vers OMNI : ecrit OF_<BASE>.txt (score) dans le Common/Files de MT5 pour que l'EA le lise. Vide = off.
    crypto_bridge_dir: str = ""

    # --- Order flow avancé (capacités dormantes activées) : volume profile / footprint / absorption ---
    crypto_advanced_of: bool = True           # branche VP/footprint/absorption dans le snapshot crypto
    crypto_of_bin_size: float = 0.0           # taille de bin prix (0 = auto : ~tick*10 estimé par symbole)
    crypto_absorption_ratio: float = 3.0      # stacked imbalance : ratio buy/sell pour "absorption"
    crypto_absorption_min_vol: float = 0.0    # volume min par niveau pour compter une absorption

    # --- Cerveau stratégie zone-based (service omni-strategy) ---
    strategy_enabled: bool = False
    strategy_symbols: str = ""                 # vide = tous les instruments du registre
    # 23/07 (décision user « retirer juste les problématiques ») : instruments SUIVIS et MESURÉS
    # (cartographiés, persistés, résolus en shadow) mais RETIRÉS DU LIVE — leurs setups ne sont pas
    # publiés au feed → aucun ordre réel. Peu liquides / à souci : HK50m (lot<min), XPTUSDm, USDCNHm.
    # Vider la liste les remettrait tous en live. Orthogonal à strategy_symbols (qui, lui, décide qui
    # est PROCESSÉ tout court).
    strategy_shadow_symbols: str = "HK50m,XPTUSDm,USDCNHm"
    # 23/07 (mesuré) — HORIZONS retirés du LIVE mais gardés en shadow. Le M15 (intraday) est le flux le
    # plus FAIBLE (mesuré avg -0.028R sur 289 setups vs H1 +0.128R) et le plus bruyant, et le boulet du
    # backtest (-3000R scalp/sweep M15). On le mesure encore mais on ne pose plus d'ordre live dessus.
    # Valeurs = labels d'horizon (meta['horizon']) : intraday=M15, day=H1, swing=H4. Vider = tous live.
    # 31/07 : cette liste ne vaut plus que pour le scénario A (limite). Mesure à cette date, moteur
    # vivant, issues tranchées : A sur M15 = -6.05R sur 365 (49.0 % WR) → reste en shadow, confirmé
    # perdant. B sur M15 = +34.47R sur 211 (57.8 % WR) → c'est le premier gisement du système, il
    # n'avait aucune raison d'être puni pour l'horizon de A. D'où la liste séparée ci-dessous.
    strategy_shadow_horizons: str = "intraday"
    # 31/07 — HORIZONS en shadow POUR LE SCÉNARIO B uniquement. Vide = B live sur les trois horizons.
    # Pourquoi vide : B est mesuré positif sur les TROIS (H4 +8.00R/24, H1 +7.00R/47, M15 +34.47R/211),
    # signe constant, donc aucun horizon à retirer. Séparer les deux listes évite le défaut du 23/07,
    # où retirer M15 (juste pour A) éteignait aussi le meilleur flux mesuré du système.
    strategy_shadow_horizons_b: str = ""
    strategy_loop_seconds: int = 5             # ré-arme rapide (crypto order flow)
    strategy_refresh_seconds: int = 300        # recartographie zones/biais (clôture H4/D1)
    strategy_zone_expiry_hours: int = 48
    strategy_of_arm_min: int = 25
    strategy_of_max_age_seconds: int = 30       # état Binance plus ancien = périmé
    strategy_of_require_fresh_for_execution: bool = True  # Shadow collecté, exécution bloquée
    strategy_of_veto_enabled: bool = True       # contradiction OF → veto dur (shadow terminé 22/07)
    strategy_bars_max_age_seconds: int = 900    # EA détaché / export figé = aucune nouvelle décision
    strategy_fvg_needs_sweep: bool = False     # False = FVG peut armer via confirmation (on MESURE le sweep) ;
                                               # True = FVG jamais seule (exige sweep). Défaut souple = plus de setups à mesurer.

    # --- Filtres FVG (Phase B, 22/07) — shadow d'abord, porte dure après mesure ---
    # Filtre FVG morte : mit=1 + imbalance_restante <= seuil = zone déjà comblée (SMC:288). 33% des
    # mit=1 ont imbalance_restante=0. Annoté dans meta["fvg_dead_observed"]. enforce=True → status "fvg_dead".
    strategy_fvg_min_imbalance_restante: float = 0.05   # fraction restante du gap (0.05 = 5%)
    strategy_fvg_dead_zone_enforce: bool = False        # True = bloquer les zones mortes

    # Filtre FVG trop fine : zone_width_atr < seuil = zone dans le bruit (spread/slippage dominent).
    # Le plancher 1 ATR protège déjà le stop — ce filtre évite juste d'armer pour rien.
    # Mesuré : FVG <0.05 ATR → PF 0.93 (n=448), 0.05-0.10 ATR → PF 1.05 (n=452, PROFITABLE).
    # Seuil conservateur à 0.05 ATR. Annoté dans meta["fvg_thin"].
    strategy_fvg_min_width_atr: float = 0.05            # largeur minimale de zone en ATR
    strategy_fvg_thin_enforce: bool = False             # True = bloquer les FVG trop fines

    # Bonus near=Y : zone proche du prix = actionable (mesuré PF 2.04 quand near=Y & mit<=1).
    # Ajoute +0.5 au score brut _quality_raw quand dist_atr <= seuil. Pas de blocage, juste un boost.
    strategy_near_bonus_threshold_atr: float = 0.5      # distance prix→zone en ATR pour bonus "near"

    # --- Filtre session (Phase B, 22/07) — shadow d'abord ---
    # Sessions toxiques mesurées : Asia 26% win, NY-seul 32%, Hors-session 33%.
    # London/Overlap 38% (au seuil de rentabilité). Liste vide = observation seule.
    # Utilise killzone_session() de shadow.py (UTC-based).
    strategy_session_veto_list: str = ""                 # "asia,newyork" pour bloquer les pires
    strategy_session_veto_enforce: bool = False          # True = bloquer les setups en session toxique

    # --- SL variable piloté par la zone (Phase C, 22/07) — shadow d'abord ---
    # Le plancher fixe 1.0 ATR est remplacé par une distance proportionnelle à la GÉOMÉTRIE de la zone.
    # stop_dist = clamp(zone_width * zone_mult * ATR, min_atr * ATR, max_atr * ATR).
    # Résultat : zones étroites (0.26 ATR) → SL réduit (0.52 ATR), zones larges → SL élargi (max 1.5 ATR).
    # ATTENTION : la tentative +0.50 ATR uniforme a échoué (−2.73R). Cette approche est DIFFÉRENTE :
    # on RÉTRÉCIT pour les zones étroites, on ÉLARGIT pour les zones larges. Mesuré en shadow d'abord.
    # --- CHoCH intrazone (Phase C, 22/07) — confirmation d'entrée ---
    # Exige un CHoCH (cassure de structure) dans le sens du trade sur les LTF bars quand la zone
    # est touchée. C'est la confirmation que les cours enseignent (DEEP_SMART_MONEY_CONCEPTS.md:65).
    # Shadow d'abord : quand True, le CHoCH bonus le score mais son absence ne bloque pas l'entrée.
    strategy_require_choch_intrazone: bool = False        # True = exiger CHoCH intrazone
    # 23/07 — SEUIL MINIMAL DE CONFIRMATION (mesuré en shadow, hors XAU manuel) : n'armer la limite que
    # si la réaction au POI est FRANCHE (confirm_score >= seuil). Mesure sur 361 setups du moteur vivant :
    # confirm_score < 0.5 => -7R (perdant) ; >= 0.5 => +6R (gagnant, edge porté par CHoCH 0.85 / sweep 0.5 /
    # rejet de corps franc). Corrige la porte P1 relâchée (le code armait sur une mèche molle). 0.0 = OFF
    # (ancien comportement). Réversible ; la zone reste CARTOGRAPHIÉE et MESURÉE même non armée (shadow).
    #
    # 31/07 — REMIS À 0.0 (observation seule). La porte a été RE-MESURÉE sur la base élargie et elle ne
    # trie RIEN — elle trie même à l'envers : les setups qu'elle REJETTE font 59.8 % (n=82) contre
    # 55.4 % (n=323) pour ceux qu'elle garde. La mesure du 23/07 (-7R contre +6R sur 361 setups) ne
    # s'est pas reproduite en élargissant l'échantillon : c'était du bruit, pas un seuil. Règle d'or de
    # la charte — une porte DURE ne se garde pas sans apport mesuré. Le score reste calculé, journalisé
    # et mesurable : on peut la remettre le jour où un seuil sépare vraiment.
    strategy_confirm_min_score: float = 0.0

    strategy_sl_variable_enabled: bool = False           # True = SL piloté par la zone (pas 1.0 ATR fixe)
    strategy_sl_zone_mult: float = 2.0                   # coefficient multiplicateur largeur de zone
    strategy_sl_min_atr: float = 0.5                     # plancher bas (jamais < 0.5 ATR)
    strategy_sl_max_atr: float = 1.5                     # plafond haut (jamais > 1.5 ATR)

    strategy_telegram_bot_token: str = ""      # token du bot OMNI (réutilisé)
    strategy_telegram_chat_ids: str = ""       # admin + oncle (allowed_ids)

    # --- IA (DeepSeek) : commentaire d'ANALYSE sur les signaux d'étude (jamais filtrage d'entrée) ---
    deepseek_api_key: str = ""
    deepseek_model: str = "deepseek-chat"          # FLASH : rapide/éco, commentaire courant des signaux
    deepseek_model_pro: str = "deepseek-reasoner"  # PRO : raisonnement profond, hi-qualité ⭐⭐⭐⭐⭐ + sizing 1×/j
    deepseek_base_url: str = "https://api.deepseek.com"
    # SEUIL IA (contrat L4, 20/07) : l'avis DeepSeek n'est demandé QUE si score100 >= min_score OU
    # stars >= min_stars. Avant : min_stars=0 → ~25 appels/jour sans valeur (l'IA commentait des
    # signaux standards que personne n'étudie). L'IA reste SHADOW : elle ne décide toujours rien.
    # 31/07 — APPEL PAR SETUP DÉSACTIVÉ (seuils volontairement inatteignables ; 0/0 = tout appeler).
    # Trois raisons, dans cet ordre :
    #  1. INJUGEABLE : 53 verdicts écrits sur 1598 setups (3.3 %). À ce taux on ne peut ni la défendre
    #     ni la condamner — on paie pour une chose qu'on ne mesure pas.
    #  2. LA PORTE ELLE-MÊME EST CASSÉE : elle s'ouvre sur `stars >= 4`, or l'utilisateur a fait retirer
    #     les étoiles le 23/07 précisément parce qu'elles trient mal (les 4-5⭐ étaient les pires).
    #     On sélectionnait donc les setups à commenter avec un critère mesuré à l'envers.
    #  3. AUCUN PAYOFF : la charte exclut déjà l'IA de la décision d'entrée (filtrage mesuré NUL,
    #     AUC≈0.50). Même jugée bonne, elle ne pourrait rien décider. Le SEUL rôle IA défendable —
    #     le sizing 1×/jour (cron ai_pairs.sh) — est ailleurs et reste ACTIF, intact.
    # Remettre 4 / 75 (ou 0 / 0) suffit à la rallumer si un jour on veut la juger pour de bon.
    strategy_ai_min_stars: int = 999           # 999 = jamais (désactivé). 4 = ancien seuil « rareté »
    strategy_ai_min_score: int = 101           # 101 = jamais (le score est borné à 100). 75 = ancien seuil
    strategy_ai_pro_stars: int = 4             # dès 4⭐ → DeepSeek PRO (reasoner) = analyse PROFONDE À FOND (pas un commentaire creux)
    strategy_dedup_daily: bool = False         # OBSOLÈTE (remplacé par le cycle de vie ci-dessous) ; laissé pour compat
    # --- CYCLE DE VIE des signaux d'étude : 1 setup = 1 opportunité (NOUVEAU→MAJ→CLÔTURÉ), jamais répétée ---
    strategy_lifecycle: bool = True            # True = un setup n'est annoncé qu'UNE fois + MAJ (TP1) + clôture ; jamais de répétition
    strategy_signal_close_grace_min: int = 30  # un setup pas revu depuis N min = CLÔTURÉ (invalidé). Grâce anti-flicker (order flow)
    # --- SIGNAUX D'ÉTUDE = RENDEZ-VOUS, PAS ROBINET (décision utilisateur 20/07) ---
    # POURQUOI : envoyés au fil de l'eau, les signaux d'étude arrivaient sans cesse, entrelacés avec
    # leurs propres invalidations — rien d'étudiable. Ils partent désormais à des HEURES FIXES (UTC),
    # juste après chaque clôture H4 (le moment où la carte des zones vient d'être refaite), en nombre
    # PLAFONNÉ et au-dessus d'un SEUIL de qualité. Ce qui n'est pas envoyé n'est pas perdu : c'est
    # enregistré, mesuré, visible dans /signaux, et compté dans le résumé de fenêtre.
    # Les notifications de TRADES (ordre placé / exécuté / clôturé) ne sont PAS concernées.
    # Les quatre réglages sont relus À CHAUD via tg_bridge/BRAIN_OVERRIDES.json (panneau ⚙️ du bot).
    strategy_signal_windows: str = "00:05,04:05,08:05,12:05,16:05,20:05"  # heures UTC "HH:MM,…"
    strategy_signal_max_per_window: int = 3    # plafond par rendez-vous : les MEILLEURS d'abord (borne 1-20)
    strategy_signal_min_score: int = 50        # sous ce score100, aucun envoi (mesure poursuivie) (borne 0-100)
    strategy_signal_quiet: int = 0             # 1 = AUCUN signal d'étude ; la mesure, elle, continue
    # --- Garde-fous FUSION (mesurés d'abord, gate dur seulement si activé) ---
    strategy_abnormal_atr_k: float = 3.5       # bougie H4 anormale si amplitude > k·ATR (spike = piège)
    strategy_veto_abnormal: bool = False       # True = ne pas armer sur bougie anormale (défaut : annoter+mesurer)
    # DÉSACTIVÉ 23/07 (décision utilisateur, sans plan, « remplace-le par mieux ») : ce float GLOBAL
    # bloquait TOUT le book d'un coup dès AI_NEWS<=seuil, aveugle à la devise (constaté : AI_NEWS=0.60
    # <= 0.65 → BLOCK_NEWS sur EURUSD/USDJPY/US500/BTC/USOIL… alors qu'aucun event ne les concernait).
    # Doublon devenu nuisible : news.py le remplace déjà par un kill-switch PAR DEVISE et FENÊTRÉ
    # (bloque un symbole ±window_min autour d'un event HIGH de SES devises) — défensif, fidèle aux cours,
    # là où le filtrage news global est mesuré FAIBLE (AUC≈0.5). 0 = float global OFF (le bon garde-fou reste).
    strategy_news_kill_below: float = 0.0      # KILL-SWITCH news global (repli) : bloque si AI_NEWS <= seuil ; 0 = OFF (remplacé par le gate par-devise de news.py)
    # Calendrier avancé PAR DEVISE (NEWS_CAL.csv) : bloque un symbole ±window_min autour d'un event HIGH de SES
    # devises (défensif = ne pas trader dans la mine) ; warn_min = fenêtre d'annotation seule (prévenir sans bloquer).
    strategy_news_window_min: int = 30
    strategy_news_warn_min: int = 180
    strategy_tc_max_age_hours: float = 12.0    # TC périmé = neutre, jamais veto/boost
    strategy_synergy_veto_enabled: bool = False # shadow: contradiction annotée, jamais supprimée avant mesure
    strategy_tv_max_age_hours: float = 2.0     # ratings horaires
    strategy_macro_max_age_hours: float = 6.0
    strategy_ai_max_age_hours: float = 6.0
    strategy_news_max_age_minutes: int = 30
    strategy_calendar_max_age_hours: float = 12.0
    # NEWS fail-safe : le kill-switch ne doit PAS s'effacer en silence si le feed manque/périme. Si on EXIGE
    # le feed et qu'AI_NEWS.txt est absent ou trop vieux → on bloque (fail-safe) au lieu de trader à l'aveugle.
    strategy_news_require_feed: bool = False   # True = feed news obligatoire (live) → BLOCK_NEWS_STALE si absent/périmé
    strategy_news_max_age_min: int = 20        # âge max (min) d'AI_NEWS.txt avant de le juger périmé (fail-safe)

    # --- Fidélité aux cours (câblage des briques SMC déjà présentes ; config-gated pour préserver la mesure) ---
    strategy_pd_dealing_range: bool = False    # True = gate premium/discount sur le DEALING RANGE H4 (cours) ;
                                               # False (défaut = mesure actuelle) = impulsion locale de la zone.
                                               # Le fib dealing-range est TOUJOURS annoté (pd_range_fib) → mesurable.
    strategy_choch_perime: bool = True         # True = zone INVALIDÉE si un CHoCH contre le biais survient après sa
                                               # formation (péremption fidèle ; ne fait que RETIRER des zones =
                                               # conservateur). False = péremption par mitigation seule (ancien).
    strategy_multi_ob: int = 3                 # nb max d'Order Blocks récents cartographiés par sens (1 = ancien).
                                               # Enrichit la CARTE des POI ("cartographier à l'avance") ; le dedup
                                               # garde toujours 1 setup/sens à l'armement.
    strategy_equal_tol_atr: float = 0.10       # tolérance (×ATR) des equal highs/lows (liquidité annotée). 0 = off.

    # ── INJONCTIONS DE CORRECTION DU 2026-08-17 (utilisateur) — module strategy/retest.py ────────
    # Le moteur historique armait une limite dès qu'une zone du bon sens existait, AVANT toute
    # cassure, sans exiger de prise de liquidité, avec le stop calé sur le bord de la zone. Les
    # injonctions interdisent les trois. Quand `retest_enforce` est vrai, un ordre n'existe que si
    # les SEPT termes du §13/§14 sont réunis : cassure confirmée par clôture · zone de retest
    # identifiée · liquidité identifiée · scénario de liquidité validé · zone d'invalidation
    # identifiée · SL derrière la structure · R:R acceptable.
    #
    # HONNÊTETÉ : cette règle est FIDÈLE aux injonctions, elle n'est PAS mesurée. Ce qui est mesuré,
    # c'est que l'ancienne perdait (−0,013 R sur 1 339 trades résolus ; −0,167 R sur 12 XAUUSD).
    # Durcir les conditions réduit le nombre de trades ; cela ne crée pas un avantage par soi-même.
    # RISQUE PAR TRADE, en % de l'ÉQUITÉ VIVANTE (donc composé : le compte monte, le lot monte).
    # 1.0 = la charte (0,5-1 %). Décision utilisateur du 2026-08-19 : 2.0 sur le compte démo de
    # 1 000 $. CE QUE ÇA VEUT DIRE, en clair : 2 % double la vitesse de croissance ET la vitesse de
    # perte. Dix pertes d'affilée = −18 % du compte ; l'EA plafonne de toute façon à
    # ZoneRiskPercentMax, qui doit être relevé en même temps sinon le plafond gagne en silence.
    strategy_risk_pct_base: float = 1.0
    strategy_retest_enforce: bool = True
    strategy_retest_min_body: float = 0.35     # corps minimal de la bougie de rejet (fraction de son amplitude)
    strategy_retest_lookback_ltf: int = 8      # bougies d'exécution examinées pour le rejet
    strategy_retest_exiger_reprise: bool = True  # exiger AUSSI la reprise de structure sur l'UT d'exécution (§5)
    strategy_retest_sl_buffer_atr: float = 0.20  # tampon anti-mèche sous l'invalidation, en ATR (§6)
    strategy_retest_min_stop_atr: float = 1.0    # plancher : un stop n'est jamais collé (mesuré : SL large domine)
    strategy_retest_max_stop_atr: float = 3.5    # au-delà, la distance d'invalidation est jugée absurde → pas de plan
    strategy_retest_rr: float = 1.0              # TP = rr × risque. 1R = ce que la mesure retient (FIX 1R domine)
    # LOT 3 — un pivot n'est validé qu'après quelques bougies : en ne regardant QUE le dernier pivot,
    # un BOS vieux de quelques bougies était OUBLIÉ (OB disponible 5,1 % des tours ; 72 % avec k=3).
    # La DÉFINITION du BOS ne change pas (clôture du corps au-delà d'un swing + displacement ≥ 0.50).
    strategy_bos_lookback_pivots: int = 3      # nb de derniers pivots du sens examinés pour retrouver le BOS
    # LOT 5 — marge ANTI-MÈCHE du SL structurel, en ATR (cours : « juste au-delà du distal, jamais
    # collé ; la marge dépend de l'UT et de la volatilité »). Bornée dans entry.sl_buffer().
    strategy_sl_buffer_atr: float = 0.15
    # LOT 4 — second plan sur la MÊME zone : cassure confirmée (ordre STOP), zone_id suffixé « :B ».
    # True = le scénario B est GÉNÉRÉ (et donc mesuré via omni_setups). Le laisser True garde la MESURE.
    strategy_scenario_b: bool = True
    # 23/07 (décision user « désactive et met en shadow ») : le scénario B (ordre STOP) est tagué
    # NON_ENSEIGNÉ (aucune source dans les cours). Par défaut il passe en SHADOW : il reste bâti,
    # persisté et résolu (mesure intacte) mais N'EST PLUS PUBLIÉ au feed → aucun ordre STOP live,
    # uniquement des limites (fidèle aux cours). True le remettrait live (à décider sur mesure).
    #
    # 31/07 — REMIS EN LIVE, décision explicite de l'utilisateur (« remets tout ce qui marche même si
    # ça ne respecte pas les cours »). Ce que la MESURE disait au moment de la décision (moteur vivant,
    # setups résolus, scénario B contre scénario A sur la MÊME zone) :
    #     M15 : 58.6 % (n=191) contre 49.4 % (n=342)
    #     H1  : 57.8 % (n=45)  contre 55.6 % (n=72)
    #     H4  : 66.7 % (n=24)  contre 46.9 % (n=32)   →  +48 R (B) contre +2 R (A)
    # C'est la CONSTANCE sur les trois horizons qui rend le signal crédible ; H4 seul (n=24) ne
    # prouverait rien. Objectif FIXE à 1R → le seuil de rentabilité est 50 % de réussite.
    # CE QUE ÇA NE DIT PAS : B reste NON ENSEIGNÉ, et une mesure shadow n'est pas une preuve
    # d'exécution réelle (le réel plafonne à 44.3 % sur 79 trades). Le jumelage A↔B (champ `twin`)
    # interdit de porter les deux plans d'une même zone à la fois : l'exposition par zone n'augmente
    # donc PAS. Réversible à tout instant (repasser False).
    #
    # 31/07, QUELQUES HEURES PLUS TARD — REMIS EN SHADOW. La contre-épreuve adversariale a DÉTRUIT la
    # justification ci-dessus : l'avantage de B est un ARTEFACT DE SÉLECTION, pas un edge.
    #   • B se remplit à 68.7 %, A à 41.1 % → ce ne sont pas deux versions du même trade, ce sont deux
    #     POPULATIONS différentes. Les comparer globalement n'a aucun sens.
    #   • Sur les 165 zones où LES DEUX se remplissent (seule comparaison honnête), A gagne 64.8 %
    #     contre B 47.9 % (A gagne seul 35 fois, B gagne seul 7 fois).
    #   • Et cette inversion tombe à son tour : A se remplit AVANT B, donc A est déjà à ~45 % du chemin
    #     vers sa cible quand B entre. Aucun des deux sens n'est fiable.
    # B n'est donc ni prouvé gagnant ni prouvé perdant. Règle d'or : pas de porte dure sans apport
    # mesuré → retour en shadow, où il continue d'être bâti, persisté et résolu. Ce commentaire reste
    # pour qu'on ne refasse pas le raisonnement faux : « B bat A » sur des taux bruts est une COMPARAISON
    # DE POPULATIONS À TAUX DE REMPLISSAGE DIFFÉRENTS, jamais une preuve.
    #
    # 31/07, FIN DE JOURNÉE — REMIS EN LIVE, sur DEMANDE EXPLICITE ET RÉITÉRÉE de l'utilisateur
    # (« remets tout ce qui marche même si ça ne respecte pas les cours », puis, après lui avoir
    # présenté la réfutation ci-dessus et les trois autres options : « remets B en live quand même »).
    # Décision assumée en Zone 1 (démo = liberté totale, charte). Claude a dit la mesure ; l'utilisateur
    # tranche. Ce que la mesure dit, une dernière fois, pour que personne ne se raconte d'histoire :
    #   • comparaison correcte = PAR OPPORTUNITÉ (jumeaux exacts, ordre jamais rempli = 0 R, mêmes
    #     zones) : sur 368 paires, B fait +0.115 R de mieux que A... pour un bruit de ±0.115 R.
    #     AU BORD DU BRUIT, PAS AU-DESSUS (1 chance sur 8 à 1 sur 10 de l'obtenir par hasard) ;
    #   • l'écart naît sur 4 JOURS : 21-27/07 = +0.004 R (zéro absolu, 209 paires) ; 28-31/07 = +0.262 R ;
    #   • 4 % de glissement sur la jambe stop — UN QUART DE PIP sur EURUSD — l'efface entièrement.
    #     Le simulateur remplit au prix du déclencheur : l'écart mesuré est plus petit que son erreur ;
    #   • ce n'est pas « stop contre limite » à conditions égales : A attend un repli de 1.60 ATR,
    #     B paie 0.26 ATR de continuation. DEUX PARIS DIFFÉRENTS.
    # Donc : B n'est PAS prouvé gagnant. Il est remis en live pour être mesuré EN EXÉCUTION RÉELLE,
    # ce qu'aucune mesure shadow ne peut remplacer (le juge ne facture aucun coût, et le stop de
    # cassure est justement là où le glissement est le pire). Le jumelage A↔B (champ `twin`) interdit
    # de porter les deux plans d'une même zone à la fois : l'exposition par zone n'augmente PAS.
    # CONDITION DE MORT, à vérifier sur des setups créés APRÈS aujourd'hui : si B ne tient pas
    # ≥ 51 % sur n≥100 nouveaux setups, ou si son écart réel avec A reste sous le bruit une fois le
    # glissement facturé, il repasse en shadow. Réversible à tout instant (repasser False).
    strategy_scenario_b_enforce: bool = True

    # --- TROIS HORIZONS EXÉCUTÉS (décision utilisateur 20/07, cadrée par les cours) ---
    # Un même symbole est cartographié sur TROIS unités de temps : H4 = swing (existant),
    # H1 = day trading, M15 = intraday. Le biais D1→H4 reste un VETO pour les trois (charte).
    # POURQUOI des garde-fous par horizon : un flux court produit MÉCANIQUEMENT plus de signaux
    # que le swing ; sans plafond ni risque réduit il mangerait toute l'exposition du compte et
    # rendrait la mesure du swing illisible. Les valeurs ci-dessous ne sont PAS mesurées — ce sont
    # des bornes de prudence assumées, à réviser quand chaque horizon aura son propre n>=30.
    strategy_horizons: str = "H4,H1,M15"                       # horizons exécutés (ordre = priorité)
    # 31/07 — REMIS À 1.0 PARTOUT. La charte dit « sizing = risque$/distance (0.5–1 %), ÉGAL pour tous
    # les setups » ; ce n'était pas le cas. Mesuré sur les 81 trades réels : H4 0.494 %, H1 0.294 %,
    # M15 0.180 % — soit exactement les multiplicateurs ci-dessus. Conséquence : 67 trades sur 81 sous
    # la fourchette de la charte, 0 au-dessus, et surtout le R et les dollars ne parlaient plus de la
    # même chose (un trade M15 pesait autant en R mais un tiers en argent), ce qui rendait le bilan en
    # dollars illisible. Les bornes étaient explicitement provisoires « à réviser quand chaque horizon
    # aura son propre n>=30 » : on y est (H1 n=72, M15 n=342 setups résolus).
    # CE QUE ÇA NE FAIT PAS : ça ne change RIEN à l'espérance en R. Ça aligne seulement l'argent sur la
    # mesure — donc les gains ET les pertes en dollars grossissent à la même vitesse. Les plafonds par
    # horizon, le cluster, le −2 %/jour et les 3 pertes → pause restent en place et non modifiés.
    strategy_horizon_risk_mult: str = "H4:1.0,H1:1.0,M15:1.0"  # multiplicateur du risque par horizon
    strategy_horizon_max_positions: str = "H4:4,H1:3,M15:2"    # plafond de signaux suivis par horizon

    # --- Cluster / exposition agrégée (garde-fou compte ; défaut = observation seule, décision user 14/07) ---
    strategy_cluster_max_positions: int = 2    # positions + pending zone simultanés (charte ~2 pos/2R)
    strategy_max_aggregate_r: float = 2.0      # somme des risques en % (charte ~2 pos/2R)

    # --- PLAFOND « risque cumulé par ACTIF ET par SENS » — EN OBSERVATION, ne bloque RIEN ---
    # Le vrai empilement mesuré le 21/07 n'est pas le jumeau A/B (qui partage son risque) : ce sont
    # DEUX IDÉES DIFFÉRENTES sur le même actif, même sens, horizons différents, chacune à taille
    # pleine. Cas réel : AUDUSD long M15 (0,2740 %) + H1 (0,4196 %) ouverts la MÊME MINUTE =
    # 0,6936 % sur un seul actif, net −13,67 $.
    # Les cours ne chiffrent AUCUN plafond de positions simultanées (les seuls chiffres sont 10-20
    # positions PAR MOIS) ; ils disent seulement de préférer des actifs à CORRÉLATION NULLE
    # (DEEP_SMART_MONEY_CONCEPTS.md:540-542). Poser une porte serait donc inventer une règle.
    # Décision utilisateur du 21/07 : MESURER D'ABORD. Ce seuil ne sert qu'à annoter ce qu'un
    # plafond AURAIT refusé — aucun setup n'est retenu, aucun ordre n'est touché.
    strategy_cap_symbole_sens_pct: float = 0.50   # % d'équité ; 0 = pas d'annotation.
    # ACTIVÉ le 22/07 sur décision utilisateur (« fait ce que les cours disent »). Mesuré : sur 17
    # empilements réels, la 2e jambe a perdu 13 fois / gagné 4 (−9,28 R évités), et 10/17 étaient
    # CORRÉLÉS (gagnent/perdent ensemble = un seul pari doublé). Les cours : « préférer des positions
    # à CORRÉLATION NULLE », jamais deux fois le même pari (DEEP_SMART_MONEY_CONCEPTS.md:540-542).
    # ACTIVÉ le 22/07 sur DÉCISION EXPLICITE : « cap dur, 1 seul ordre par actif+sens » — application
    # stricte des cours (« jamais deux fois le même pari »). Conséquence assumée : sur un actif à sens
    # unique, seul le PLUS HAUT horizon s'arme (H1/M15 refusés). L'utilisateur a choisi l'anti-empilement
    # plutôt que les 3 horizons sur ces actifs. Le cap est une règle de COMPTE (une idée par actif+sens),
    # pas un seuil de % — cf. _annoter_plafond_shadow. Blocage SOUPLE : n'annule jamais un ordre posé.
    strategy_cap_symbole_sens_enforce: bool = True

    # --- FENÊTRE D'OBSERVATION « juste après une perte » (par instrument) — AUCUNE RETENUE ---
    # HISTOIRE (21/07) : j'en avais fait une PORTE (60 min, 4 h après 2 pertes) après l'incident
    # USDCHF. C'était une INVENTION. L'utilisateur ne l'a jamais demandée, et AUCUN cours ne la
    # prescrit : zéro occurrence de « par actif / par paire » dans tout formations/. Les cours
    # bornent par SÉANCE et par COMPTE (« arrêter de trader après 3 trades perdants consécutifs »,
    # DEEP_ALTI_SUPPORTS.md:528 ; « perte journalière max −2 % », LA_METHODE_FORMATIONS.md:295) et
    # disent l'INVERSE sur la re-entrée (« après une perte, ne pas abandonner : revenir chercher la
    # prochaine opportunité », DEEP_STRATEGIE_RENTABLE.md:208).
    # Ce qui reste : une simple ANNOTATION des setups posés dans cette fenêtre, pour garder la
    # question MESURABLE. Rien n'est bloqué, rien n'est retiré du feed. Règle d'or de la charte :
    # observation d'abord, porte dure seulement après un apport mesuré.
    strategy_loss_pause_min: int = 60           # fenêtre d'observation après 1 perte (min). 0 = pas d'annotation.
    strategy_loss_pause_repeat_min: int = 240   # fenêtre après 2 pertes consécutives sur le même actif (min).

    # --- Digest Telegram v2 quotidien (émis par le runner lui-même : pas de cron externe requis) ---
    strategy_digest_hour_utc: int = -1         # heure UTC d'émission du digest quotidien (-1 = off).
    strategy_digest_days: int = 1              # fenêtre (jours) du digest.

    # --- JUGE DE MESURE (boucle mesure→verdict→armement) : sa PROPRE heure, plus celle du digest ---
    # POURQUOI : le juge, l'audit des stops et le bilan des régimes étaient conditionnés à
    # strategy_digest_hour_utc, qui vaut -1 et n'a jamais été défini sur le VPS → ils n'ont JAMAIS
    # tourné. La mesure ne pouvait donc rien gouverner. Le juge a désormais son heure à lui, active
    # par défaut : la charte demande que la mesure gouverne, pas qu'elle attende un réglage oublié.
    strategy_gate_hour_utc: int = 6            # heure UTC du jugement quotidien (-1 = off ; borne bot 0-23)
    strategy_gate_min_n: int = 30              # trades résolus requis AVANT tout verdict (borne bot 10-200)
    strategy_gate_days: int = 90               # profondeur de la fenêtre de mesure (jours)
    # Sans preuve suffisante, une famille reste mesurée en Shadow mais ne peut pas engager le compte.
    strategy_gate_require_proof_for_live: bool = True

    # --- Futures crypto : OBSERVATION shadow (OI / funding / liquidations). Requiert crypto_market=futures_usdt ---
    crypto_futures_observe: bool = False       # True = souscrit @forceOrder + @markPrice et poll openInterest (shadow).
    crypto_oi_poll_seconds: int = 60           # cadence de sondage REST de l'open interest.

    # --- Moteur RANGE en SHADOW silencieux (mesure trend vs range) : jamais exécuté, jamais notifié ---
    strategy_regime_shadow: bool = True        # collecte les contrefactuels range, sans exécution
    # FENÊTRE (heures) du bilan trend/range. Ce n'était PAS un interrupteur utile : à -1 le bilan
    # ne partait jamais, et il était de toute façon coincé dans le bloc mort du digest. Il repart
    # désormais AVEC le juge, une fois par jour, et ne parle que s'il a des setups résolus à montrer.
    strategy_regime_report_hours: int = 48
    # ARMEMENT du MOTEUR RANGE fidèle aux cours — décision utilisateur 22/07, sur DÉMO (Zone 1).
    # Débloque les actifs muets dont le Jour ET le 4h sont en range (US500/AUS200) : ni le moteur normal
    # ni le suivi-4h (h4_only_arm) ne peuvent les trader. La méthode des cours pour un range : borner,
    # RENONCER au biais, attendre le prix À UNE BORNE, DESCENDRE d'UT, constater le sweep PUIS la cassure,
    # viser l'equilibrium. On n'arme QUE le bras A_bornes (séquence COMPLÈTE : sweep+cassure confirmés) ;
    # le bras C_obstacle (« sans biais », doctrine contradictoire SMC:331 vs DTP:513) reste en shadow.
    # La direction vient de l'ÉVÉNEMENT (borne atteinte), JAMAIS d'une prédiction (SMC:186). Journalisé.
    strategy_range_cours_arm: bool = False
    strategy_range_cours_risk_mult: float = 0.5   # « risque très faible » en range (DTP:492-501) : moitié
    strategy_d1_shadow: bool = True            # zones D1 en MESURE SHADOW pure (tag D1_ZONE_SHADOW, jamais armé/notifié)
    strategy_v1_shadow: bool = True            # ancien edge v1 (CHoCH H4 + filtre sweep) remesuré en SHADOW pure
                                               # (tag V1_CHOCH_SHADOW, jamais armé/notifié/exécuté)
    # MESURE « 4h SEUL » (tag H4_ONLY_SHADOW). POURQUOI : « jamais contre le 4h » est la règle des
    # cours et elle reste intacte ; mais ÉCARTER un actif parce que le JOUR est en range n'est
    # enseigné nulle part — c'est un choix de mise en œuvre de compute_bias, qui rendait muets
    # 5 symboles sur 16 le jour de la mesure. On ne lève RIEN : on cartographie ces zones avec la
    # direction du 4h et on les persiste en shadow pour pouvoir juger sur chiffres (règle d'or).
    strategy_h4_only_shadow: bool = True       # zones « 4h seul » en MESURE SHADOW (jamais armé/notifié/exécuté)
    # ARMEMENT « suivre le 4h quand le Jour est en range » — décision utilisateur 22/07, sur DÉMO (Zone 1 :
    # « tout est testable/exécutable, but = mesurer où ça casse »). Quand compute_bias vétote un actif
    # UNIQUEMENT parce que le Jour est en range (PAS un cours — cf. bias.h4_only_shadow_bias) ET que le
    # 4h a une direction, on ARME les zones dans le sens du 4h au lieu de rester muet. Reste FIDÈLE aux
    # cours (« on suit le 4h ») et JOURNALISÉ (meta.engine=h4_only_armed). Le veto « 4h OPPOSÉ au Jour »
    # reste FERMÉ (règle des cours, edge mesuré CONTRA PF 0.705). Quand ON, le shadow « 4h seul » du même
    # actif ne double pas (le biais publié n'est plus veto → h4_only_shadow_bias renvoie None).
    strategy_h4_only_arm: bool = False

    binance_api_key: str = ""
    binance_api_secret: str = ""

    @property
    def symbol_list(self) -> list[str]:
        return [s.strip().upper() for s in self.crypto_symbols.replace(";", ",").split(",") if s.strip()]

    @property
    def horizon_list(self) -> list[str]:
        """Horizons exécutés, en MAJUSCULES et dédoublonnés (ordre conservé = ordre de passe)."""
        out: list[str] = []
        for part in self.strategy_horizons.replace(";", ",").split(","):
            tf = part.strip().upper()
            if tf and tf not in out:
                out.append(tf)
        return out

    @property
    def horizon_risk_mult(self) -> dict[str, float]:
        """{TF: multiplicateur}. Une valeur illisible est IGNORÉE (l'appelant retombe sur 1.0) —
        jamais d'interprétation silencieuse d'un réglage cassé en « risque plein »."""
        return _parse_kv(self.strategy_horizon_risk_mult, float)

    @property
    def horizon_max_positions(self) -> dict[str, int]:
        """{TF: nb max de signaux suivis}. 0 ou absent = pas de plafond (observation seule)."""
        return _parse_kv(self.strategy_horizon_max_positions, int)

    @property
    def weights(self) -> dict[str, float]:
        out: dict[str, float] = {}
        for part in self.crypto_score_weights.split(","):
            if ":" in part:
                k, v = part.split(":", 1)
                try:
                    out[k.strip()] = float(v)
                except ValueError:
                    pass
        return out


settings = Settings()
