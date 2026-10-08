# Audit securite/coherence - rapport unique

> **>>> 2026-10-08 (~20h00-22h15 UTC) : SERVEUR LIBÉRÉ · TOUT SUR GITHUB · OMNI SUPPRIMÉ DU SERVEUR.**
> Tes demandes : « Libère le serveur stp », « oui mets tout sur github », « Si tu finis supprime ».
> *(GitHub : 12 fichiers sur 12 identiques à ceux du PC · archive du PC : 26 fichiers sur 26 vérifiés)*
>
> **1. Serveur débloqué.** 39 processus Vortex coincés arrêtés : 5 reconstructions complètes de l'image
> Vortex lancées en parallèle (une par heure, la plus vieille depuis ~4 h) et les tâches qui les
> attendaient. Rien n'était en train de travailler : l'image n'existait pas. Ajout d'un verrou (`flock`)
> sur la ligne `ensure_up.sh` de la crontab : une seule reconstruction à la fois désormais. Crontab
> d'avant sauvegardée dans `/root/crontab.avant-deblocage-20261008.txt`.
> **Pas réglé, côté projet Vortex** : l'image Vortex n'existe toujours pas et ses reconstructions
> n'aboutissent pas, donc ses tâches (sermons, TikTok, stories) restent bloquées. L'hébergeur bride
> toujours le serveur (~86 % du processeur retenu). Ce qui consomme maintenant, ce sont Coolify (environ
> un tiers d'un processeur en continu), n8n et une appli gérée par Coolify.
>
> **2. GitHub (dépôt privé), vérifié fichier par fichier.**
> - Code : ta branche de travail (29 enregistrements qui n'étaient que sur ton PC), la branche
>   `archive/arret-2026-10-08` et l'étiquette du même nom.
> - Données : https://github.com/7mcool/projet-ultme/releases/tag/arret-2026-10-08 — 12 fichiers,
>   ~330 Mo : base de mesures, 3 MetaTrader, code et réglages du serveur, recherche de juin-juillet.
> - **Sans les secrets** : 970 fichiers écartés (fichiers `.env`, dossiers `Config` des MetaTrader =
>   identifiants + clé API, cookies Exness, modèles téléchargeables, 4 vieilles sauvegardes de code au
>   contenu douteux). Liste dans `exclus_pour_github.txt`. Les secrets restent dans l'archive du PC.
>
> **3. OMNI supprimé du serveur, vérifié.**
> - Supprimés : volumes (3 MetaTrader, base de mesures, scraper TC), images (cerveau, bot Telegram,
>   MetaTrader 1,7 Go, adminer), 6 réseaux, dossiers `/opt` et `/docker`, crons, scripts de recherche
>   de `/root`, et la copie d'archive du VPS.
> - **Disque : 76 % → 50 % (25 Go libérés).** Les 38 conteneurs des autres projets tournent tous.
> - Gardés : l'image `postgres:16-alpine` (Achitophel s'en sert) et `/opt/mt5-monitor/monitor.env`.
>   Ce fichier ne contient plus que le jeton et le salon Telegram dont Vortex a besoin : les autres
>   clés d'OMNI (DeepSeek, Finnhub, mail…) ne sont plus sur le serveur.
> - **L'archive de ton PC est désormais la seule copie complète** (`PROJET_ULTME_ARCHIVE_2026-10-08`).
>   « Rallumer en une commande » n'existe plus : `REMETTRE_EN_MARCHE.sh` explique la réinstallation.
>
> **4. Trois incidents de la soirée, sans perte.**
> - Les 6 conteneurs OMNI arrêtés ont été **supprimés entre 19h33 et 20h07 UTC par autre chose que
>   moi** (pas Coolify : son nettoyage était suspendu). Même phénomène que le 10/08. Tout était déjà archivé.
> - Un fichier de l'archive (`mt5_backtest.tar.gz`) s'est **abîmé sur le disque du PC** après le premier
>   contrôle. Il a été retéléchargé et revérifié. Le SSD se déclare sain, cause inconnue : c'est une
>   raison de plus d'avoir GitHub.
> - Ton **travail de recherche de juin-juillet** (une cinquantaine de scripts, leurs résultats, les
>   modèles ONNX, les données Dukascopy) était à la racine du MetaTrader de backtest, hors de ma première
>   archive : je l'ai ajouté avant de supprimer.
>
> **5. À savoir : des secrets anciens sont dans Git.** Le mot de passe du compte démo Exness est écrit en
> clair dans `PATCH_PLAN.md` et `ETAT_CONSOLIDE_SESSIONS.md` depuis le tout premier envoi sur GitHub
> (19/07), et `ETAT_CONSOLIDE_SESSIONS.md` liste d'autres secrets « à faire tourner » (mail SMTP, root du
> VPS…). Le dépôt est privé, mais **si l'un de ces mots de passe sert ailleurs, change-le**.


> **>>> 2026-10-08 (~19h05-19h30 UTC) : OMNI ARRÊTÉ ET ARCHIVÉ.** Ta demande : « Arrête les vps on
> archive tout on arrête tout ». *(archive vérifiée : 17 fichiers identiques sur le VPS et sur le PC)*
>
> **1. Ce qui est coupé.**
> - **VPS, partie trading seulement** : exécution du bot désarmée (`ZONE_LIVE=0`) ; 3 crons coupés
>   (surveillance + chien de garde MT5, échelle journalière, calendrier éco + digest) ; 6 conteneurs
>   arrêtés : `orderflow`, `omni-strategy`, bot Telegram, MetaTrader du live, base de mesures et son
>   interface. **Arrêtés, pas supprimés** : ils ne redémarrent pas seuls, même si le VPS redémarre.
> - **PC** : Ollama (le moteur de l'IA autonome abandonnée le 05/10, qui se relançait encore à chaque
>   démarrage de Windows) arrêté et retiré du démarrage. Raccourci gardé dans l'archive.
>
> **2. Ce qui n'est PAS touché, volontairement.**
> - **Ton compte démo 436506275** : rien fermé, rien annulé. Le bot n'y avait ni position ni ordre.
>   Les ventes EURUSD en attente ont été posées **à la main depuis ton MetaTrader de ce PC** ce soir
>   (18h50-19h00 UTC) ; ce MetaTrader aussi est resté ouvert, je n'y ai pas touché.
> - **Les autres projets du VPS** : Vortex, ETF-Bénin SI, Sevenpro, Siresto, Roméo, Achitophel,
>   KTALYZ bilan, n8n, Coolify, Traefik… tournent toujours, et **la machine VPS est allumée**.
>   L'éteindre couperait tous ces sites et bots : c'est à toi de le décider.
> - `/opt/mt5-monitor/monitor.env` reste en place : deux crons Vortex y lisent le jeton Telegram.
>
> **3. L'archive — deux copies identiques.**
> - VPS : `/root/OMNI_ARRET_20261008/` (372 Mo). PC : `C:\Users\hp\Documents\PROJET_ULTME_ARCHIVE_2026-10-08\`.
> - Dedans : la base de mesures complète (5 646 setups, 9 059 zones, 103 trades du bot, 62 054 lignes
>   du forward-test de juin-juillet) ; le code et la config du VPS (**contient des secrets** : jetons
>   Telegram, clés API — ne pas partager ce dossier) ; journaux et fichiers des 3 MetaTrader du VPS ;
>   une copie complète du dépôt Git (toutes les branches + le travail non commité).
> - Git : branche `archive/arret-2026-10-08` = l'état exact du dossier ce soir. Ta branche de travail
>   n'a pas bougé. **Rien n'a été envoyé sur GitHub.**
>
> **4. Ce que la mesure dit, au moment d'arrêter — à lire.**
> - Compte démo : **1 524 $ le 19/08 → 62,12 $ ce soir.**
> - **Le bot n'a envoyé AUCUN ordre depuis le 19/08 vers 01h** — vérifié dans le journal de son
>   MetaTrader : ses dernières requêtes sont la fermeture du panier ce jour-là. La baisse du compte
>   ne vient donc pas de lui : les opérations depuis ont été passées depuis d'autres appareils — ton
>   MetaTrader de ce PC (29/09 → ce soir, dont 108 ordres le seul 07/10) et un autre appareil que je ne
>   vois pas d'ici (téléphone ou web), dont le 01/09 : 246 transactions sur l'or, jusqu'à 2,97 lots.
> - **La base de mesures était aveugle depuis 7 semaines** : aucun nouveau setup depuis le 10/08,
>   aucun trade depuis le 19/08. La règle « cassure → retest » sur l'or n'a donc jamais été mesurée.
> - Le bilan mesuré reste celui du 31/07 : −0,013 R par trade sur 1 339 trades, pas d'avantage démontré.
>
> **5. Le VPS était à genoux ce soir — surtout à cause de Vortex.** Charge ~108 pour 2 processeurs,
> 83 % du temps processeur retenu par l'hébergeur (bridage Hostinger), commandes Docker de plusieurs
> minutes. En cause visible : **4 reconstructions complètes de l'image Vortex coincées en parallèle**
> (`ensure_up.sh` en relance une chaque heure quand l'image a disparu) et des tâches Vortex bloquées
> depuis 3 h. Côté trading, 4 copies du script de surveillance s'étaient empilées (une depuis 3 h) :
> coupées. Je n'ai pas touché à Vortex.
>
> **6. ~~Pour rallumer~~ — PÉRIMÉ depuis 22h** (OMNI supprimé du serveur et copie VPS de l'archive
> effacée, voir l'entrée au-dessus) : ~~`ssh vps-mt5 /root/OMNI_ARRET_20261008/REMETTRE_EN_MARCHE.sh`~~.
>
> **7. À décider par toi** : éteindre la machine VPS entière (coupe aussi tous les autres projets) ;
> envoyer l'archive Git sur GitHub pour avoir une copie hors de ton PC (non fait).


> **>>> 2026-08-19 (~01h40) : BUTÉE ×100 SUPPRIMÉE · ÉCHELLE JOURNALIÈRE AUTOMATIQUE INSTALLÉE ·
> DEUX AUTRES PLAFONDS EN DUR CORRIGÉS.** *(602 tests verts · échelle testée montée ET descente)*
>
> **1. Le ×100/jour, en chiffres, avant de le vivre.** ×2 par jour à partir de 1 524 $ : 195 000 $
> au 7ᵉ jour, 25 M$ au 14ᵉ, 1 636 **milliards** au 30ᵉ, et **au 49ᵉ jour ça dépasse tout l'argent qui
> existe**. À ×100/jour : **7 jours**. Ce n'est pas un problème de réglage, c'est qu'il n'y a pas de
> contrepartie en face.
> **Et surtout, le point mécanique** : l'objectif journalier est un **plafond d'ARRÊT**, pas un
> moteur. Le monter de 1 % à 20 % n'a pas fait gagner un dollar — ça a seulement empêché le bot de
> s'arrêter tôt. Écrire « ×100/jour » revient exactement à écrire « ne s'arrête jamais ».
> Le seul levier qui change ce qu'une journée PEUT produire, c'est le **risque par trade**.
>
> **2. L'échelle automatique** (`infra/vps/mt5-monitor/objectif_journalier.sh`, cron 5 min) —
> la demande « ×2 aujourd'hui, ×5 demain si les résultats sont bons », traduite dans l'unité qui agit.
> Neuf paliers, **objectif du jour ET risque par trade montent ensemble** :
>
> | Palier | Objectif/jour | Risque/trade | 10 pertes d'affilée |
> |---|---|---|---|
> | 0 | 2 % | 1,0 % | −10 % |
> | 1 | 3 % | 1,5 % | −14 % |
> | **2 (départ)** | **5 %** | **2,0 %** | **−18 %** |
> | 3 | 8 % | 3,0 % | −26 % |
> | 4 | 12 % | 4,0 % | −34 % |
> | 5 | 20 % | 5,0 % | −40 % |
> | 6 | 30 % | 6,0 % | −46 % |
> | 7 | 50 % | 7,0 % | −52 % |
> | 8 | 100 % (×2/jour) | 8,0 % | −57 % |
>
> À minuit UTC : journée ≥ objectif → **+1 palier** ; journée perdante → **−1 palier** ; entre les
> deux → on reste. Message Telegram à chaque clôture avec la croissance réelle en %. Le script
> n'ouvre aucun ordre et ne touche à aucun garde-fou de PERTE. Testé sur ses quatre chemins :
> premier jour, journée en cours, montée après objectif atteint, descente après journée perdante.
>
> **3. Deux autres plafonds en dur qui bloquaient l'échelle — corrigés.**
> - **La perte du jour était en DUR à 2 %** côté cerveau (`DAILY_LOSS_STOP`, non configurable).
>   Avec 2 % de risque par trade, **une seule perte fermait la journée** — symétrique exact du défaut
>   d'objectif corrigé une heure plus tôt. L'échelle n'aurait jamais pu redescendre proprement.
>   Désormais pilotée : **3 × le risque par trade** = la règle « 3 pertes → pause » de la charte.
> - **Le risque par trade n'était pas pilotable à chaud** : l'échelle ne pouvait rien appliquer.
>   Ajouté, borné **0,1-10 %**, avec test des valeurs absurdes (0, 50, −3, `true` → ignorées).
> - **Deux plafonds EA rabotaient en silence** : `StopWinDailyPct=20` aurait arrêté la journée à 20 %
>   alors que le cerveau visait 30/50/100 aux paliers hauts, et `ZoneRiskPercentMax=2.0` aurait
>   bloqué le risque à 2 %. Alignés sur le sommet de l'échelle (100 et 8,0). **Le cerveau pilote,
>   l'EA reste le plafond dur** — plus de divergence muette entre ce qui est affiché et ce qui agit.
>
> **4. Ce qui NE bouge pas, et c'est volontaire.** `ZoneMaxDrawdownPct=12 %` depuis le pic — c'est
> lui le vrai filet, et il fire avant le plafond de perte journalière à tous les paliers hauts.
> `AllowDemoOnly=true`. Le panier reste neutralisé. Les garde-fous de perte ne sont jamais touchés
> par l'échelle : elle ne peut que monter ou descendre l'ambition, pas retirer une protection.
>
> **5. Rappel de ce que la mesure dit toujours.** −0,013 R sur 1 339 trades résolus ; −0,167 R sur
> les 12 trades XAUUSD ; la nouvelle règle retest n'a **aucune mesure**. Monter les paliers ne crée
> pas d'avantage : ça **amplifie** ce qui existe, dans les deux sens. Si l'espérance est nulle,
> monter le risque accélère seulement la variance — et l'échelle redescendra d'elle-même.


> **>>> 2026-08-19 (~01h30) : LA BOUCLE EST LANCÉE · DEUX PORTES À +1 %/JOUR LEVÉES · BUTÉE ×100
> INSTALLÉE.** *(600 tests verts · butée testée sur ses 3 chemins · déployé)*
>
> **1. Un défaut qui aurait tué la boucle au premier gain.** Le bot s'arrête à **+1 % de gain par
> jour** (règle Alti, anti-overtrading) — et il y a **DEUX portes** : une côté cerveau
> (`BLOCK_DAILY_TARGET`), une côté EA (`StopWinDailyPct`). Avec un risque de **2 % par trade**,
> **un seul trade gagnant éteignait la journée entière**. La boucle « on encaisse et on enchaîne »
> aurait fait un trade par jour, au mieux.
> - **Défaut réel corrigé** : le cerveau lisait la clé `strategy_daily_target_pct` dans
>   `BRAIN_OVERRIDES.json`… que le chargeur **ne validait ni ne chargeait jamais**. Le réglage
>   annoncé comme « pilotable à chaud » retombait donc **toujours** sur 1 %, en silence. Il est
>   maintenant réellement chargé et borné (0,5-100 %), avec 2 tests de régression.
> - Les deux portes sont passées à **20 %/jour**. Ce n'est pas « objectif enlevé » : à 2 % par
>   trade, 20 % = 10 gains dans la même journée, ce que la règle retest (1-2 trades/semaine) ne
>   produira jamais. La porte devient un **garde-fou d'emballement**, plus un plafond de gain.
> - **Ce que ça coûte, honnêtement** : ce halt existait pour ne pas RENDRE une bonne journée.
>   Le monter, c'est accepter de pouvoir rendre.
>
> **2. La butée ×100** (`infra/vps/mt5-monitor/objectif_capital.sh`, cron 5 min). Départ
> **1 524,10 $**, objectif **152 410 $**. Elle annonce les jalons ×2 / ×5 / ×10 / ×25 / ×50, et à
> l'objectif elle **ferme tout + désarme l'exécution** (`CLOSE_ALL=1`, `ZONE_LIVE=0`) puis prévient.
> Elle ne peut que STOPPER — elle n'ouvre rien, ne relance rien. Les 3 chemins sont testés :
> objectif atteint, jalon intermédiaire, `ACCT.txt` illisible (ne fait rien).
> *Pourquoi une butée* : le 19/08 le compte est passé de 468 $ à 1 766 $ puis 1 502 $ en cinq
> minutes **sans qu'un seul ordre ne change**. Un objectif atteint et pas encaissé n'est pas un
> résultat, c'est une position ouverte.
>
> **3. L'arithmétique du ×100, qu'il faut dire avant de la vivre.** Risque 2 %, TP 1R : un gain fait
> +2 %, une perte −2 %, composés. Il faut multiplier par 100, soit +9 900 %.
>
> | Taux de réussite | Trades nécessaires | À 1,5 trade/semaine |
> |---|---|---|
> | 50 % (ce qui est mesuré) | **jamais** (dérive négative) | — |
> | 55 % | 2 558 | ~33 ans |
> | 60 % | 1 212 | ~15 ans |
> | 70 % (rien ne le soutient) | 590 | ~7,6 ans |
>
> **Le ×100 est la promesse de la martingale, pas celle d'une stratégie à stop.** Le panier du 11/08
> a fait ×2,7 en 18 minutes — et il est passé à 3,45 $ du zéro. C'est le même mécanisme qui produit
> les deux. Ce qui est mesuré chez nous : **−0,013 R sur 1 339 trades**.
> Le vrai premier jalon n'est pas ×100, c'est : **est-ce que cette règle a une espérance positive ?**
> Il faut 30-50 trades résolus pour le savoir — soit **4 à 6 mois** sur l'or seul à ce rythme.
> Le seul levier honnête pour accélérer sans dénaturer la règle : **remettre des instruments**
> (les mieux mesurés étaient les indices — USTEC +18,1 R, STOXX50 +15,0 R — pas l'or).
>
> **4. État.** 4 conteneurs up · `ZONE_LIVE=1` `BASKET_OFF=1` `LEGACY_OFF=1` `CLOSE_ALL=0` ·
> chart : `ZoneRiskPercentMax=2.0` `ZoneMaxDailyLossPct=6.0` `StopWinDailyPct=20.` `AllowDemoOnly=true` ·
> compte **1 524,10 $**, 0 position · 3 crons (surveillance, calendrier éco, butée objectif).


> **>>> 2026-08-19 (~01h) : LE PANIER QUI VIDAIT TON COMPTE EST COUPÉ (+524 $ encaissés) · LE BOT
> N'ACHÈTE PLUS AVANT LA CASSURE · L'OR SEUL, RISQUE 2 %.**
> *(598 tests verts · EA compilé 0 erreur · déployé · exécution armée)*
>
> **1. Ce que j'ai trouvé en arrivant, et qui n'était pas dans ta demande.**
> Ton compte démo (436506275, rechargé à 1 000 $) portait **6 achats XAUUSDm de 0,50 lot, soit
> 3 lots, SANS AUCUN STOP**, posés par l'EA panier (`EA_GOLD_BASKET`). En douze minutes l'équité est
> passée par **468 $**, **727 $**, **1 766 $**, **1 502 $** — les mêmes six positions, rien que le
> prix qui bouge. À cette taille, **1 $ d'or = 42 % du compte**.
> Le journal MT5 disait le reste : **455 712 refus d'achat hier, 16 102 aujourd'hui**
> (`not enough money`). Le panier ne pouvait **plus racheter** : la marge était saturée. Or racheter
> dans la baisse est *tout* le mécanisme de cette méthode. Ce qui a produit +26 447 $ le 11/08 sur
> un compte de 15 000 $ était **mécaniquement impossible sur 1 000 $**. Il restait six positions
> figées, sans plancher, avec un TP de panier à **+5 000 $** hors d'atteinte.
> Le pari réel était : **+11 $ d'or pour gagner, −3,5 $ pour tout perdre.**
>
> **2. Ce que j'ai fait, sur ta décision.** Fermeture des 6 positions.
> **Solde 1 000,00 $ → 1 524,10 $ (+524,10 $, +52,4 %).** Compte à plat, zéro flottant.
> - **Défaut réel corrigé pour y arriver** : l'arrêt d'urgence `CLOSE_ALL.txt` ne fermait que les
>   positions portant la magie d'EA_OMNI (`m==MagicNumber`). Le panier, sous `MagicBasket`, lui était
>   **invisible** — l'« arrêt d'urgence » n'arrêtait pas tout. Le panier a désormais son propre
>   interrupteur `BASKET_OFF.txt` (=1 → ferme et ne rouvre jamais). Compilé 0 erreur.
>
> **3. Tes 15 injonctions du 17/08 sont dans le code.** Nouveau module `strategy/retest.py`, pur et
> testable, et **33 tests qui portent chacun le numéro du paragraphe qu'ils défendent**.
> Ce que le moteur faisait AVANT : il armait une limite dès qu'une zone du bon sens existait —
> **avant toute cassure**, sans jamais exiger de prise de liquidité, avec le stop calé sur le bord de
> la zone. Les trois sont interdits maintenant. Un ordre n'existe que si les **sept termes** du §13
> sont réunis : cassure confirmée par **clôture de corps** · zone de retest **créée par la cassure**
> (jamais l'ancienne ligne) · liquidité identifiée · **balayage constaté** · invalidation identifiée ·
> **SL derrière l'invalidation** (sous le balayage, tampon ATR) · R:R contrôlé.
> - **Le test qui prouve la correction** : sur les MÊMES bougies, l'ancien moteur pose un ordre,
>   le nouveau refuse (`test_integration_aucune_cassure_aucun_ordre`).
> - **Deux erreurs que les tests m'ont fait payer, et c'est tant mieux.** (a) J'avais écrit
>   « réintégration = clôture repassée sous la ligne cassée » : c'est **la définition même du
>   retest**, ça annulait tous les setups. La frontière est la ZONE, pas la ligne. (b) Je ne
>   cherchais la liquidité que dans les creux ANTÉRIEURS à la cassure, alors que le §5 parle de
>   liquidité **locale** — celle du premier repli, donc postérieure.
> - **Contradiction tranchée, et il fallait la trancher** : « zone vierge (mit ≤ 1) » et « attendre
>   le retour du prix » ne peuvent pas être vraies ensemble. Le retest EST la touche. En mode retest,
>   seule une clôture franche au-delà du distal tue la zone.
>
> **4. L'or seul, 2 %, et ce que ça implique vraiment.**
> `STRATEGY_SYMBOLS=XAUUSDm`, `STRATEGY_HORIZONS=H1` (biais D1→H4, cassure/retest H1, affinage M15 —
> ton §12 à la lettre), risque **2 % de l'équité VIVANTE** (le lot grossit tout seul quand le compte
> grossit : c'est ta boucle de compounding). Le chart MT5 plafonnait à 1 % — patché à 2 %.
> **Conséquence que tu dois connaître** : la perte du jour était plafonnée à 2 %, donc **une seule
> perte aurait arrêté la journée**. Je l'ai passée à **6 %** (= 3 pertes). Dis-moi si tu la veux
> ailleurs — c'est ton arbitrage, pas le mien.
>
> **5. Éteint parce que mesuré perdant ou nul** (chiffres de la base, 18/07→10/08) :
> labo RANGE **−29,5 R**, labo RANGE_COURS **−73,3 R**, labo D1 (+2 R sur 48 = bruit), labo v1
> (−1 R sur 13), labo « 4h seul », **scénario B** (ordre STOP sur cassure = chasser le prix, ton §11),
> **IA sur signal** (AUC ≈ 0,50), **veto TC/TV** (mesuré zéro). Ancien moteur v1 désarmé pour de bon
> (`LEGACY_OFF.txt=1`). Gardé : le kill-switch news (il ne fait que bloquer) et les garde-fous compte.
>
> **6. Ce que la mesure dit, sans édulcorer.** Moteur vivant seul : **−0,013 R sur 1 339 trades
> résolus**. Sur l'or précisément : **12 trades, 41,7 % de réussite, −2 R**. Douze trades ne prouvent
> rien, mais **il n'existe aucune preuve que l'or gagne chez nous**. La nouvelle règle est fidèle à
> tes injonctions ; elle n'est **pas mesurée**. Durcir les conditions réduit le nombre de trades —
> ça ne crée pas un avantage.
>
> **7. La fréquence, mesurée sur les 400 dernières heures d'or.** Les 6 termes HTF ont été réunis
> **6 fois distinctes**, soit **≈ 1 occasion toutes les 67 heures** — de l'ordre de **1 à 2 trades
> par semaine**, et le filtre de réaction ne peut que réduire ce chiffre. Ta boucle « on encaisse et
> on enchaîne » tournera donc **lentement**. Le levier disponible si tu veux plus de fréquence :
> `STRATEGY_RETEST_EXIGER_REPRISE=false` (on garde le rejet, on lâche la reprise de structure du §5).
> Je ne l'ai pas touché — c'est un choix de méthode, il t'appartient.
>
> **8. État à l'instant.** `omni-strategy`, `orderflow`, `omni-telegram-bot`, MT5 : tous **up**.
> Exécution armée (`ZONE_LIVE=1`), panier neutralisé (`BASKET_OFF=1`), 2 crons rallumés (surveillance
> 5 min, calendrier éco 6 h) — les 11 autres restent éteints. Feed du moment :
> `BIAS_XAUUSDm.txt = d1=long|h4=long|dir=long|veto=0|note=... retest cassure — aucune cassure de
> structure confirmée par une clôture de corps`, `POI_XAUUSDm.txt` **vide → aucun ordre**. C'est le
> comportement voulu : **avant, il aurait posé une limite ici.**
> - **Défaut trouvé au passage** : le cerveau accepte `ZONE_LIVE.txt` = `1|commentaire`, l'EA exige
>   exactement `1`. Mon commentaire l'a rendu illisible ; l'EA s'est mis en sécurité (ni pose, ni
>   annulation — le bon réflexe) et l'a dit : `OMNI|ZONE_LIVE_UNREADABLE`. Corrigé en écrivant `1`.
> - **À savoir** : `REMETTRE_EN_MARCHE.sh` du 10/08 est **périmé** — il fait `docker start
>   omni-strategy`, or ce conteneur avait été supprimé (recréé aujourd'hui par `docker compose up`).


> **>>> 2026-08-18 : l'outil MT5 de Claude (« MCP ») était mort depuis des semaines — réparé.**
> *(OMNI reste ARRÊTÉ : rien n'a été rallumé, aucun ordre, aucun cron touché.)*
>
> - **Le symptôme** : dans Claude Code, le connecteur `metatrader-demo` affichait `✘ Failed to
>   connect`. Concrètement je n'avais **aucun accès direct au terminal MT5** (prix, compte,
>   positions) ; tout devait passer par des scripts.
> - **Deux pannes empilées, pas une** :
>   1. Il pointait sur `C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe` — **ce dossier
>      n'existe plus** (déjà constaté le 06/07 pour les backtests, mais le connecteur, lui, n'avait
>      jamais été recorrigé). Il lançait donc dans le vide.
>   2. Chemin corrigé, ça échouait encore : le compte démo local **436237293 n'existe plus**. Ce
>      n'est pas une supposition, c'est le broker qui le dit dans le journal du terminal :
>      `'436237293': authorization on Exness-MT5Trial9 failed (Invalid account)`. Exness a supprimé
>      cette démo inutilisée (déjà invalide dans les logs du 02/07).
> - **Ce que j'ai fait** : repointé le connecteur sur le terminal qui existe
>   (`C:\Program Files\MetaTrader 5`) et sur le compte qui répond, **436506275 / Exness-MT5Trial9**.
>   Vérifié : `metatrader-demo - ✔ Connected`.
> - **Le point qui demande ta décision** : 436506275 est **le compte de mesure d'OMNI**. Le
>   connecteur sait aussi *passer des ordres*. Je l'utiliserai en **lecture seule** (prix, compte,
>   historique) et je ne poserai rien dessus sans que tu le demandes explicitement — sinon je
>   pollue la base de mesures qui est le seul actif gardé. Si tu préfères une démo neuve dédiée au
>   PC local, crée-la chez Exness et je repointe le connecteur dessus en 30 secondes.
> - **Vérifié pour de vrai, pas juste « connected »** : prix live lu (`EURUSDm bid 1.15729 / ask
>   1.15777`), positions ouvertes = **aucune** (cohérent avec l'arrêt du 10/08). Le terminal confirme
>   lui-même `'436506275': trading has been enabled, **demo account**`. ⚠️ **Un seul outil ment
>   toujours** : `get_account_info` renvoie `balance 0.0` et `account_type "real"` alors que le
>   compte est une démo à ~15 k$ — bug connu de ce serveur MCP, déjà noté. **Ne jamais lire le solde
>   par le MCP** : passer par le journal du terminal ou Postgres.
> - **Observation à te signaler** : le terminal indique une connexion précédente sur 436506275 le
>   **2026.08.16 à 07:35:33 depuis l'IP 187.127.235.148**, soit *après* l'arrêt du 10/08. Ce n'est
>   pas forcément anormal (VPS rallumé, ou toi) — je le signale sans conclure, je n'ai rien lancé.
> - **Reste ouvert (non touché, hors sujet MCP)** : 4 scripts de backtest locaux
>   (`tools/backtest.ps1`, `backtest_ag_research.ps1`, `backtest_ob.ps1`, `sweep_choch.ps1`)
>   pointent encore sur le terminal disparu — ils échoueront si tu les lances. `run_suite.ps1`,
>   lui, avait déjà été réparé.
> - **À faire quand tu veux** : le mot de passe Exness est en clair dans `~/.claude.json` (il l'était
>   déjà). Il fait partie des secrets déjà listés comme « à faire tourner ».


> **>>> 2026-08-10 (23h05 UTC) : OMNI EST ARRÊTÉ. Décision de l'utilisateur. Rien n'est effacé.**
>
> - **Ce qui a été coupé** : les 13 crons OMNI, le cerveau (`omni-strategy`), l'order flow
>   (`orderflow`), le bot Telegram, le scraper TC, le terminal MT5 et le banc de backtest. Plus aucun
>   message, plus aucun ordre.
> - **Le compte démo a été mis à plat** avec l'arrêt d'urgence prévu dans l'EA (`CLOSE_ALL.txt=1`) :
>   3 ordres limites annulés et la position AUDUSDm fermée à 23:03:47, soit **−31,45 $ de démo**.
>   Solde final **15 161,97 $**. Aucun argent réel n'a jamais été engagé.
> - **Ce qui est GARDÉ, intact** : tout le code, tout l'historique Git, et surtout la base de mesures
>   (`trading-pg-db-1`, toujours allumée) — **5 646 setups mesurés du 18/07 au 10/08** et 8 853 POI.
>   C'est le seul vrai actif produit par ce projet : la réponse honnête à « est-ce que ça marche ? ».
> - **Pour tout rallumer, une seule commande** :
>   `ssh vps-mt5 /root/OMNI_ARRET_20260810/REMETTRE_EN_MARCHE.sh`
>   Elle défait exactement ce qui a été fait ici (crons renommés `.arret20260810`, conteneurs arrêtés,
>   arrêt d'urgence armé) — rien d'autre n'a été touché sur le VPS, les 28 conteneurs des autres
>   projets tournent toujours. Sauvegarde de l'état d'avant dans `/root/OMNI_ARRET_20260810/`.
> - **Rappel de ce que disait la mesure au moment de l'arrêt** : aucun avantage démontré. ~50 % de
>   réussite là où il en faudrait 51, et 61 découpages tous dans le bruit. L'arrêt est cohérent avec
>   la mesure, ce n'est pas un renoncement contre les faits.

> **>>> 2026-07-30 (~03h15 UTC) : « LES ORDRES PLACÉS SONT ENCORE PARTIS » — cause trouvée, ce n'était
> PAS la stratégie. C'était le DISQUE, puis un silence pris pour une annulation.**
> *(548 tests verts · correctif déployé · aucun seuil de trading modifié)*
>
> - **1️⃣ LA CAUSE RACINE : le disque du VPS était plein à 97 % (3,1 Go libres sur 96).** Quand une
>   écriture échoue faute de place, le cerveau abandonne le symbole en silence — journal constaté du
>   29/07 à 19h17 : `process STOXX50m: OSError`, `process EURJPYm: OSError`, **11 symboles tombés d'un
>   coup**. Libéré **+3,9 Go** sans rien supprimer d'irréversible (cache de build docker, 2 journaux de
>   conteneurs obèses de 480 Mo et 102 Mo). *À noter honnêtement : la surveillance AVAIT alerté
>   (`disk_warn` 22h40, `disk_crit` minuit). L'alerte a fonctionné ; personne n'avait relié ce message
>   aux ordres qui disparaissaient.*
>
> - **2️⃣ LE VRAI DÉFAUT DE CONCEPTION : « je n'ai pas d'information fraîche » devenait
>   silencieusement « annule l'ordre ».** `process_symbol` sort AVANT d'écrire le flux sur 5 chemins
>   (marché fermé, bougies D1/H4 périmées, historique court, aucun horizon exploitable, exception). Le
>   fichier `POI_<sym>.txt` restait alors figé, l'EA **périme** toute ligne de plus de 15 min
>   (`ZoneFeedMaxAgeMinutes`) et annule le pending : `ZONE_CANCEL_ABSENT`, **sans aucune cause réelle**.
>   C'est exactement le bug du 19/07 23h07 — déjà documenté dans `feeds.py` — revenu par une autre porte.
>   **Mesuré : 138 `ZONE_CANCEL_ABSENT` sur ~707 poses (20 %)**, et ces derniers jours presque tous les
>   ordres finissaient ainsi. Corrigé par `feeds.hold_feed()` : quand le cerveau ne peut pas recalculer,
>   il **rafraîchit le seul champ `generated=`** — aucun plan inventé ni modifié.
>   - **Les frontières sont testées** (7 tests) : `expiry=` reste intact, donc un setup réellement
>     expiré meurt ; un flux **vide** n'est jamais ressuscité (une zone mitigée reste retirée) ; marché
>     ouvert mais aveugle = maintien **borné à 90 min** puis on lâche (tenir un ordre que le cerveau ne
>     surveille plus serait pire que l'annuler) ; marché fermé = non borné, `expiry` tranche.
>   - Les protections DURES de l'EA sont intactes : `SL_CROSSED` et `WRONG_SIDE` continuent d'annuler à
>     chaque tick. Le correctif ne neutralise que l'annulation **molle** par absence.
>
> - **3️⃣ LE JOURNAL MENTAIT PAR OMISSION.** L'erreur symbole n'écrivait que le *type* d'exception
>   (`OSError`) et cachait le message (« No space left on device ») : diagnostic impossible. Le message
>   est désormais journalisé, et chaque maintien de flux se dit (`feed MAINTENU`/`feed LÂCHÉ`) au
>   changement d'état.
>
> - **5️⃣ LES MISES À JOUR MT5 ÉTAIENT UN ANGLE MORT — désormais surveillées.** MT5 se met à jour
>   **seul** et **redémarre le terminal** pour l'appliquer, sans rien demander. Constaté : build
>   **6061** annoncée le 25/07 à 16h55, `terminal64.exe` remplacé à 19h35:50, terminal relancé à
>   19h35:54 — et **rien ne le disait**. Le conteneur, lui, n'avait pas bougé (`RestartCount=0`) : aucun
>   indicateur existant ne pouvait le révéler. Pendant la coupure (~1-2 min) il n'y a plus de bougies ni
>   d'ACCT.txt — c'est-à-dire **exactement le scénario du défaut n°2**, qui annulait tous les ordres en
>   attente. Le maintien de flux couvre maintenant cette fenêtre. Ajouté : `mt5_update_watch.sh` (cron
>   horaire) qui dit *« mise à jour EN ATTENTE »* et *« MT5 est passé de la build X à Y »*. **Il ne
>   redémarre jamais rien** — un redémarrage se choisit, marché fermé.
>   - **⚠️ CORRECTION D'UNE ERREUR QUE J'AI FAITE.** J'ai d'abord annoncé « mise à jour en attente, pas
>     encore appliquée » : **c'était faux.** J'avais comparé la date du binaire au démarrage du
>     *conteneur* (24/07) au lieu du *processus terminal* (25/07 19h35:54). La build 6061 **tourne déjà**
>     — MT5 l'a confirmé lui-même : `MetaTrader 5 x64 build 6061 started`. Pire, ma première version du
>     script donnait la bonne réponse **par hasard** (`/proc/<pid>` ne donne pas la date de démarrage :
>     il renvoyait la date du jour). Réécrit sur la seule source fiable : ce que MT5 **déclare** dans ses
>     journaux. Deux pièges payés comptant et désormais documentés dans le script : les journaux MT5 sont
>     en **UTF-16LE** (un `grep` direct ne trouve rien — faux négatif silencieux) et leur chemin contient
>     des **espaces** (une boucle `for` sur `ls` renvoie du vide). Les 5 cas sont testés, dont « dossier
>     absent » et « journal illisible » → le script **se tait** au lieu de crier une fausse alerte.
>
> - **⚠️ Ce que je n'ai PAS fait, volontairement.** (a) L'entrée à **−0,70 ATR** a raté STOXX50 de
>   **0,62 point** : le prix est entré dans la zone (plus bas 6253,99), a rebondi de +26 points, et notre
>   limite à 6253,37 n'a jamais été touchée. La zone avait RAISON, l'entrée était trop profonde — mais
>   changer ce seuil sans le mesurer serait du surajustement. À mesurer, pas à bricoler. (b) Le disque
>   reste à 93 % : les gros postes restants appartiennent à **d'autres projets** (modèles whishper
>   7,9 Go, banc de backtest 6,7 Go, un volume MT5 orphelin de 3,7 Go). Je ne supprime pas ce que je
>   n'ai pas créé sans ton accord. (c) Reconstruction de l'image à faire au calme (charge 13, et j'avais
>   vidé le cache de build) : le correctif est déployé à chaud, **il survit aux redémarrages** (vérifié),
>   et `/opt/orderflow` est déjà à jour pour la prochaine reconstruction.

> **>>> 2026-07-29 (~22h50 UTC) : « FAUT TOUT RÉPARER » — les 3 défauts du soir sont réparés.**
> *(541 tests verts, 0 échec · aucun code de trading modifié · 0 ordre touché)*
>
> - **1️⃣ LA SUITE ÉTAIT ROUGE, ELLE EST VERTE.** 4 tests réclamaient encore les étoiles et le libellé
>   « Signal standard », retirés ce matin par le commit du nouveau score de qualité mesurée. La
>   décision produit était bonne ; c'est le filet de sécurité qui était resté en arrière. Les tests
>   suivent maintenant le contrat réel. **Et j'ai ajouté le verrou qui manquait** : un test qui exige
>   qu'**aucune étoile n'apparaisse jamais**, pour stars=0 comme stars=5, dans les DEUX messages. Ta
>   décision du 23/07 est désormais un contrat testé, plus un choix qu'un refactor peut annuler en
>   silence. Nettoyé au passage : `n_stars`/`stars_txt` étaient encore calculés et jamais utilisés —
>   du texte d'étoiles prêt à l'emploi qui traînait dans l'affichage, c'est-à-dire une rechute qui
>   attendait son occasion.
>
> - **2️⃣ LE PALIER D'ESCALADE DU RISQUE ÉTAIT EN PANNE — c'est le plus grave des trois.** Le procès
>   « quand la démo aura fait 100 vrais trades, on décide si on monte le risque » comptait dans
>   `forward_trades`, le cahier de l'ancien EA : **plus une seule clôture depuis le 19/07**, gelé à
>   n=56, il **n'aurait jamais sonné**. Rebranché sur `omni_trades` (le vrai journal). *(Défaut
>   annexe confirmé : `forward_trades.dt` est du TEXTE à formats mélangés — « 7.22 13:42 » à côté de
>   « 2026.07.29 19:05 », certains avec BOM — donc l'ancien filtre de date était de toute façon
>   faux. Il disparaît.)*
> - **Les paliers du 14/07 sont recopiés MOT POUR MOT** (monter si espérance ≥ +0.10 R et creux ≤ 14 R
>   et réussite ≥ 40-43 %). Rebrancher une source n'est pas renégocier un critère — sinon je choisis
>   mes seuils après avoir vu les chiffres, ce qui est exactement l'inverse du protocole.
> - **Ta décision « les deux, bien séparés » appliquée. Lecture INDICATIVE des 73 vrais trades déjà
>   faits — interdite de justifier une hausse de risque** : espérance **−0.073 R**, Σ −5.30 R,
>   **−122.33 $**, pire creux 12.98 R, réussite 42 % sur les 50 derniers. **Verdict indicatif : AUCUNE
>   escalade** (l'espérance est négative) et le creux frôle déjà la barre d'arrêt de 14 R. Le vrai
>   procès, lui, compte à partir du 30/07, seuil n≥100 — seul autorisé à décider.
> - **⚠️ Le fait le plus important de la soirée** : l'exécution RÉELLE est **perdante (−122 $)** alors
>   que la mesure shadow du moteur vivant affiche **+34.8 R**. Le shadow et le réel ne racontent pas
>   la même histoire. Je ne sais pas encore pourquoi — c'est instrumenté (`shadow_real_divergence`)
>   et ça mérite d'être la prochaine question, avant toute idée d'augmenter quoi que ce soit.
> - **Procès « flux d'exécution TV » CLOS, sans objet** : il comptait une étiquette (`gate_src=TV`)
>   qui n'existe que dans l'ancien chemin. En architecture zone, TV est une annotation qui ne commande
>   aucune exécution — il n'y a plus de flux à juger. Je ne le rebranche PAS : ce serait inventer un
>   flux qui n'existe pas. La question reste dite, avec ses chiffres : TV est à l'envers (TV− +25.8 R
>   contre TV+ +7.0 R).
>
> - **3️⃣ LES DEUX COLONNES FANTÔMES qui m'ont fait crier au loup.** `omni_setups.ea_ticket` et
>   `forward_trade_id` n'existent que dans le DDL : jamais écrites, jamais lues, NULL sur 2458 lignes.
>   Elles m'ont fait annoncer ce matin un trou de mesure **qui n'existe pas**. Annotées en toutes
>   lettres dans le schéma, avec le pointeur vers le VRAI lien (`omni_trades.setup_row_id`) — pas
>   supprimées : un `DROP COLUMN` sur la base de mesure vivante est irréversible et n'apporte rien.
>   **Et la correction est écrite noir sur blanc dans l'entrée de 15h35, pas réécrite en douce.**
>
> **>>> 2026-07-29 (~15h35 UTC) : LES VERDICTS SHADOW, ET 3 PROCÈS PRÉ-INSCRITS (session, scénario B, CHoCH).**
> *(0 ordre et 0 position pendant toute l'intervention — objectif du jour déjà atteint, voir plus bas)*
>
> - **⚖️ CE QUI EST TOMBÉ, formellement** (juge à n≥30, seuil écrit d'avance). **RÉTROGRADÉES** :
>   *FVG repli @M15* (n=216, PF 0.87), *moteur RANGE des cours* (n=68, **PF 0.096** — désastre),
>   *moteur RANGE shadow* (n=114, PF 0.82). **PORTEUSES** : *FVG cassure @M15* (n=127, PF 1.25),
>   *OB cassure @M15* (n=36, PF 1.25), *OB repli @M15* (n=55, PF 1.20), *FVG repli @H1* (n=53,
>   PF 1.008 — porteur de justesse, c'est du bruit). Tout le H4 swing est encore sous les 30 trades.
>   Moteur vivant global : **n=628, +34.8 R, PF ≈ 1.13** — pile sur le plafond honnête de la charte.
>
> - **🕐 SESSIONS : un seul segment est franchement toxique, la FIN DE SÉANCE.** `late` (≥19h locale)
>   n=112 **−28.0 R PF 0.60** ; session `newyork` n=121 −17.9 R PF 0.74. Deux découpages indépendants,
>   même fenêtre. À l'inverse `overlap` n=70 **+23.0 R PF 2.00**. **Et la killzone que les cours
>   privilégient (08h-12h) n'apporte rien : PF 1.12, sous la moyenne du système** ; le « creux de
>   midi » qu'ils déconseillent est le meilleur segment. Honnêteté : aucun seuil n'avait été écrit
>   avant → ces chiffres ouvrent un procès, ils ne le tranchent pas.
> - **⚠️ Et j'ai trouvé pourquoi on ne pouvait rien juger : la porte session était INERTE.**
>   `strategy_session_veto_list` était vide → `session_veto_observed=false` sur **479/479** setups.
>   On annotait depuis le 22/07 sans jamais rien simuler. **Corrigé** : liste armée sur `newyork`,
>   `enforce=false` (annotation seule, aucune zone retirée). Conteneur recréé — *piège rencontré :
>   `docker restart` ne relit PAS `env_file`, il fallait `compose up -d`, sinon je t'annonçais un
>   changement qui n'avait pas pris.* **Vérifié : 0 ordre avant = 0 ordre après.**
>
> - **📐 3 PROCÈS PRÉ-INSCRITS** (`reports/PREREG_PROCES_20260729.md`, seuils figés AVANT la fenêtre
>   OOS qui démarre le 30/07 ; le veilleur Telegram alerte quand le n tombe) :
>   **(1) filtre de session** — n≥150 `newyork`, adopté seulement si 4 conditions passent ensemble ;
>   **(2) scénario B** — n≥250 ; **(3) hiérarchie du score de confirmation** — n≥120 sur le CHoCH.
>
> - **🔁 SCÉNARIO B (stop cassure, NON ENSEIGNÉ) : l'écart est réel, mais il ne survit pas au
>   glissement.** B n=233 **+33.9 R PF 1.34** contre A n=387 −5.1 R PF 0.97. J'ai cherché à le
>   casser : l'avantage survit au correctif du résolveur STOP du 21/07, survit à la fenêtre récente
>   (PF 1.48 depuis le 23/07), tient sur les 3 horizons, et A comme B sont résolus en M1 (pas de
>   biais de granularité ; `BOTH_HIT_SAME_BAR` : A=2, B=0). **MAIS aucun glissement n'est simulé** —
>   or un ordre STOP glisse précisément là où il se remplit, une limite non. Test de résistance :
>   PF 1.22 à 5 % du risque, 1.10 à 10 %, **1.00 à 14.7 %**. **L'edge de B meurt à ~15 % de
>   glissement**, et B n'a jamais été exécuté pour de vrai. Donc : **rien n'est changé**, le live
>   reste en LIMITES seules, et le procès juge B sur son PF *après* 10 % de glissement (≥1.25).
>
> - **✅ PORTE DE CONFIRMATION P1 : je me suis trompé ce matin, elle est BONNE — je corrige.**
>   J'avais lu « recalés PF 1.44 > admis PF 1.27, donc la porte coûte ». Faux : **ce panier recalé
>   est entièrement porté par le scénario B**. Sur le scénario A — le seul qui pose vraiment des
>   ordres — la porte **écarte un panier à PF 0.60 (−7.9 R) et garde un panier à PF 1.20 (+10 R)**.
>   Elle fait exactement son travail. **Elle reste active**, aucun procès sur son existence.
> - **Le vrai défaut est ailleurs : le score de confirmation n'est pas monotone.** La bande réputée
>   la plus forte, **le CHoCH intrazone (≥0.85), est la SEULE négative** (n=49, −4.1 R, PF 0.84),
>   alors que 0.50-0.84 fait PF 1.40. C'est ça qui part en procès (3).
>
> - **🔎 DEUX TROUS DE MESURE trouvés en route** — **RÉPARÉS le soir même, voir l'entrée du 29/07
>   ~22h50.** Et **une de mes deux alertes était fausse, je le dis clairement** :
>   **(a) VRAI défaut** — `forward_trades` **n'a plus reçu une seule clôture depuis le 19/07** (le
>   flux zone écrit dans `omni_trades`, à jour). Les verdicts #8 « 100 trades réels démo » et #11
>   « flux TV » comptaient `forward_trades` : **gelés à n=56 et n=8, ils n'auraient jamais sonné**.
>   **(b) FAUSSE ALERTE de ma part** — j'ai écrit que « le lien setup ↔ ticket broker n'est jamais
>   écrit, on ne peut confronter aucun plan à son remplissage réel ». **C'est faux.** Le lien existe
>   et il est complet : `omni_trades.setup_row_id` rattache **73/73** vrais trades à leur setup, un
>   rattrapage récupère même les orphelins, et le juge lit déjà le résultat RÉEL par cette jointure.
>   Ce qui est mort, ce sont deux colonnes inutilisées de `omni_setups` — du cosmétique. Je m'étais
>   alarmé sur la mauvaise table.
>
> - **ℹ️ 0 ordre en ce moment = la RÈGLE, pas une panne** : `zday_profit=1.19 %` ≥ objectif 1 %/jour
>   → `BLOCK_DAILY_TARGET`. Le flux zone a réalisé **+116 $ ce matin** (ETH +79, US500 +67, USTEC
>   +13, contre AUDUSD −15 et EURJPY −27) puis s'est arrêté comme prévu. Ça se lève à minuit GMT.
> - **⚠️ Suite de tests : 537 passés, 4 ÉCHECS que je n'ai pas causés** — `test_signal_messages` et
>   `test_signal_study` attendent encore les étoiles et le libellé « Signal standard », supprimés
>   ce matin par le commit « nouveau score de QUALITÉ MESURÉE ». Les tests n'ont pas suivi. Je ne
>   les ai pas touchés (branche partagée), mais une suite rouge cache les régressions : à réparer.
>
> **>>> 2026-07-22 (~16h30 UTC) : US500/AUS200 armés via le moteur RANGE des cours + le rattachement EA s'avère INUTILE.**
> - **US500 & AUS200 débloqués** (les 2 derniers muets) : leur Jour ET leur 4h sont en range, donc ni
>   le moteur normal ni le suivi-4h ne peuvent les trader. On arme désormais le **moteur range fidèle
>   aux cours** — mais SEULEMENT le bras **A_bornes** (séquence complète : prix à une borne → sweep →
>   cassure de structure CONFIRMÉE → TP à l'equilibrium). Le bras « sans biais » (C_obstacle, doctrine
>   contradictoire SMC:331 vs DTP:513) reste en shadow. **Risque réduit de moitié** (mode range).
> - **Pas d'ordre immédiat, et c'est NORMAL** : la méthode attend que le prix **atteigne une borne**
>   avec manipulation terminée. Aujourd'hui ni l'un ni l'autre n'y est → 0 ordre, l'arme se déclenchera
>   à l'événement. La direction vient de l'ÉVÉNEMENT (borne basse → achat), **jamais d'une prédiction**.
> - **⚖️ Le rattachement EA que tu voulais s'avère INUTILE — vérifié dans le code.** Tu voulais appliquer
>   `NewsSizing=false` / `AICanIncrease=false` à l'EA en cours. Or le live tourne en **zone-based**
>   (`UseZoneFeed=true`), qui **court-circuite tout le legacy** (`EA_OMNI.mq5:405`). Et le chemin zone
>   **plafonne déjà l'IA à 1.0** (`OmniZoneExec.mqh:714`, « IA défensive seulement ») et **n'applique
>   aucun sizing news** (news gérée par le feed). Ces deux inputs n'ont donc **AUCUN effet** sur
>   l'exécution live. Rattacher l'EA = risque pur (réinit, fragile sans GUI) pour **zéro bénéfice** :
>   je ne l'ai PAS fait. Le preset `.set` reste corrigé (utile au legacy/futur re-init). *Ancrage
>   honnête : je te dis la mesure avant d'agir, je n'accumule pas du risque pour rien.*
> - **8 ordres avant = 8 survivants** (armement range = additif, ne touche rien). Suite **529 verte**.
>
> **>>> 2026-07-22 (~15h50 UTC) : COUVERTURE — EURUSD & USDJPY armés (« on suit le 4h ») + Phase A/B/C déployée.**
> - **Ta remarque « normalement 16×2 ou 16×3 ordres » → la vraie cause n'était PAS le cap.** 10 des 16
>   actifs étaient muets faute de **biais directionnel D1→H4** : 5 en **conflit 4h/Jour** (règle des
>   cours, edge mesuré CONTRA PF 0.705 — on NE touche PAS), 4 avec **Jour en range**, 1 (NZDUSD) qui
>   attend juste une zone.
> - **Corrigé : les 4 « Jour en range » ne sont plus muets par MON choix.** Le code l'avouait
>   (`bias.py` : *« écarter un actif parce que le Jour est en range n'est enseigné nulle part »*). On
>   **arme maintenant en suivant le 4h** (ta méthode : *« si D1 range, on suit les TF inférieures »*).
>   → **EURUSD** (4h short) et **USDJPY** (4h long) tradent enfin. **US500 & AUS200 restent muets** :
>   leur 4h est AUSSI en range, aucune direction à suivre (il faudrait le moteur range W1 — à part).
>   Sur démo (Zone 1), marqué `engine=h4_only_armed` → mesuré. Réglable : `strategy_h4_only_arm=false`.
> - **NZDUSD : pas un bug.** Il avait produit un setup valide bloqué par le halt « 3 pertes » (13h54) ;
>   depuis la reprise, sa zone n'est plus valide et il attend. Rien à réparer — je te le dis franchement.
> - **Phase A/B/C (session parallèle) déployée**, sur ta décision : Phase A (conformité ledger, caps
>   charte, **veto OF ON** — tu l'as décidé explicitement), Phase B (4 filtres shadow, zéro blocage),
>   Phase C (SL variable + CHoCH intrazone en shadow). Le preset `.set` (NewsSizing/AICanIncrease=false)
>   est déployé mais **prend effet au prochain re-init de l'EA** (pas de rechargement à chaud = 0 ordre
>   dérangé).
> - **⚠️ Ta règle absolue tenue : 8 ordres avant = 8 survivants, + 2 nouveaux (EURUSD, USDJPY) = 10.**
>   Le veto OF ne peut qu'empêcher une NOUVELLE pose (jamais annuler). Suite de tests **527 verte**.
>
> **>>> 2026-07-22 (~14h25 UTC) : CAP « 1 SEULE IDÉE PAR ACTIF+SENS » ACTIVÉ (ta décision : cap dur) — anti-empilement.**
> - **Ce que ça fait, en clair** : sur un même actif, dans le même sens, on n'arme plus qu'**UNE
>   seule idée**. Le **plus haut horizon gagne** (H4 avant H1 avant M15). Le jumeau A/B d'une même
>   zone reste **une seule idée** (il n'est pas bloqué par lui-même). Le sens OPPOSÉ n'est jamais bridé.
> - **Pourquoi** : le vrai empilement, ce sont **deux idées différentes** sur le même pari, qui
>   gagnent/perdent **ensemble**. Mesuré : sur 17 empilements, la 2ᵉ jambe a **perdu 13 / gagné 4**
>   (−9,28 R), 10/17 corrélés. Les cours : « **jamais deux fois le même pari, corrélation nulle** »
>   (`DEEP_SMART_MONEY_CONCEPTS.md:540`).
> - **⚠️ TA RÈGLE ABSOLUE TENUE : aucun ordre annulé.** Le cap est **SOUPLE** — il retient une
>   **nouvelle** pose corrélée, il **ne touche JAMAIS** un ordre déjà posé (il ne devient dur que
>   s'il n'y a **rien** à annuler). **Vérifié en prod : 10 ordres avant = 10 ordres après**, IDs
>   identiques. Les 4 actifs empilés (USOIL/USDCHF/ETH/BTC, H1+H4) gardent leurs 2 ordres ; leur H1
>   porte `block_soft=CAP_ACTIF_SENS`, leur H4 reste libre.
> - **Effet à partir de maintenant** : si un de ces empilements expire et réapparaît, seul le H4 se
>   ré-arme. C'est le resserrement voulu. **Réglable** : `strategy_cap_symbole_sens_enforce=false`
>   remet les 3 horizons (observation). Suite de tests verte (526), test de sécurité « le cap
>   n'annule JAMAIS un ordre posé » inclus.
>
> **>>> 2026-07-22 (~13h30 UTC) : SÉRIE DE PERTES EXPLIQUÉE + 5 correctifs (juge lit le réel, jumeau A/B, config, TC pétrole).**
> - **Pourquoi 0 ordre en ce moment : la RÈGLE, pas une panne.** 5 pertes de zone d'affilée →
>   garde-fou « arrêt après 3 pertes » (cours : `DEEP_ALTI_SUPPORTS.md:528`). **Se lève seul à minuit
>   GMT**, ou tout de suite via le bouton `Reprendre la séance`. À la reprise, 6 actifs peuvent trader.
> - **La série est banale au comptage** (39 % de réussite → une série de 5 attendue ~1×/jour), et les
>   17 perdants étaient **parfaitement conformes**. **MAIS le dommage (−116 $) était évitable** :
>   deux AUDUSD long **empilés** à 05h42 (H1+M15, même sens, fermés à 15 s d'écart, plus gros lots).
>   Et honnêtement : **2 des 5 stops ont été CHASSÉS** (prix reparti après), pas de vraies invalidations.
> - **Ta question sur XAU/XAG a mis à nu la vérité** : AUDUSD validé qui perd prouve que passer les
>   portes ne garantit rien (`DEEP_GESTION_DU_RISQUE.md:431`). Muter un actif ne le **protège** pas —
>   ça l'exclut. Le moteur range en shadow mesure enfin ce que les muets donneraient.
> - **✅ LE JUGE LIT ENFIN LE RÉEL.** Il ne lisait que la simulation shadow sur bougies. Cas mesuré :
>   AUDUSD, plan identique, shadow = **TP +1**, broker = **SL −1** (stop chassé puis rebond ; la sim
>   ne voit que le rebond). Le juge **récompensait un setup chassé**. Corrigé : quand un setup a été
>   exécuté pour de vrai, c'est SON résultat qui compte. Honnête : **1 cas sur 40** (sim juste à
>   97,5 %), et la rétrogradation de brique **n'avait PAS été faussée**. Je t'avais sur-alarmé.
> - **✅ JUMEAU A/B INTER-ZONES corrigé.** Le dédoublonnage pouvait garder le A d'une zone et le B
>   d'une **autre** : chacun pointait vers un jumeau **jamais publié**, donc l'EA ne pouvait annuler
>   ni l'un ni l'autre → les deux se remplissaient. Les liens orphelins sont coupés (setup redevient
>   autonome, garde son demi-risque). Vérifié : 0 orphelin en prod. Le vrai jumeau reste lié.
> - **✅ MINE `MT5_COMMON_DIR` désamorcée** : une variable, deux sens (5 scripts host / 4 conteneur).
>   Rien de cassé aujourd'hui, mais la définir globalement aurait cassé un groupe en silence. Éclatée
>   en `MT5_COMMON_DIR_HOST` / `MT5_COMMON_DIR_CONTAINER`. Comportement inchangé, mine retirée.
> - **✅ TC PÉTROLE : fin du bombardement `.CLc1`.** Recognia/Exness n'a **aucune analyse** pour le
>   brut — état permanent, pas une panne. Le code le comptait comme échec à chaque passage. Traité
>   comme « non couvert » (saut propre). *(tc_fetch tourne sur le PC → à récupérer côté PC.)*
> - **⚖️ Ce qui t'attend encore (ta décision)** : activer en DUR le plafond « risque cumulé par actif
>   et par sens » (0,50 %) — aujourd'hui en observation, il aurait évité les −116 $ de cette nuit.
>   Conforme aux cours. Tu as choisi « d'abord réparer la mesure » (fait) ; le cap est le prochain pas.


> **>>> 2026-07-21 (~19h30 UTC) : GRAND MÉNAGE DES ERREURS DE CODE — 27 bugs prouvés corrigés, 2 documentés.** (521 tests orderflow + 295 bot verts, 3 EA compilés 0 erreur, aucun comportement de trading modifié)
> - **Ta demande : « corrige toutes les erreurs »**, plan approuvé, puis balayage exhaustif :
>   3 agents d'exploration + 71 agents de vérification adversariale (22 findings bruts,
>   **22 confirmés 3 sceptiques sur 3, 0 réfuté**). Tout est sur `omni-refutation-fixes`.
> - **Les 3 plus graves étaient dans la MESURE (le juge se mentait à lui-même)** :
>   (1) le résolveur simulait les ordres STOP comme des LIMITES → des trades **impossibles**
>   étaient comptés −1R et verrouillés ; (2) « jamais rempli » s'écrivait `EXPIRED 0R` ici et
>   `CANCELLED` sur le VPS — le même mot, deux sens, et des **non-trades dans l'échantillon du
>   juge** ; (3) les pertes ambiguës (`BOTH_HIT_SAME_BAR`, −1R) étaient **exclues** des paniers
>   du juge → chaque brique jugée SANS ses pertes = biais optimiste systématique.
> - **Deux horloges murales cassaient la reproductibilité** : l'heure des killzones et la
>   « période en cours » des pivots venaient de l'heure d'exécution du cerveau, pas des bougies.
>   Deux runs sur les mêmes données → deux mesures. Corrigé : tout dérive des clôtures.
> - **Des garde-fous qui ne gardaient rien** : la fraîcheur order-flow (30 s) ne pouvait
>   **structurellement jamais** déclencher (ts = heure d'écriture, pas des données Binance —
>   un WebSocket mort paraissait frais) ; l'annulation d'un ordre n'empêchait pas de créditer
>   un remplissage postérieur ; la quarantaine punissait des lignes innocentes du journal.
> - **Des choses qui ne s'affichaient jamais** : « Réalisé du jour » (SQL qui plantait en
>   silence depuis toujours), l'ATR des messages NO_SIGNAL (variable jamais assignée), le
>   bilan trading du résumé cron (fonction écrite le 17/07, jamais branchée).
> - **Des données qui se perdaient** : ta décision Telegram `MODIFIED` était **effacée** par le
>   résolveur VPS au cycle suivant (écrasement jsonb → fusion) ; une décision humaine tombait
>   définitivement sur une panne Postgres transitoire (curseur avancé quand même → borné).
> - **Aussi** : fuites de handles EA (×3), drawdown du mail calculé à l'envers, niveau rond
>   d'ETH mesuré contre les multiples de 1000 $, variante shadow `entry_035` sur une fausse
>   proximale, terme 3 du sweep validé par un BOS *antérieur* au balayage, tps figé quand le
>   flux s'arrête, `periodic()` qui tuait tout le service sur une erreur transitoire.
> - **CE QUE JE N'AI PAS CORRIGÉ, ET POURQOI** : (1) l'appariement jumeau A/B peut marier le
>   plan A d'une zone avec le plan B d'une AUTRE (confirmé 3/3) — chemin d'exécution retravaillé
>   aujourd'hui même par une autre session, le toucher à chaud risquait un conflit de
>   comportement ; à traiter en session dédiée. (2) `MT5_COMMON_DIR` : chemin CONTENEUR pour 2
>   scripts, chemin HÔTE pour 5 — vérifié sur le VPS : la variable n'y est définie nulle part,
>   chaque script vit sur son défaut correct ; la définir globalement casserait un groupe.
>   (3) Les lignes historiques `EXPIRED 0R` restent en base telles quelles (rien réécrit).
> - **À DÉPLOYER sur le VPS** pour prendre effet : les 4 scripts `mt5-monitor` corrigés + le
>   service orderflow + recompiler/recharger les 3 EA (fuites de handles).
> - **Ta méthode existe dans les cours — mais pas dans le sens que tu pensais.**
>   « Un range D1 veut dire que quelque chose se prépare » → **OUI**, enseigné (`ICT:558-562` AMD ;
>   `SMC:146` « les ranges = la liquidité **PARFAITE** pour les institutions »).
>   « On peut le savoir en consultant weekly ou monthly » → **NON**. Le W1 est bien une source de
>   biais, mais **aucun passage ne dit de remonter quand le D1 est illisible** — et `SMC:202`
>   prévient : « le concept devient récursif, **embrouille au point de ne rien trader** ».
>   « Et surtout toutes les unités inférieures » → **OUI, c'est LA réponse du corpus** :
>   `SMC:174` « descendre en TF inférieur pour trouver la **manipulation locale** » ;
>   `ICT:634-639` « on descend progressivement H4 → H1 → M30 → M15 ».
>   La méthode, en 8 étapes : **borner le range** → **renoncer au biais** (`SMC:129`, section
>   « Trader SANS biais ») → attendre le prix **à une borne** → **descendre d'UT** → **sweep de la
>   borne PUIS CHoCH avec displacement** → SL au-delà du sweep, TP à l'equilibrium → **risque très
>   faible, PAS de breakeven, arrêt à ~3 pertes**. Aujourd'hui **aucune** de ces 8 étapes ne tourne.
> - **« Si le prix n'est pas revenu, il faut tout retracer » — tu as raison, et la carte EST bien
>   redessinée** (`zones = []` à chaque passe, cadence mesurée 301 s / 6 s crypto). **Le défaut est
>   en aval** : le plan déjà publié n'était pas relu contre le nouveau tracé. **Corrigé.**
> - **🔧 3 bugs de carte corrigés et déployés :**
>   1. **Un plan repris du cache repartait avec son statut de zone d'origine.** Cas réel : ordre
>      2987460826 vivant ~30 min sur une zone abandonnée. Correction **volontairement étroite** :
>      on ne retire que sur statut **DUR** ; l'**absence** du tour ne retire **rien** (c'est
>      l'anti-churn, et ta règle sur les ordres en attente). La jambe B suit désormais sa zone.
>   2. **Un redémarrage offrait 30 min de grâce neuves à tous les suivis.** On **décale** désormais
>      de la seule durée d'indisponibilité : la fraîcheur relative est conservée. Le supprimer aurait
>      clôturé tous les signaux vivants après une coupure — d'où le décalage, pas la suppression.
>   3. **L'expiration était gelée à vie** : `USTECm:H4` vivait **96,00 h** pour un plafond configuré
>      à 48. Replafonnée. N'annule aucun ordre : seule l'échéance change.
> - **🤝 Fusion de ta session parallèle** (`fix/audit-independant-bugs`). Deux conflits, tous deux sur
>   des lignes que **les deux branches amélioraient pour la même raison** — les deux apports gardés.
>   Elle apporte notamment la conversion d'expiration **UTC → heure serveur** : Exness étant en
>   GMT+2/+3, les expirations partaient **2 à 3 h trop tôt**.
> - **📏 La fraîcheur mesurée au sens des cours, et une surprise.** Sur **3 724 FVG réelles** :
>   `mit>1` → **97 % entièrement comblées** (donc les 88 % écartés **ne sont pas des faux
>   négatifs** — le filtre est justifié) ; mais **`mit=1` → 33 % sont DÉJÀ entièrement comblées**,
>   **et nous les armons**. Notre tolérance à une touche laisse passer des zones mortes au sens de
>   `SMC:288`. `imbalance_restante` est désormais calculée et annotée. **Aucun filtre posé.**
> - **Reste à faire** : le moteur RANGE fidèle aux 8 étapes, en observation, avec ses trois bras
>   comparés (bornes / obstacle sans biais / substitution H4). C'est la pièce qui répondra à
>   « le veto D1-range coûte-t-il ou rapporte-t-il ? ».


> **>>> 2026-07-21 (~16h00 UTC) : LE STOP N'EST JAMAIS STRUCTUREL — 8 setups sur 8. La géométrie des zones ne pilote RIEN.** (469 tests verts, 20 setups et 16 ordres identiques avant/après)
> Les lots d'observation du plan sont posés. Ils ne changent **aucune décision** — et ils viennent
> de produire la mesure la plus dure de la journée.
> - **🔴 `SL issu du plancher : 8 sur 8`.** Le SL vaut la distance **standard de 1 ATR** sur la
>   totalité des setups cartographiés, jamais la structure. C'est exactement ce que
>   `DEEP_GESTION_DU_RISQUE.md:300` interdit (« *le SL doit toujours être défini par rapport à la
>   structure, jamais standardisé* »).
>   **Et ce n'est pas un accident** : largeur des zones mesurée entre **0,0246 et 0,6559 ATR**
>   (médiane 0,26). Le plancher étant à **1,0 ATR**, il l'emporte sur **toutes** les zones — aucune
>   n'est assez large pour piloter son propre stop. **La sélection de zone est décorative côté risque.**
> - **🔴 Le stop est posé AVANT l'aimant dans 6 cas sur 8.** Chaque setup a entre **6 et 31 pools de
>   liquidité sous son stop** ; dans 6 cas, notre stop sera pris **avant** que le pool ne soit
>   ramassé — la configuration que `DEEP_SMART_MONEY_CONCEPTS.md:175` décrit comme piégée. Jusqu'ici
>   ces pools n'étaient **jamais regardés** du côté du risque (15 listés côté objectif, 0 côté stop).
> - **🔵 Le `swept` actuel ne mesure pas ce qu'il prétend** : au sens des cours (traverser +
>   clôturer au-delà d'un **vrai** niveau de liquidité), seules **30 zones sur 1 105** sont balayées,
>   et **2** réunissent les trois termes (avec la cassure de structure qui acte la fin de la
>   manipulation). Notre drapeau, lui, se déclenche bien plus souvent : il parle d'autre chose.
>   `sweep_cours` est ajouté **en observation**, `swept` est inchangé, la porte reste **OFF**.
> - **🕒 L'heure des killzones était fausse de 7 heures** (15 h réelle contre 8 h prise sur la bougie
>   de cartographie) — pire que les 4 h estimées. Toute mesure de killzone antérieure est à jeter.
>   Corrigé, et la session est désormais annotée sur **tous** les horizons (le corpus se contredit
>   sur le swing : seule la mesure peut trancher).
> - **🗑️ Code mort retiré** : `MAX_SETUPS_PER_SYMBOL = 2`, annoncé comme « cap dur d'exposition »,
>   n'était **lu nulle part**. Un garde-fou qui ne garde rien est pire qu'aucun garde-fou.
> - **Erreurs que j'ai faites et corrigées en route** : `Zone` utilise `slots` (impossible d'y greffer
>   un champ à la volée) ; ma première version cherchait la cassure de structure **dans le mauvais
>   sens** (un CHoCH au lieu d'un BOS : après un balayage des creux, la fin de manipulation d'un
>   ACHAT est une cassure **haussière**) ; et mon premier relevé annonçait « 0 pool » alors que mon
>   appel de test omettait la tolérance que la production, elle, transmet bien.


> **>>> 2026-07-21 (~15h30 UTC) : LA MANIPULATION N'EST PAS CE QUI NOUS TUE — et l'auto-audit des stops, cassé depuis toujours, est réparé.** (460 tests verts, 16 ordres intacts)
> - **Sur NZDUSD, notre stop n'a PAS été chassé.** Après le stop à 0,58331, le prix est descendu
>   **11,2 pips plus bas** (0,58219 = 0,70 ATR), n'est **jamais** revenu au prix d'entrée, et le TP
>   n'a jamais été approché. **Un stop plus large aurait coûté 0,26R de plus.** Le système le confirme
>   désormais tout seul : `post_sl_mfe_r = −0,99` sur ce setup.
> - **✅ L'AUTO-AUDIT DES STOPS EXISTE ENFIN** — la boucle que les cours prescrivent (« *ont-ils touché
>   le SL ? sont-ils bien placés ?* », `DEEP_ALTI_PLANS_ACTION.md:262`). Elle était **structurellement
>   impossible** : `post_sl_mfe_r` = **0 sur 383**. Le résolveur ne peut le calculer qu'à l'instant où
>   il détecte le stop — or à cet instant aucune bougie ne suit encore — et la ligne devient alors
>   finale, donc verrouillée par les deux gardes anti-écrasement. **Passe dédiée** qui n'écrit **que
>   cette colonne** (impossible de corrompre une résolution) → **32 stops sur 35 mesurés**.
> - **Deux erreurs que j'ai faites et corrigées en route** : (1) l'audit en **H4** ne voyait rien (un
>   stop à 13h20 n'a pas de bougie H4 avant 16h00) → cascade **M15 → H1 → H4** ; (2) sans borne, il
>   mesurait l'excursion max sur **5 jours** et sortait des « **+13,93R après le stop** » qui ne
>   veulent rien dire → **fenêtre de 4 h**, adaptée à l'unité de temps.
> - **CE QUE LA MESURE DIT MAINTENANT** : sur 32 stops — **11 chassés** (le prix revient chercher
>   l'objectif dans les 4 h), **9 retours partiels**, **12 vraies invalidations**.
>   **Et la répartition est frappante : M15 → 10 chassés sur 23 (retour moyen +1,62R) ; H1 → 0 sur 7
>   (retour moyen −0,66R).** La chasse est un phénomène **M15**, absent en H1.
> - **La cause racine trouvée, et elle est dans les cours** : notre SL vaut **exactement 1,0000 ATR**
>   — une distance **standard**, que `DEEP_GESTION_DU_RISQUE.md:300` interdit explicitement (« *le SL
>   doit toujours être défini par rapport à la structure, jamais standardisé* »). Pourquoi ? La FVG
>   faisait **0,4 pip = 2,5 % de l'ATR** : `find_fvg` n'a **aucun filtre de taille minimale**. Une
>   zone de 0,4 pip n'est pas une zone, c'est un point — et son R minuscule fait passer n'importe
>   quel mouvement normal pour une « chasse ».
> - **Deux autres écarts vérifiés** : `swept_before_zone` teste **le bord de la zone**, jamais un
>   equal low / plus-bas de session (le `swept=true` de NZDUSD ne voulait rien dire) ; et
>   `_liquidity_ctx` ne regarde, pour un achat, que les pools **au-dessus** (côté objectif) — **zéro
>   information côté risque**.
> - **CE QUE JE N'AI PAS FAIT, ET POURQUOI** : élargir les stops (mesuré : +0,05 ATR → +3,33R mais
>   **+0,50 ATR → −2,73R**, tout le gain venant de 2 trades) ; activer `fvg_needs_sweep` (`swept=False`
>   fait **mieux** que `swept=True`) ; supprimer Ichimoku (il est **net positif +1,03R** là où
>   `price_action` perd −5,37R — l'intuition désignait le mauvais coupable).


> **>>> 2026-07-21 (~14h30 UTC) : LE NZDUSD PERDANT ÉTAIT L'EMPILEMENT, EN VRAI, LE JOUR MÊME.**
> - **« NZDUSD −28,62 $, qu'est-ce qui n'a pas marché ? »** — Le trade lui-même était **conforme** :
>   biais D1 **et** H4 haussiers (alignés), zone en **discount** (fib 0,315), liquidité **balayée**,
>   entrée au prix planifié, stop structurel, objectif **1R exact**. Le prix est entré dans la zone
>   et l'a traversée : c'est le marché, pas un défaut.
>   **Mais ce n'était pas UN trade.** La même imbalance (zone haute 0,58494) a été jouée sur **H4
>   ET sur H1**, les deux à l'achat, à **19 min d'intervalle** → 0,2853 % + 0,1843 % = **0,4696 %**
>   sur un seul actif, les deux stoppées : **−47,10 $**, pas −28,62 $. C'est **exactement**
>   l'empilement mis en mesure une heure plus tôt — il s'est reproduit le jour même.
>   À charge aussi : score **0,36/1** (faible), brique **FVG** (celle qui filtre le moins).
>   Journée : 18 idées, 21 positions, **+31,91 $** (R par idée −0,04).
> - **« Je comprends pas ces deux messages »** — (1) le rattrapage de 6 297 lignes venait de la
>   réparation de l'ingestion gelée : **que des avis de blocage du vieil EA, aucun vrai trade**, et
>   un seul message au lieu de 6 297. (2) **« ERROR: simulated failure » était MON TEST** : j'ai
>   cassé l'import volontairement pour prouver que la garde sonne au lieu de se taire. Ce n'était
>   pas une panne — **j'aurais dû prévenir avant.**
> - **Corrigé** : le résumé de rattrapage comptait « 1 × INSERT / CREATE / COPY » — des **étiquettes
>   de commande psql** prises pour des données. Elles sont filtrées (`^[A-Z][A-Z_]*\|`) ; sans ce
>   filtre elles entraient aussi dans la boucle de notification.


> **>>> 2026-07-21 (~14h00 UTC) : TU AVAIS RAISON — MES DEUX CORRECTIFS AURAIENT TUÉ TES DEUX GAINS BTC. ABANDONNÉS.** (446 tests verts, EA 0 erreur, 16 ordres intacts)
> - **Tes 2 gains BTC, produits par quoi exactement.** `65302` (+22,80 $) = une **réentrée** : rempli
>   01h56 → objectif 02h05 → ordre reposé 31 s après → rempli 02h15 → objectif 02h54. **9 min 28 s
>   entre la sortie et la réentrée, jamais deux positions ensemble**, 0,12 % à la fois = la dose
>   normale. `66215` (+11,55 $) = **deux demi-jambes** à 0,06 % chacune, soit 0,12 % au total.
>   **Aucun des deux n'a sur-risqué quoi que ce soit.**
> - **Et les cours enseignent les deux.** Réentrée : `DEEP_ALTI_SUPPORTS.md:601` (Sortie 1 → Entrées
>   2, 3, 4), condition unique « une nouvelle entrée valide » ; en range « répéter tant que le range
>   tient ». Deux jambes à risque partagé : `DEEP_SMART_MONEY_CONCEPTS.md:389/619/632` (« DEUX ordres
>   limites… on répartit le 1 % », « 0,5R + 0,5R »). Le seul « ne pas re-rentrer » du corpus est dans
>   la section **anti-revanche**, avec pour délai « quelques minutes ».
> - **Contrefactuel de mes correctifs, sur l'historique réel** : annuler le jumeau = **−39,84 $** pour
>   −0,6 % de risque de pointe ; interdire la réentrée = **−50,60 $** pour **zéro** réduction de risque.
>   **Les deux sont abandonnés.** Le second punissait une zone *parce qu'elle avait marché*.
> - **✅ LE R EST ENFIN COMPTÉ PAR IDÉE.** Une idée jouée en deux jambes risque la moitié sur chacune
>   mais produit deux lignes à ±1,00R : elle était comptée **double**. C'est ce qui t'a fait lire
>   « −2R » sur USDCHF là où **une seule unité** avait été perdue, et je l'ai répété comme tel.
>   Chiffre honnête maintenant affiché : **28 idées / 33 positions → −1,38R, PF 0,90, −0,54 $**,
>   contre « +0,61R, PF 1,04 » au compteur par ligne. L'écart est **expliqué dans le message**, et le
>   compteur par ligne reste visible : rien n'est caché.
> - **🔴 UN COMMENTAIRE FAUX DANS LE CODE DE PRODUCTION, corrigé.** `zone_registry.py:494` affirmait
>   « les cours enseignent DEUX entrées sur une zone : le repli ET la cassure ». **Faux**, vérifié sur
>   tout le corpus : les entrées de zone SMC/ICT sont **exclusivement des limites**. Le seul ordre
>   stop enseigné est le straddle news — et là le cours ordonne d'**annuler la jambe opposée**.
>   Le scénario B « cassure » est donc **NON ENSEIGNÉ** : il est désormais tagué comme tel dans le
>   code et les données. Je ne le retire pas de moi-même — c'est ton choix, pas une correction.
> - **📏 LES PLAFONDS NE REFUSENT PLUS EN SILENCE.** `ZoneMaxPosPerSymbolAllAB` et
>   `ZoneMaxPosPerFluxAB` écartaient des setups par un simple `continue;`, sans le moindre événement :
>   impossible de savoir ce qu'ils coûtent, donc impossible de les défendre. Ils émettent maintenant
>   `BLOCK_CAP_SYMBOLE` / `BLOCK_CAP_HORIZON`.
>
> **DEUX DÉCISIONS QUI T'APPARTIENNENT** (rien n'est fait sans ton accord) :
> 1. **Le vrai empilement, que rien ne garde** : deux idées *différentes*, même actif, même sens,
>    horizons différents, **chacune à taille pleine**. Vu en direct aujourd'hui : AUDUSD long M15
>    (+28,22 $) **et** H1 (−41,89 $) ouverts **la même minute**, 0,2740 % + 0,4196 % = **0,6936 %**
>    sur un seul actif, net **−13,67 $**. Les cours ne chiffrent aucun plafond de positions
>    simultanées — ils disent seulement « préférer des actifs à corrélation nulle ». Règle proposée
>    (à valider ou refuser) : **plafond 0,50 % par actif ET par sens**. Sur l'historique elle
>    n'aurait touché **qu'un seul couple sur 33 positions**, et **aucune** des deux idées BTC.
> 2. **Garder ou retirer le scénario B (cassure)**, qui n'a aucune source dans les cours.


> **>>> 2026-07-21 (~13h30 UTC) : UN SURVEILLANT QUI MENTAIT DEPUIS 22 H, LE PÉTROLE SANS PROTECTION, ET LA PAUSE QUE J'AVAIS INVENTÉE — RÉPARÉS.** (444 tests verts, déployé en maintenance, 14 ordres avant / 14 après)
> - **🔴 `monitor.sh` échouait en silence depuis le 20/07 14h20 — 257 cycles journalisés « OK ».**
>   Une ligne abîmée du journal de l'EA (deux écritures entrelacées : `0.0000` collé à
>   `2026.07.20 14:17`) faisait rejeter **tout** l'import. Résultat : la mesure des trades gelée
>   **22 h 44**, et ton bilan Telegram de 06h30/18h30 annonçait « 0 trade » — un faux « tout est
>   calme ». Reproduit à l'identique avant correction, puis réparé : les lignes sont **validées
>   colonne par colonne** avant l'envoi (une ligne abîmée est écartée et comptée, jamais avalée),
>   et le script **sort désormais en erreur** au lieu de faire semblant. Vérifié : ingestion
>   repartie, 343 999 lignes acceptées, code de sortie 1 sur panne simulée.
> - **🚨 Garde anti-déluge posée juste à temps.** Le rattrapage contenait **312 317 lignes**, dont
>   177 947 `BLOCK_LOSS_STREAK` — un type **notifié**. Sans garde, la réparation t'aurait envoyé
>   des dizaines de milliers de messages. Désormais : au-delà de 50 lignes d'un coup, tout entre en
>   base et il ne part **qu'un seul message de synthèse**. Vérifié en vrai : 6 297 lignes → 1 message.
> - **🔵 Le pétrole n'avait AUCUNE protection news.** `USOILm` avait été ajouté au suivi le 20/07
>   mais jamais dans la table des devises (`news.py`) : `_SYM_CCY['USOILm']` valait `()`, donc aucun
>   événement ne le concernait — seul des 16 instruments dans ce cas. Corrigé, **et** une garde
>   signale maintenant tout instrument suivi sans devise : c'est ce silence qui avait laissé le trou.
> - **⚖️ LA GARDE QUI MANQUAIT : L'ÉTAT DU COMPTE.** 18 surveillants tournaient, aucun ne lisait
>   `ACCT.txt` — pourtant écrit toutes les 15 s avec la série de pertes, la perte du jour, le risque
>   engagé, la baisse d'équité. C'était le seul trou qui touchait l'**argent**. Nouvelle garde toutes
>   les 5 min, seuils tirés des cours (3 pertes consécutives, −2 %/jour, risque engagé, position sans
>   stop). Elle **alerte**, elle ne décide rien.
> - **🗑️ LA PAUSE PAR ACTIF EST RETIRÉE.** Tu ne l'as jamais demandée et aucun cours ne la prescrit.
>   Elle ne retient plus rien ; il reste une **annotation** pour garder la question mesurable
>   (« re-rentrer juste après une perte coûte-t-il quelque chose ? »). Les gardes des cours restent :
>   3 pertes de suite et −2 %/jour, par séance et par compte.
> - **🐛 BUG TROUVÉ EN LE RETIRANT, et il était plus grave que la pause elle-même.** Le feed est
>   écrit depuis l'**union** « setups du tour + setups du cache », mais le calcul des blocages ne
>   tournait que sur ceux du tour. Un setup passé en cache gardait sa raison de blocage **gelée**,
>   indéfiniment (le cache survit au redémarrage). Constaté en direct : `POI_USDCADm.txt` réécrivait
>   `block=PAUSE_APRES_PERTE` **après** la suppression de la porte — et en blocage **DUR**, donc
>   « annule l'ordre ». Corrigé : un blocage décrit toujours l'instant présent. Test de
>   non-régression écrit **et vérifié comme capable d'échouer** sans le correctif.
> - **Vérification honnête** : « 2 crons en doublon » annoncé par l'audit → **faux**, les doublons
>   venaient des fichiers `.bak.*` que cron n'exécute jamais. Les fichiers actifs sont propres.


> **>>> 2026-07-21 (~12h50 UTC) : JE ME SUIS TROMPÉ SUR TES DEUX PERTES USDCHF — elles ont coûté UNE unité de risque, pas deux.** (mesure sur les événements réels de l'EA + la base ; rien n'est encore déployé)
> - **Le partage de risque entre jumeaux FONCTIONNE.** Les deux jambes d'une idée (A repli + B cassure)
>   portent un risque **rigoureusement égal dans 14 idées sur 18**, chacune à la **moitié** (0,5 ×
>   le multiplicateur d'horizon H4 1,0 / H1 0,6 / M15 0,4). Tes 2 pertes USDCHF : **0,12 % par jambe**
>   là où un setup seul en porte 0,24 % → **une unité risquée, perdue une fois** (−24,06 $).
> - **Ce que tu voyais est un défaut d'AFFICHAGE.** Chaque jambe est journalisée « −1,00R », donc une
>   idée qui perd une unité s'affiche **« −2R »**. C'est ce qui t'a alarmé — et je te l'ai répété à tort.
>   Sur tout l'historique : **+0,58R affiché** contre **−0,41R** une fois chaque idée comptée pour ce
>   qu'elle a vraiment risqué. Les **dollars sont justes** : +7,16 $ sur 24 idées closes.
> - **L'audit qui annonçait « risque doublé, 3 paires sur 5 » était FAUX**, et sa contre-enquête aussi :
>   les deux comparaient une jambe de jumeau à un setup solo d'un **autre horizon**, sans le multiplicateur.
> - **Un seul vrai doublement de risque, et il ne vient pas des jumeaux** : `BTCUSDm:M15:FVG:65302.39`
>   ouvert **deux fois en scénario A** sur la même clé `ZL:M15:09961C57` (01h56 et 02h15) — 0,227 %
>   contre 0,118 % pour l'idée BTC voisine. La garde « déjà une position sur cette zone » n'a pas tenu.
>   1 cas sur 31 positions, **et il a gagné** (+22,80 $) : c'est ce qui l'a rendu invisible.
> - **Défaut réel confirmé n°2** : l'annulation du jumeau ne se déclenche **jamais** (0 sur 18 idées).
>   Cause certaine, lue dans le code : le contrôle est placé **après** `ZX_HasPendingSym` — quand une
>   jambe se remplit, l'autre a déjà son ordre en attente, donc la ligne n'est jamais atteinte ; et
>   elle annulerait de toute façon **l'ordre de la jambe remplie** au lieu du sien.
> - **Défaut réel confirmé n°3** : 4 idées sur 18 ont des **jambes inégales** (pire cas ETHUSD : A posé
>   seul à 0,42 % puis B à 0,18 % → 1,5 unité). Quand une jambe est posée **avant** que l'autre existe,
>   elle part à taille pleine et son ordre **n'est jamais redimensionné**.
> - **Remarques traitées cette heure** : « pyramide de lots » → **EXPLIQUÉE** (les cours l'enseignent
>   — DEEP_ALTI_SUPPORTS IV.8 — mais comme une **2ᵉ position après sécurisation au point mort**, jamais
>   un multiplicateur ; et sa séquence exige point mort + sortie partielle, deux briques déjà mesurées
>   perdantes ici) ; « les trades perdants ne sont pas corrigés » → **EN COURS** (c'est exact).
> - **Ordre des corrections à venir** : R pondéré par idée → garde anti-réentrée sur la même clé de
>   zone → annulation du jumeau → partage de risque quand une jambe est posée seule.


> **>>> 2026-07-21 (~11h20 UTC) : LES 3 DERNIÈRES REMARQUES ROUVERTES SONT TRAITÉES — pause par actif, messages vocaux, statuts individuels.** (439 tests cerveau + bot verts, déployé en fenêtre de maintenance)
> - **PAUSE PAR ACTIF après une perte** (ta remarque « encore perdu sur USDCHF, c'est un problème
>   profond ») : un stop touché met **cet instrument** en pause 60 min (4 h après 2 pertes d'affilée) ;
>   un gain remet le compteur à zéro. Les autres actifs continuent normalement. Conforme aux cours
>   (anti-revanche : « ne pas re-rentrer immédiatement après une position »).
>   **⚠️ Piège évité avant déploiement** : la première version retirait l'actif du feed — l'EA aurait
>   donc **annulé les ordres déjà posés** sur lui. Corrigé : la pause est un blocage **souple**
>   (pas de nouvelle pose, l'ordre qui dormait garde sa place), et devient dure seulement quand il
>   n'y a **rien** à annuler. C'est ta règle : un ordre en attente ne risque rien.
> - **MESSAGES VOCAUX** : tu peux envoyer un vocal au bot (jusqu'à 2 min). Il est transcrit
>   **localement sur le serveur** (aucune clé externe, rien ne sort de la machine), tu **vois le
>   texte compris**, puis tu choisis : en faire une remarque, l'envoyer à l'IA, ou annuler. Rien
>   n'est enregistré avant ton clic.
> - **STATUTS INDIVIDUELS** : fini le fourre-tout « TRAITEE ». Chaque remarque porte désormais
>   **CORRIGÉE / EXPLIQUÉE / REFUSÉE / EN MESURE / EN COURS** avec **sa** réponse, et le marquage
>   groupé est **impossible par construction** (une remarque à la fois, réponse obligatoire).
>   C'est la correction du défaut que tu as pointé : « mes remarques ont été triées, pas traitées ».


> **>>> 2026-07-21 (~11h00 UTC) : BOUCLE D'ORDRES GBPUSD TUÉE + FAUSSE ALERTE USOIL COMPRISE + LES ACTIFS MUETS SONT ENFIN NOMMÉS.** (411 tests verts, EA 0 erreur, vérifié en direct)
> Tes 5 remarques, causes trouvées et corrigées :
> - **🔴 « Il y a encore une boucle, regarde GBPUSD » — VRAI.** Plus dans les messages, mais dans les
>   **ordres** : la même cassure posée puis annulée **6 fois en 5 minutes** (08h48-08h53). Un plan
>   dont le prix a déjà franchi le stop est refusé par l'EA (à raison) mais le cerveau **continuait
>   de le publier**. J'avais corrigé ce test pour les annonces, pas pour le feed. Fait — vérifié :
>   plus aucune valse sur GBPUSD.
> - **🔴 « SL/TP différent du plan » sur USOIL — FAUSSE ALERTE.** Le rapprochement appariait ordre et
>   plan **par proximité de prix** : l'ordre **M15** (79,265) a été comparé au plan **H4** (79,230),
>   3,5 centimes d'écart. Deux horizons, donc SL/TP forcément différents. L'ordre était **exactement
>   conforme à son plan**. → Appariement désormais par **identité de zone** (l'EA exporte le
>   commentaire `ZL:<UT>:<hash>` sur les ordres en attente ; l'empreinte est recalculée à l'identique
>   côté surveillance — vérifié sur le cas réel : `893E9DB5`). Résultat immédiat :
>   **17 ordres et 2 positions conformes aux 24 zones armées, zéro anomalie**.
> - **« anomalie résolue, c'est quoi ça ? »** : c'était le retour à la normale de cette fausse alerte.
>   Le fond est réglé.
> - **« Je ne vois jamais les autres actifs » / « il y a une limite d'ordres ? »** : **aucune limite
>   ne bride** (aucun plafond déclenché en 24 h). C'est le **veto Jour→4h** des cours qui écarte la
>   moitié des instruments à tout moment. → Le résumé de tes signaux **nomme désormais les actifs
>   muets et la raison** (« Jour en range : EURUSD, XAUUSD… · 4h contraire : GBPUSD… »).


> **>>> 2026-07-21 (~09h20 UTC) : LE JUGE DE LA MESURE EST RÉVEILLÉ — « la mesure gouverne » n'était pas tenu, il l'est maintenant.** (410 + 231 tests verts, vérifié en direct sur tes données)
> Ta question « t'as pas l'historique des trades, tu sais pas ce qui marche ? » a mis le doigt sur le
> cœur de la charte. Vérification faite : **le juge était mort à trois niveaux**.
> - **Il ne tournait JAMAIS** : tout son bloc dépendait d'une option (`strategy_digest_hour_utc`)
>   restée à −1 sur le VPS → juge, audit des stops et bilan des régimes **sautés depuis toujours**.
> - **Il ne distinguait RIEN** : regroupement par une étiquette que **100 % des lignes** portent →
>   **1 seul panier** de 59 résultats. Impossible de retirer quoi que ce soit.
> - **Il n'avait AUCUN effet** : verdicts journalisés puis oubliés, jamais relus à l'armement.
> **Ce qui marche maintenant, mesuré en direct** : **10 paniers** jugés par **brique ET horizon** —
> FVG repli intraday **n=23, PF 0,92, espérance −0,04 (plus que 7 trades avant verdict)** ; FVG
> cassure intraday n=13, PF 1,37, +0,15 ; FVG repli day n=6, PF 5,0 ; OB repli intraday n=6…
> Les verdicts sont **persistés** (`GATE_VERDICTS.json`), **relus à chaque armement** (« verdicts de
> mesure relus : 10 briques jugées »), et une brique jugée perdante **cessera de poser des ordres**
> tout en **restant mesurée** (doctrine shadow de la charte). Convocable à la demande depuis
> ⚙️ Réglages → **« Juger maintenant »**, visible dans **🧪 Modules**, seuil et heure réglables.
> **Honnêteté** : aucun panier n'atteint 30 → **rien n'est retiré aujourd'hui**. Le premier vrai
> verdict tombera sur le FVG intraday au repli (le panier légèrement négatif) dans ~7 trades.
> La valeur n'est pas un couperet immédiat : c'est que **la boucle est enfin réelle**.

> **>>> 2026-07-21 (~09h00 UTC) : TON SYSTÈME ÉTAIT BLOQUÉ DEPUIS 3 h 30 SANS POUVOIR REPARTIR — débloqué + 4 correctifs de fond.** (386 + 174 tests verts, EA 0 erreur, vérifié en direct)
> Ta remarque (« pourquoi seulement ~10 ordres ? pourquoi 2 pertes sur USDCHF ? t'as pas
> l'historique ? ») a déclenché un audit des 21 trades des 24 h. Résultats **mesurés** :
> - **🔴 IMPASSE (le plus grave)** : 3 pertes d'affilée avaient armé la garde « série de pertes »
>   (règle des cours). Mais le compteur regardait **7 jours** et ne se remettait à zéro **que sur un
>   trade gagnant** — impossible, puisque tout était bloqué. **21 zones prêtes, 0 ordre, 3 h 30
>   d'arrêt**, sans issue automatique. → La garde devient un **arrêt de SÉANCE** (repart le
>   lendemain) + un bouton **« Reprendre la séance »** dans ⚙️ Réglages. Testé : `zstreak` 3 → 0,
>   **3 ordres repartis**.
> - **🔴 LES 2 PERTES USDCHF** : ce n'était pas une reprise après perte, c'était **la MÊME zone jouée
>   par ses deux scénarios** (limite + cassure), remplis à 11 min d'intervalle → **risque doublé sur
>   une seule idée**, même stop, même invalidant. Les cours divisent le risque sur **deux zones
>   différentes**. → Les deux scénarios **partagent** désormais le risque et **s'excluent**
>   (l'un rempli → l'autre retiré). Vérifié dans le feed (champ `twin`).
> - **🔴 ZONE TROP PETITE POUR LE BRUIT** : 0,3 pip de large, cible 2,5 pips, spread qui mange le
>   chemin. → Nouveau **filtre de viabilité** : cible ≥ **3 × le spread**, sinon on ne pose pas.
> - **🔴 LE SCORE TRIE À L'ENVERS** (n=21) : perdants **63/100 et 3,3★**, gagnants **50/100 et 2,6★** ;
>   le plus beau setup du jour (85/100, 4★) a perdu. → La **dérogation « bon score »** posée la veille
>   est **suspendue** jusqu'à preuve.
> - **✅ LE « ~10 ORDRES » N'EST PAS UNE BRIDE** : aucun plafond ne s'est déclenché en 24 h
>   (exposition, cluster, marge, par symbole : **0**). Le vrai entonnoir : 48 créneaux → **21 tués
>   par le veto Jour→4h** (règle n°1 des cours) → 1 109 zones → 66 fraîches → **21 setups armés**.
>   Les 5 actifs « jamais servis » (USDJPY, XAU, XAG, AUS200, EURUSD) sont tous vetoés par ce biais.
> - **✅ CE QUE TU AS AIMÉ EST CONFORME** : se repositionner après un gain quand la tendance continue
>   est enseigné (chaque cassure dans le sens du biais = nouvelle opportunité) — à ne pas confondre
>   avec le pyramidage sur position ouverte, lui mesuré perdant.
> - **Reste à faire (prochaine étape)** : réveiller le juge (gate) — il est désactivé et ne juge qu'un
>   seul godet global ; il doit trancher **par brique et par horizon**. C'est la vraie réponse à
>   « tu sais pas ce qui marche ? ».

> **>>> 2026-07-20 (~22h40 UTC) : petit correctif — l'alerte « USDSGD bougies périmées » était un faux positif de ma part.**
> USDSGD ayant été retiré (remplacé par USOIL), ses anciens fichiers de bougies restaient sur le
> disque : la surveillance les voyait vieillir et alertait sur un flux qu'on ne suit même plus.
> Fichiers morts supprimés, et la surveillance **ignore désormais tout instrument qui n'est plus
> publié par le cerveau** — un actif retiré ne peut plus déclencher d'alerte à vie.
> Vérifié : 64 flux de bougies contrôlés, aucun problème. Rien touché côté trading.
> **Au passage, ta question « on n'arrive pas à se connecter à l'application »** : le bot Telegram
> répond normalement ; en revanche MT5 n'accepte **qu'une session à la fois** par mot de passe —
> quand tu te connectes depuis le téléphone, le terminal du VPS est éjecté, et inversement (une
> connexion depuis une autre adresse a bien été vue à 20h46). Solution : utiliser le **mot de passe
> investisseur** (lecture seule) sur vos téléphones, ou un second compte démo pour vos essais.

> **>>> 2026-07-20 (~21h00 UTC) : LE DÉSORDRE DES SIGNAUX ÉTAIT UN BUG — RÉPARÉ + ENVOI MIS EN RENDEZ-VOUS + TU RÈGLES TOUT TOI-MÊME + USOIL REMPLACE USDSGD.** (384 + 174 tests verts, EA 0 erreur, 16 charts)
> **Ce que tu as signalé** : « des signaux sans cesse, des invalidations sans cesse, en même temps —
> c'est du désordre, il n'y a plus de logique ».
> - **C'ÉTAIT UN BUG** : **131 signaux en une heure** sur BTCUSD — le même setup annoncé toutes les
>   8 secondes, invalidé aussitôt, ré-annoncé. Une zone dont le prix avait cassé le stop restait
>   cartographiée indéfiniment. Réparé, vérifié : **0 signal parasite** ensuite.
> - **TA REMARQUE SUR LA MANIPULATION ÉTAIT JUSTE** (les cours : « une casse avec le corps dont la
>   bougie suivante réintègre immédiatement équivaut à une casse-mèche »). Ma première correction
>   était trop brutale : désormais une zone n'est tuée que si la cassure est **confirmée** — un
>   simple **sweep de liquidité ne tue plus la zone**, il est même ce que la méthode attend.
> - **ENVOI FIXE, ORDONNÉ, CONTRÔLÉ** : les signaux d'étude partent aux **rendez-vous** (après chaque
>   clôture 4h : 00h05 · 04h05 · 08h05 · 12h05 · 16h05 · 20h05 UTC), **3 maximum**, **les meilleurs
>   d'abord**, **seuil 50/100**, et **un seul résumé** pour le reste (« X mineurs, Y invalidées »).
>   Plus aucun message d'invalidation isolé. **Ordre garanti** : une file unique — le 1/2 et le 2/2
>   d'un signal ne peuvent plus être séparés. Les notifs de **trades restent immédiates**.
> - **TU ES INDÉPENDANT** : ⚙️ Réglages → **📡 Envoi des signaux** (rendez-vous, plafond, seuil,
>   silencieux) avec **✍️ Saisir ma valeur** pour taper tes heures et tes chiffres au clavier —
>   idem pour les briefs, le rappel et les plafonds de risque.
> - **USDSGD retiré → USOIL (pétrole WTI)** : vérifié chez le broker (bougies exportées) et chez
>   TradingView (`FX:USOIL`), classe « matière première », 16 graphiques actifs avec l'EA.
> - **Ce qui n'a PAS été fait, et pourquoi (les cours)** : stop au point mort à +1 % du jour (les
>   cours : +1R **du trade**, jamais selon la journée, et interdit en range ; notre mesure dit BE
>   perdant) ; éloigner un ordre pour éviter qu'il se déclenche (introuvable dans les cours : on
>   choisit la zone profonde d'avance, sinon on abandonne) ; placer sur tous les actifs (les cours
>   disent « 2-3 actifs maximum »). Et un **signal invalidé n'est pas un mauvais signal** : le stop
>   est posé là où le scénario meurt — 131 par heure, ça oui, c'était anormal.

> **>>> 2026-07-20 (~17h20 UTC) : TES ORDRES NE SONT PLUS BALAYÉS À CHAQUE TRADE.** (plan approuvé, EA 0 erreur, 356 tests verts, prouvé en production)
> **Ta question** : « pourquoi dès qu'un signal est exécuté tous les ordres placés disparaissent ? »
> **La réponse** : une garde de l'EA comptait les entrées remplies dans l'heure ; à la 2e, elle
> annulait **TOUS** les ordres en attente, sur tous les symboles (c'est ce qui a effacé tes 9 ordres
> à 14h10). Elle mélangeait deux choses très différentes : protéger le capital, et régler le rythme.
> **Ce qui change** — les gardes sont maintenant séparées :
> - **DURES (inchangées, elles annulent tout)** : perte du jour, objectif du jour, série de pertes,
>   drawdown, exposition du compte, position sans stop. Là, un ordre en attente est dangereux parce
>   qu'il peut se remplir — on le retire, c'est normal.
> - **SOUPLE (le rythme d'entrées)** : elle **n'annule plus rien**. Elle empêche seulement de poser
>   de NOUVEAUX ordres. Tes ordres déjà placés gardent leur place.
> - **DÉROGATION QUALITÉ** (ta phrase : « du moment où les signaux sont bons voire très bons, il n'y
>   a pas de problème ») : un setup noté **≥ 75/100 ou 4 étoiles** est posé **même** pendant la garde
>   de rythme. Chaque dérogation est journalisée pour qu'on mesure ce qu'elle rapporte.
> **PREUVE EN DIRECT (17h19)** : 3 positions se sont remplies dans l'heure — dont deux à 22 secondes
> d'intervalle — et **14 ordres en attente sont toujours là**. Avant, il n'en serait resté aucun.
> Le vrai filet reste en place : le plafond de risque total (10 %) et la détection d'une position
> sans stop, eux, arrêtent toujours tout. C'est le RISQUE qui borne, plus un compteur de rythme.

> **>>> 2026-07-20 (~16h00 UTC) : TU AVAIS RAISON — 3 VRAIS BUGS TROUVÉS ET RÉPARÉS + 2 SCÉNARIOS PAR IDÉE + 16 CHARTS.** (plan approuvé, déployé, EA 0 erreur, 354 + 97 tests verts)
> Tu as dit « il y a un truc qui cloche, je ne crois pas que ce soit juste un manque de setups ».
> L'audit (6 enquêteurs) t'a donné raison sur toute la ligne.
> - **🔴 BUG 1 — la mesure était MORTE depuis 14h02.** Une erreur SQL bloquait l'enregistrement du
>   1er trade ; le système rejouait la même ligne **772 fois** et TOUT restait coincé derrière : plus
>   aucune notification « ordre placé », plus aucun trade en base (le registre était **vide**).
>   C'est exactement ton « je ne vois aucun ordre placé ». **Réparé** — et la pompe est désormais
>   increvable : une ligne qui échoue 3 fois est mise de côté (avec alerte) au lieu de tout bloquer.
> - **🔴 BUG 2 — l'ORDER BLOCK, le POI central des cours, était quasi mort.** Le détecteur ne
>   regardait que le dernier sommet/creux validé : une cassure survenue 3 bougies plus tôt était
>   oubliée. Mesuré : Order Block trouvé sur **5 % des cas** (2 sur 673 zones aujourd'hui !) contre
>   **72 %** en regardant les 3 derniers points. Le système ne tradait quasiment que des FVG.
>   **Réparé** — et un Order Block est déjà réapparu sur USDCHF dans l'heure.
> - **🔴 BUG 3 — tes ordres étaient annulés pour rien.** À 14h10 la garde « 2 entrées/heure » a
>   supprimé **les 9 ordres en attente**. Or ta règle est claire : un ordre en attente ne risque
>   rien. **Corrigé** : les limites de capacité empêchent d'en poser de nouveaux, elles n'annulent
>   plus ceux qui existent. Et les news ne font plus le va-et-vient (une fois écarté, on attend la
>   fin de la fenêtre).
> - **🎯 DEUX SCÉNARIOS PAR IDÉE (ta demande, conforme aux cours)** : les cours enseignent BIEN les
>   deux entrées — repli (limite) ET cassure confirmée par une clôture (stop). Chaque zone valide
>   produit maintenant **un plan A et un plan B**, chacun avec SON stop. Déjà vivant sur USDCHF.
> - **🛡️ STOPS PLUS JUSTES** : les cours disent « jamais collé au niveau, marge anti-mèche selon
>   l'UT et la volatilité, SL large plutôt que serré ». Une **marge proportionnelle à la volatilité**
>   est ajoutée au stop structurel. Et l'outil que les cours recommandent eux-mêmes est branché :
>   chaque stop touché sera classé **« bruit »** (le prix repartait dans notre sens) ou **« vraie
>   invalidation »**.
> - **🤖 L'IA ne parle plus dans le vide** : avis DeepSeek uniquement si score ≥ 75 ou 4 étoiles
>   (aujourd'hui : 25 appels inutiles → 0). Son message est restructuré et aéré.
> - **📩 Les deux messages d'un signal sont liés** : « 1/2 — l'essentiel » (avec les boutons) et
>   « 2/2 — le détail du même signal ». Et le détail dit **pourquoi les autres symboles n'ont rien**.
> - **📝 RUBRIQUE « MES REMARQUES »** : `/remarque` (ou le bouton du menu) enregistre ce que tu veux
>   me dire ; je les relis **chaque heure** et je corrige d'un coup. Honnêteté : ce réveil vit tant
>   que ma session est ouverte — sinon tes remarques s'accumulent sans se perdre.
> - **🖥️ 16 CHARTS avec l'EA** (au lieu de 11) : USTEC, US500, JP225, AUS200 et USDSGD ont enfin le
>   leur, doublons supprimés, profil Default sauvegardé. À savoir : ça n'ajoute pas de trading (le
>   chart maître pilotait déjà les 16) — ça ajoute un **secours** si le maître tombe.
> - **🔧 Sources** : TradingView passe de 11 à 16 instruments (tickers vérifiés un par un) ; le DXY
>   ne sera plus « périmé » à tort (l'âge se mesure à la clôture de la bougie, pas à son ouverture) ;
>   les bougies H1 se rattrapent et le M1 est enfin exporté ; et la veille des sources **répare
>   avant d'alerter** — comme tu l'as demandé.
> - **Tes 2 trades du jour étaient CONFORMES** (TP exactement 1R, entrée au plan, stop structurel,
>   biais respecté) mais de qualité moyenne (53/100 et 40/100) et **corrélés** (deux paris risk-on).
>   Ils sont redevenus positifs. Le vrai enseignement : la corrélation n'est pas encore surveillée.
> - **Pourquoi 9 symboles sur 16 n'ont rien** : le biais D1→H4 les met en veto (Jour en range = 5,
>   4h contraire = 4). Mesuré sur 3200 tours : le biais n'est exploitable que **44,7 %** du temps.
>   C'est fidèle aux cours (jamais contre le 4h) — mais maintenant c'est ÉCRIT dans tes signaux.

> **>>> 2026-07-20 (~15h10 UTC) : /sources RÉPARÉ · SIGNAUX EN 2 MESSAGES · LES 3 HORIZONS TRADENT · MAILS REFAITS · 5 NOUVEAUX GARDIENS.** (plan approuvé, déployé, EA recompilé 0 erreur, 299 + 76 tests verts)
> - **`/sources` était un BUG, pas un manque de données.** Toutes tes sources étaient vivantes (TC
>   16/16, TradingView, macro, news, IA) — la vue interrogeait le mauvais endroit dans la base et ne
>   trouvait jamais rien. Elle lit maintenant un relevé écrit par le cerveau à chaque cycle : état et
>   âge de chaque source, **plus le détail par symbole** (bougies H4/H1/M15, TC, TV). Bonus : un
>   bouton **🔄 Rafraîchir TC** qui demande à ton PC d'aller chercher Trading Central en moins de
>   10 min. Et **le DXY est réparé** : une seule paire figée suffisait à périmer tout l'indice.
> - **TC passe à CHAQUE HEURE** (ta demande) : tâche Windows en cadence horaire + veilleur relancé,
>   avec en plus le bouton Telegram et une alerte du VPS si TC dépasse 3 h en marché ouvert.
> - **Tes signaux arrivent maintenant en DEUX messages** : un **court** (actif, sens, entrée, stop,
>   TP1/TP2, R:R, score de qualité avec ses bandes, étoiles, horizon, biais) qui porte les boutons —
>   et un **détaillé, aéré, en sections** (le plan / les paliers / les confluences / le contexte / en
>   mesure), écrit pour être compris par n'importe qui sans être infantilisant.
> - **Pivots et TP corrigés** : les paliers sont désormais filtrés par rapport au **prix actuel** (un
>   TP1 déjà dépassé s'affichait et déclenchait un faux « TP1 atteint »), les prix ne sont plus
>   tronqués, les pivots sont **adaptés à l'horizon** (jour pour intraday/day, semaine pour le swing)
>   et le repère du PP des cours est affiché en info.
> - **LES TROIS HORIZONS TRADENT** (ta décision, cadrée par les cours qui enseignent M15/H1/H4) :
>   swing (H4), day trading (H1), intraday (M15). Chacun a son risque (plein / réduit / le plus
>   réduit), son plafond, et le verdict du gate le juge **séparément** — un flux qui mesure PF < 1
>   repasse en observation et tu es prévenu. **Déjà vivant** : 3 ordres BTCUSD sur les 3 flux, et une
>   position H1 remplie.
> - **⚠️ Bug attrapé et corrigé dans l'heure** : le nouveau plafond par horizon comptait les
>   *signaux suivis* au lieu des *positions remplies* → il a fait annuler tes 4 ordres à 09h34. Même
>   piège que la « chaise musicale » de dimanche. Corrigé (seules les positions comptent), test de
>   non-régression ajouté, ordres reposés.
> - **MAILS REFAITS DE ZÉRO** : tu recevais 2 à 8 mails/jour (le lundi 4, dont deux à la même
>   seconde), sans date ni identifiant → Gmail les affichait en désordre ; et des lignes HTML trop
>   longues étaient coupées par le serveur = les « trucs vilains ». Désormais **UN SEUL mail par
>   jour**, daté dans le sujet, en texte + HTML propres, avec le bilan semaine/mois en sections.
>   Le **drawdown de 116,9 %** (impossible) est corrigé : plus jamais de chiffre inventé.
> - **5 NOUVEAUX GARDIENS pour ton autonomie** (tu ne dépends plus de moi pour t'en apercevoir) :
>   fraîcheur des bougies et des flux (toutes les 10 min), vie du cerveau/bot/base (rien ne les
>   surveillait), **sauvegarde quotidienne de la base** (il n'y en avait AUCUNE), réconciliation
>   ordres ↔ signaux, veille des sources périmées — plus la rotation des journaux et l'alerte disque.
> - **MT5 profil « Default »** : il existait déjà et il est déjà actif (15 charts, 11 avec l'EA) —
>   rien à créer. Réparé : le chart ETHUSD appartenait à root et n'était plus sauvegardé.

> **>>> 2026-07-20 (~08h00 UTC) : DEUX FLUX ENFIN SÉPARÉS — TES signaux d'étude d'un côté, les trades d'OMNI de l'autre.** (plan approuvé, déployé, EA recompilé 0 erreur, 247+71 tests verts)
> Tu avais vu juste : jusqu'ici « ton signal » et « l'ordre d'OMNI » étaient le MÊME événement habillé
> autrement — d'où la phrase « l'ordre AUTO est déjà en place » qui t'a fait tiquer. C'est fini.
> - **📡 TES SIGNAUX D'ÉTUDE** : nouveau message, à toi. **Date et heure**, **étoiles toujours
>   visibles** (0 à 5 ; elles existaient mais n'étaient JAMAIS affichées sous 4 !), note sur 100,
>   nature de la zone en clair, entrée/SL/objectifs, **toutes les confluences qu'on mesure ensemble**
>   (OTE, semaine, EMA50, niveaux ronds, ADR, session/killzone, liquidité, premium-discount), le
>   **moteur qui l'a produit** et l'état des sources (TC, TradingView, macro, news). Plus AUCUN
>   discours d'exécution — juste une petite ligne « 🤖 OMNI a aussi un ordre sur cette zone » quand
>   c'est le cas, comme tu l'as demandé.
> - **✏️ MODIFIER & PRENDRE / ✋ PRENDRE TEL QUEL / 🚫 IGNORER** : tu peux saisir TON entrée, TON SL,
>   TON TP et TON risque avant d'envoyer (récapitulatif avant/après, annulable à tout moment). Le TP
>   libre a demandé une évolution de l'EA (avant il était forcé à 1R). **Rien ne t'attend jamais** :
>   ce n'est pas une confirmation, le moteur auto continue tout seul quoi que tu fasses.
> - **🎓 ET ÇA APPREND** : chaque décision (prise, modifiée, ignorée) est enregistrée ; un plan que tu
>   modifies devient une **variante mesurée** du signal, résolue comme les autres → tu verras dans
>   🧪 Modules si tes ajustements font mieux que le plan d'origine. Aucune règle promue sans n≥30.
> - **📋 RAPPEL « TES TRADES + TON COMPTE » chaque matin** (07h00, heure réglable depuis ⚙️, ou à la
>   demande avec **/trades**) : positions auto/manuelles avec gain-perte et durée, ordres en attente
>   avec leur origine, équité, solde, résultat du jour, risque engagé. L'EA exporte maintenant l'heure
>   d'ouverture, l'origine des ordres et une ligne de totaux cohérente.
> - **🧹 VIEUX CODE TRIÉ** (sans casser le repli) : 6 fonctions mortes supprimées ; le cron de la v1
>   qui tournait à vide ne bloque plus la mesure v2 ; **l'interrupteur LEGACY_OFF faisait semblant**
>   (il n'était lu qu'après le court-circuit) — il désarme vraiment la v1 maintenant ; et **un seul
>   résolveur fait foi** sur la mesure (le M1), l'autre ne peut plus écraser un résultat.
> - **📐 ET LA v1 RESTE MESURÉE**, comme tu l'as demandé : nouveau moteur **V1_CHoCH en shadow pur**
>   (CHoCH + prise de liquidité = ses deux edges mesurés) — jamais exécuté, verdict au gate, visible
>   dans 🧪 Modules. Il a déjà produit son premier setup.
> - Vérifs : EA recompilé **0 erreur** et rechargé (les 4 ordres ont survécu au redémarrage, mêmes
>   tickets) ; registre de signaux lu par le bot ✔ ; signal d'étude + rappel matinal envoyés en vrai.

> **>>> 2026-07-20 (~07h00 UTC) : TES SIGNAUX À ÉTUDIER — 3 bugs réels trouvés, corrigés, et les 4 plans actifs RENVOYÉS sur ton téléphone.** (plan approuvé, déployé, 218/218 tests verts)
> Tu avais raison de râler. Le canal Telegram marche (tu as vu le test), mais la chaîne d'annonce
> avait 3 vrais défauts :
> - **Bug 1 — un envoi raté était perdu À JAMAIS, en silence** : le cerveau marquait un signal
>   « annoncé » même quand Telegram refusait l'envoi (erreur avalée sans bruit). Et comme un signal
>   = une seule opportunité, il n'était jamais retenté. Les 4 plans actifs sont marqués « annoncés »
>   les 18-19/07, mais IMPOSSIBLE de prouver qu'ils t'ont été livrés — ton « rien reçu » colle avec
>   ce bug. **Corrigé** : l'annonce n'est consommée QUE si Telegram dit oui, sinon retry auto toutes
>   les 60 s, avec l'erreur écrite en clair dans le journal.
> - **Bug 2 — le bouton « ✋ Prendre CE plan » n'a jamais été branché** sur les signaux (la fonction
>   existait, jamais passée à l'envoi). **Branché** : chaque signal porte désormais son bouton.
> - **Bug 3 — le dédup de la base pouvait rendre un signal muet à vie** (zone reformée le même jour
>   = marquée « connue » sans jamais être envoyée). **Corrigé** : c'est le cycle de vie qui décide
>   du dédup Telegram, plus la base.
> - Et pour être clair : depuis le 19/07 00h49, AUCUNE nouvelle zone ne s'est armée → le silence
>   d'aujourd'hui était normal en soi. **Tu viens de recevoir les 4 plans actifs en RAPPEL (4/4
>   livrés, avec boutons)** — attention : leurs ordres AUTO sont déjà posés, le bouton = doubler en
>   manuel, seulement si tu le veux.
> - Vigilance notée (pas touché aujourd'hui) : la base garde des doublons de setups d'un jour à
>   l'autre (hygiène de mesure à nettoyer avant les verdicts du gate).

> **>>> 2026-07-20 (~06h45 UTC) : TES 3 QUESTIONS DU MATIN — réponses mesurées + le moteur RANGE enfin allumé.** (plan approuvé, déployé, E2E validé)
> - **« Pourquoi pas d'ordres sur les 16 ? »** Il y en a 4 (USDCAD, ETHUSD, USTEC, JP225 — vente/achat
>   limite), et c'est EXACTEMENT ce que la méthode commande : le cerveau évalue bien les 16 toutes les
>   5 min, mais 12 n'ont AUCUNE zone valide en ce moment (biais D1→H4 contre, zone déjà mitigée,
>   mauvais côté premium/discount, trop loin, pas de confirmation). Pas de zone valide = pas d'ordre.
>   C'est la patience du top-down des cours, pas une panne. Dès qu'une zone s'arme → ordre + signal.
> - **« Les zones ne seront jamais touchées ? »** La mesure dit NON : sur l'ancien flux (14 j, 568 fins
>   de vie), 88 % ont touché SL ou TP, et les entrées limites ont été remplies dans 57-72 % des cas.
>   Le nouveau moteur est trop jeune pour prouver (17 setups/48 h, 0 résolu) → on laisse la mesure
>   parler. (Honnêteté : la v1 archivée mesurait PF 0,84 sur ses 14 derniers jours — l'archiver était
>   le bon choix.)
> - **« Pourquoi je ne vois pas les deux moteurs dans /shadow ? »** Tu avais raison, double angle mort :
>   ① le moteur RANGE était OFF depuis toujours (interrupteur jamais activé sur le VPS) → il n'avait
>   JAMAIS écrit une ligne en base ; ② la vue 🧪 Modules cachait en silence un moteur sans données.
>   Corrigé des deux côtés : le RANGE mesure désormais en shadow pur (14 contrefactuels dès le premier
>   cycle, jamais exécutés, verdict au gate à n≥30) et la vue affiche TOUJOURS les 3 moteurs, avec la
>   mention « aucune donnée encore » si un procès n'a pas démarré. 29/29 tests bot verts, les 4 ordres
>   n'ont pas bougé pendant le déploiement.
> - Le texte « Pressing the power button… » dans ton message = réglages d'alimentation Windows collés
>   par accident. Et pour info : TOUT tourne sur le VPS — ton PC peut dormir/s'éteindre sans aucun impact.

> **>>> 2026-07-20 (~06h15 UTC) : TON AUTONOMIE — 🧪 tous les procès de mesure visibles + ⚙️ Réglages système dans Telegram + zones D1 en mesure.** (commit `48622fb`, déployé, E2E validés)
> Réponses à tes trois questions du matin, et le plan approuvé exécuté en entier :
> - **🧪 « Modules en mesure »** (bouton sous /shadow) : tu vois enfin CHAQUE procès en cours —
>   les moteurs (tendance / range / zones D1), les variantes de plan (TP 1R/2R/3R, entrée −0.35,
>   entrée marché, sorties aux pivots R/S, sorties Trading Central), les confluences (OTE, W1,
>   EMA50, niveau rond, ADR, bougie anormale) et les verdicts du gate avec les VRAIS seuils
>   (n≥30, PF≥1.0). Et l'honnêteté affichée : break-even/trailing/partiel = jamais fabriqués ;
>   l'A/B du veto order-flow = prévu, PAS encore câblé.
> - **⚙️ Réglages système** (menu principal, admin) : les INTERRUPTEURS (exécution, v1, pont,
>   arrêt d'urgence en tapant STOP) passent par le pont SIGNÉ ; les PLAFONDS (positions max,
>   risque total, risque manuel) s'appliquent à chaud au cerveau (bornés, tracés) ; les BRIEFS
>   (heures, voix, IA) se règlent en un bouton, sans redémarrage. Fini de payer l'assistant pour
>   régler une heure de brief. E2E prouvés : bascule LEGACY_OFF via pont OK, plafond modifié
>   depuis le bot appliqué par le cerveau au cycle suivant.
> - **📚 Ta question méthode (réponse cours)** : la cartographie aux clôtures H4 EST le top-down
>   enseigné (D1 = direction, H4 = zones, M15/order-flow = déclencheur) — le Multi-TF est là, en
>   trois étages. « Tracer partout » vers le bas = scalp (condamné 3× par la mesure) ; vers le
>   HAUT = légitime → les **zones D1 tournent désormais en MESURE SHADOW** (jamais exécutées,
>   verdict au gate à n≥30, visibles dans 🧪 Modules).
> - **Réparé au passage** : AUD + NZD étaient aveugles depuis dimanche 20h (trou d'historique H4
>   du terminal) → réparés, 16/16 instruments sains. Et 5 ordres tiennent toujours en place.

> **>>> 2026-07-19 (~23h50 UTC) : LES ORDRES TIENNENT ENFIN EN PLACE — 5 ordres posés, immobiles.** (commit `0f09eb1`)
> Trois causes successives, toutes trouvées PARCE QUE chaque annulation est maintenant signée :
> ① le garde-fou de simultanéité jouait aux **chaises musicales** (il annulait des ordres déjà posés
> pour en laisser passer d'autres, en boucle) → un ordre posé garde sa chaise désormais ;
> ② TA logique appliquée : **un ordre en attente ne risque rien** → les caps ne comptent plus que les
> positions REMPLIES, et les ordres se posent sur TOUTES les zones valides ;
> ③ mon optimisation « ne réécrire le feed que s'il change » a fait vieillir le battement de
> fraîcheur → l'EA a cru le feed mort (limite 15 min) et a tout annulé à 23h07 — corrigé (battement
> rafraîchi toutes les 4 min). Erreur de ma main, avouée et réparée dans l'heure.
> **État : BTC, ETH, USTEC, JP225, USDCAD — 5 ordres limite posés dans leurs zones, stables.**
> **Décisions consignées** : on GARDE l'EA OMNI actuel (pas de refonte séparée) ; prochains signaux
> 📡 = quand une NOUVELLE zone s'armera (clôtures H4 : 00h/04h/08h UTC…), pas de doublons.

> **>>> 2026-07-19 (~22h25 UTC) : V1 ARCHIVÉE ✔ · V2 VALIDÉE MARCHÉ OUVERT ✔ · le « désordre des ordres » est mort — c'était le WATCHDOG.**
> **La cause du désordre** (ordres BTC/ETH qui valsaient sans cesse) : la sonde de vie
> (`shadow_liveness` + `mt5_watchdog`) mesurait le pouls de MT5 sur… le journal de la **v1**. La v1
> devenue silencieuse, elle croyait le terminal mort et le **redémarrait toutes les 20-30 min**
> (rafales INIT 15:13 / 21:01 / 21:25) — chaque redémarrage faisait annuler/re-poser tous les ordres.
> **Correctifs (déployés, validés en live)** :
> ① sondes re-branchées sur le **pouls v2** (`ACCT.txt`, battu toutes les ~15 s) — plus un seul
> redémarrage intempestif depuis ; le journal v1 reste en simple INFO ;
> ② **amortisseur EA** : vie minimale 120 s par ordre, annulation « molle » seulement après 2 constats
> espacés de 20 s, `OrderModify` (déplacement) au lieu d'annuler+re-poser quand le plan dérive (ATR),
> backoff 60 s après échec de pose, et **chaque annulation est désormais journalisée avec sa raison**
> (`ZONE_CANCEL_<POURQUOI>`) — plus jamais de mystère ;
> ③ **feed idempotent** : le cerveau ne réécrit le fichier POI que si le PLAN change vraiment (les
> champs volatils n'existent plus comme source de bruit). Tests : 214/214.
> **Validation marché ouvert (22:01-22:17)** : ordres stables (BTC + ETH + **JP225 posé à la
> réouverture** — la v2 trade), `zpending=3`, aucune rafale INIT, liveness OK ; seules annulations =
> `BLOCK_CLUSTER` à la réouverture (garde-fou de simultanéité qui fait le tri — voulu et sain).
> **V1 ARCHIVÉE** : `LEGACY_OFF` actif (observation pure : les signaux v1 restent JOURNALISÉS pour la
> mesure, zéro ordre), **0 trade legacy depuis 21:33**, et TU as fermé les 10 dernières positions
> héritées (compte : 0 position, risque engagé 1,8 %).
> **Sources** : TC 16/16 frais (20:56) · TV 14 min · macro 11 min · news 2 min · DXY 4 min — ⚠️ un
> ré-essai TC local a raté à 21:49 (rc=2), à surveiller au prochain créneau.
> Inclus aussi dans ce commit : score de qualité **/100** + **format court** des signaux (ta demande),
> plafond d'exposition **10 %** (à réduire progressivement), baisse `RiskPercentMax` 20→10 (Codex).

> **>>> 2026-07-19 (~11h30 UTC) : prise d'un signal étudié en LIMITE **ou** STOP (auto) + ALERTE : le legacy étouffe le moteur (risque 5,53 % > plafond 4 %).** (commit `1efac6a`, déployé)
> - **Limite/stop auto** : sur « ✋ Prendre CE plan », l'EA choisit le type selon le prix — repli
>   pas encore fait → **STOP de cassure** ; prix au-delà de l'entrée → **LIMITE de repli** — et le
>   verdict dit lequel a été posé. (La conversion silencieuse reste interdite au moteur AUTO :
>   ici c'est un choix HUMAIN sur un plan étudié, double-confirmé.)
> - **⚠️ FAIT VÉRIFIÉ** : les 2 ordres limite crypto du moteur ont été **ANNULÉS par le garde-fou
>   d'exposition** — `acct_risk = 5,53 %` (risque cumulé des 16 positions héritées) > plafond
>   `ZoneMaxAggregateRiskPct = 4 %`. Tant que ça dure : AUCUNE nouvelle entrée (auto OU manuelle),
>   y compris à la réouverture de ce soir. **Décision à toi (3 options)** : ① fermer une partie du
>   legacy depuis 🎮 (recommandé — il faut libérer ~1,6 point de risque) ; ② monter le plafond ;
>   ③ passer `ZoneIncludeAllAccountExposure=false` (le moteur zone ignore le legacy — mais plus
>   personne ne cape le risque TOTAL du compte). Rien ne sera fait sans toi.

> **>>> 2026-07-19 (~11h25 UTC) : « ✋ PRENDRE CE PLAN » — un signal étudié se prend en UN bouton (ordre limite exact), et ✏️ SL/TP modifiable.** (commit `ebe0c4e`, déployé)
> - Chaque message **📡 SIGNAL** porte désormais le bouton **« ✋ Prendre CE plan (ordre limite) »** :
>   tu choisis le risque (un quart / un demi / un pourcent), et l'ordre LIMITE part à l'ENTRÉE EXACTE
>   du plan avec son SL et le TP fixe 1R — fidèle à la méthode (le prix vient te chercher, pas
>   d'entrée marché approximative). L'EA refuse net si le prix a déjà dépassé l'entrée (« plan
>   dépassé »). Mêmes protections que tout le pont (signature, démo, garde-fous, plafond manuel).
> - **✏️ Modifier SL/TP** d'une position depuis 🎮 /trading (zéro = garder la valeur), double
>   confirmation, péremption cinq minutes.
> - **Trouvaille du test réel** : la commande a traversé toute la chaîne et s'est fait refuser par
>   `BLOCK_ACCOUNT_EXPOSURE` — les garde-fous s'appliquent bien au manuel, ET tes **seize positions
>   héritées saturent le plafond de risque du compte (quatre pourcents)**. Tant qu'elles sont là,
>   les NOUVELLES entrées (manuelles comme automatiques) seront refusées par l'EA. **Décision à
>   toi** : fermer du legacy depuis 🎮 (boutons ❌) pour libérer la place — ou assumer de garder
>   ces positions et le blocage des nouvelles entrées.

> **>>> 2026-07-19 (~11h15 UTC) : TELEGRAM NIVEAU 2 — trading manuel pour toi + ton oncle, /shadow compréhensible, briefs auto, le tout passé en revue adversariale et durci.** (commits `0b53ce0` → `726b559`, déployé, 25/25 tests conteneur)
>
> **🎮 TRADING MANUEL depuis Telegram (la grande nouveauté)** — toi ET ton oncle (rôle trader) :
> voir les positions RÉELLES avec tickets (étiquetées 🤖 auto / ✋ manuel / 🕰 ancien — les seize
> positions héritées sont enfin visibles), fermer, annuler, modifier, prendre une position (SL
> OBLIGATOIRE, risque ≤ un pourcent, TP fixe 1R auto). Double confirmation partout, boutons périmés
> en cinq minutes. **Le moteur automatique n'est pas touché : il continue d'exécuter seul** — la
> confirmation ne concerne que VOS actions manuelles, comme demandé.
> **Sécurité du pont** (revue adversariale : 31 agents, 3 dimensions, findings vérifiés un à un puis
> corrigés) : commande signée SHA-256 + horodatée (périmée en vingt-cinq secondes, retirée par le
> bot au timeout → aucune exécution tardive possible), anti-rejeu persistant, VERROU DÉMO DUR côté
> EA, garde-fous compte appliqués AUSSI aux ouvertures manuelles (perte du jour, halt, série, DD,
> exposition) + plafond de cinq positions manuelles, kill-switch CLOSE_ALL ferme aussi le manuel,
> volume MT5 monté en LECTURE SEULE (vérifié) sauf le sous-dossier de commande — le bot ne peut ni
> s'auto-activer ni toucher aux feeds du moteur. EA recompilé (zéro erreur), testé bout en bout.
>
> **🌑 /shadow enfin compréhensible** : chaque ligne expliquée en français simple (une « idée de
> trade », le R = ta mise de risque, annulée = le prix n'est jamais venu, écartée = qu'on refuse de
> mesurer malhonnêtement) + bouton « 🧠 Explique-moi ce rapport » commenté par l'IA.
> **🎙️ Briefs vocaux AUTOMATIQUES** : sept heures, treize heures, vingt heures (heure Bénin,
> configurable), envoyés à tes deux comptes + ton oncle, anti-doublon persistant.
> **🧠 IA moins aveugle** : le compte EN DIRECT (ACCT.txt) fait foi dans son contexte (fini le
> « flux en retard de dix-huit heures ») et elle sait répondre juste sur la gestion (« break-even ?
> jamais sur le chemin zone — mesuré perdant, TP fixe 1R »).
>
> **À toi de jouer** : `/trading` (le menu 🎮), `/shadow`, `/vocal` — et le brief de treize heures
> arrive tout seul.

> **>>> 2026-07-19 (~10h10 UTC) : BRIEF VOCAL v2 façon ROMÉO — voix haut de gamme + actualité + agenda éco + compte, toujours zéro chiffre.** (commit `e5d8279`, déployé, 25/25 tests conteneur)
> - **Voix** : `fr-FR-VivienneMultilingualNeural` (dernière génération, féminine, plus naturelle que
>   Denise — et meilleure que le Google-TTS de ROMÉO). Échantillon MP3 validé dans le conteneur.
> - **Le brief raconte maintenant bien plus** (inspiration ROMÉO « pourquoi c'est important / ce que
>   ça change pour toi », sans copier) : état système ET compte (une phrase qualitative lue depuis
>   `ACCT.txt`), ordres/trades en cours, **agenda économique des prochaines quarante-huit heures**
>   (devises en français, jours en toutes lettres, lien avec le kill-switch news), **un fait
>   d'actualité** des titres capturés en base (traduit et relié au trading), une leçon de la méthode
>   qui varie chaque jour, et l'ancrage honnête en conclusion.
> - **Plomberie** : pont MT5 monté EN LECTURE SEULE dans le conteneur du bot (`mt5common:ro`) —
>   le bot voit NEWS_CAL.csv et ACCT.txt sans pouvoir rien toucher ; nouveaux parseurs purs
>   (`bot/market_context.py`) testés ; titres via la table `fh_news`. Garde anti-chiffres intacte :
>   si l'IA laisse fuiter un seul chiffre, le repli template (lui-même enrichi agenda+compte) part
>   à la place. Vérifié en prod : onze événements éco vus sur les prochaines quarante-huit heures.
> - Re-teste `/vocal` : tu devrais entendre la différence — et apprendre des choses.

> **>>> 2026-07-19 (~09h55 UTC) : TP TECHNIQUES (R1/R2/R3 · S1/S2/S3) + silence des fausses alertes week-end.** (commit `99a27ca`, déployé, cerveau redémarré 09:51)
> - **TP corrigés** (ta demande) : les objectifs des messages sont maintenant PUREMENT techniques —
>   achat → TP1=R1, TP2=R2, TP3=R3 ; vente → TP1=S1, TP2=S2, TP3=S3 (niveaux déjà dépassés exclus,
>   PP retiré des objectifs). Fini le TP3 collé à R1. Le **ratio R reste affiché comme simple info**
>   de contrôle sur chaque niveau, comme demandé. L'alerte « TP1 franchi » suit désormais R1/S1.
> - **Ancrage honnête** : le TP de l'ORDRE exécuté reste **FIX 1R** (règle mesurée de la charte) et
>   il est maintenant TOUJOURS affiché à part dans le message (« TP de l'ordre exécuté : … (1R fixe) »).
>   Bonus mesure : les variantes shadow `context_target1..3` mesurent désormais R1/R2/R3 → l'écart
>   « 1R fixe vs sorties pivots » sera bientôt CHIFFRÉ ; si les pivots battent le 1R, on le verra
>   noir sur blanc et la décision t'appartiendra.
> - **Alerte de 05:07 expliquée** : maintenance/déconnexion Exness pendant la fermeture hebdo →
>   le résolveur horaire ne peut pas s'autoriser (-6). Zéro impact (marché fermé, rattrapage
>   automatique). Le wrapper saute maintenant EN SILENCE pendant la fermeture (ven 21:00 → dim
>   22:00 UTC) et reste bloquant + alertant hors fermeture. Run de validation complet OK à 09:48.
> - **Rappel du jour : 19/07 = DIMANCHE.** La réouverture FX/métaux/indices, c'est CE SOIR 22:00 UTC —
>   tout est déjà armé et corrigé pour l'accueillir (gel du lundi réparé, TP techniques en place).

> **>>> 2026-07-19 (~04h55 UTC) : TELEGRAM REFONDU ET DÉPLOYÉ — voix féminine, brief raconté sans chiffres, shadow complet, IA qui connaît OMNI.**
> Sur demande utilisateur (« va plus profond avec telegram ») — commit `c20a210`, déployé VPS,
> **20/20 tests passés DANS le conteneur** (aiogram réel), bot en polling :
> - **🎙️ Brief vocal** : voix **féminine** (fr-FR-DeniseNeural) ; fini le tableau de bord lu à voix
>   haute — un texte raconté, informatif, **zéro chiffre garanti** (rédigé par DeepSeek avec garde
>   stricte anti-chiffres ; repli template qualitatif « aucun/quelques/plusieurs » si l'IA fuite un
>   chiffre ou est down). Les chiffres exacts restent dans /shadow.
> - **🌑 /shadow COMPLET** (l'ancien résumé était incomplet) : tous les statuts visibles — attente de
>   prix, en observation, TP/SL/expirés + somme R, **jamais remplis (annulés)** et **ambigus exclus**
>   (les catégories qu'on cachait), fills, résolutions 24 h + dernière, avis IA, PF legacy.
> - **🧠 IA intégrée** : la branche bot-ai-context est absorbée (conflit trading.py réconcilié à la
>   main) — l'IA du chat porte l'identité OMNI (méthode zones, charte ancrage honnête, 16 instruments,
>   démo armée, limite-only) et voit l'**état live** (24 h, moteur zone, garde-fous, fraîcheur flux,
>   verdict sizing) **à chaque message** (cache 45 s, timeout 5 s, jamais bloquant).
> - **☰ Menus** : + « Bilan Shadow » et « Santé des sources » au menu principal.
> À toi de tester : `/vocal` (la voix), `/shadow` (le rapport), et pose une question au chat — l'IA
> doit répondre en connaissant ton système, pas comme un chatbot externe.
> `ZONE_LIVE.txt` passé à **1** (annoté). Réaction en 21 s : l'EA a posé **2 BUY LIMIT crypto** —
> BTCUSDm 0.05 lot @ 64221.25 (SL 63670.90 / TP 64771.60) et ETHUSDm 1.49 @ 1835.57 (SL 1815.45 /
> TP 1855.70), `zpending=2`, risque engagé 0.575 % (~0.29 %/trade : fail-safe IA défensif actif).
> FX/métaux/indices s'armeront SEULS à la réouverture (dim 22:00 UTC) — même interrupteur, rien
> d'autre à faire. Compte démo 436506275, `AllowDemoOnly=true` intact, TP FIX 1R, limite only.
> **Ordres STOP « au cas où »** : le travail EXISTE et est complet — EA `BuyStop/SellStop` câblés
> (OmniZoneExec.mqh:723/729), `order_kind` limit/stop calculé côté cerveau (zone_registry.py:275),
> variante stop simulée par le résolveur shadow. Verrouillé par `ZoneLimitOrdersOnly=true` (méthode
> des cours + mesure : pas de conversion d'une zone dépassée en breakout). Une ligne de .set à
> basculer si un jour la mesure le justifie.

> **>>> 2026-07-19 (~04h45) : AUDIT ADVERSARIAL COMPLET + 3 bugs graves CORRIGÉS ET DÉPLOYÉS — la reprise de la « pause sûre » Codex (ci-dessous) est exécutée.**
>
> **Méthode** : 6 enquêteurs parallèles (diff, fidélité aux cours, EA MQL5, infra VPS, formations,
> hygiène git) + vérification adversariale de chaque finding (88 agents, ~3.2M tokens, vague de
> vérification coupée par la limite de dépense → les findings non contre-vérifiés ont été re-vérifiés
> À LA MAIN avant toute action).
>
> **✅ CORRIGÉ + TESTÉ + DÉPLOYÉ (commits `340667f` + `8dba97f`, poussés sur origin) :**
> 1. **Mesure non déterministe** (vérifié 3/3, reproduit) : un trade rempli sans touche TP/SL était
>    finalisé EXPIRED au prix de L'HEURE DU CRON (+0.2R aujourd'hui, +1R ou −1R demain, figé à jamais).
>    → Il court désormais jusqu'à SL/TP/horizon. Résolveur corrigé déployé, run validé (13 setups OK).
> 2. **Gel du lundi** (reproduit par test) : la D1 de vendredi avait 48-72 h d'« âge » lundi (limite
>    24 h 15) → les 14 instruments non-crypto STALE TOUT le lundi + **clôture en masse des signaux
>    vivants** 30 min après l'ouverture. → Âge en TEMPS-MARCHÉ (fermeture ven 21:00→dim 22:00 UTC
>    soustraite, crypto inchangé) + barres absentes n'invalident plus les suivis.
> 3. **Branche jamais poussée** (CRITIQUE 3/3) : réfutation + refonte n'existaient QUE sur ce disque.
>    → `origin/omni-refutation-fixes` créée, 3 commits poussés. Plus rien à perdre.
> 4. **Honnêteté charte** : CLAUDE.md dit maintenant que mit≤1 et −0.70 ATR sont des choix MESURÉS
>    (cours : mit=0, OTE/proximal) et que l'order flow crypto est un VETO en observation (pas une
>    « confirmation » ; veto OFF par défaut, règle d'or). Commentaires fictifs « sweep (mesuré
>    porteur) » / « combo mesuré PF≥1.25 » requalifiés (sweep JAMAIS loggé ; 1.25 = seuil d'adoption,
>    pas un résultat). Notification TP1 neutre (plus de conseil partiel/BE, mesurés perdants).
>
> **✅ REPRISE POST-PAUSE CODEX EXÉCUTÉE** : `/opt/orderflow` déployé (3 fichiers) + image reconstruite,
> les DEUX conteneurs recréés 03:23 **healthy** (code vérifié dans le conteneur), `/opt/mt5-monitor`
> résolveur corrigé déployé, cron shadow horaire ACTIF (runs 03:07 + manuel OK), `ZONE_LIVE=0` intact,
> 13 setups = 6 PENDING_FILL + 7 PENDING_MORE_BARS (rien de final — week-end, aucun verdict à rendre).
> Tests : **200/200 orderflow + 11/11 résolveur**. Le travail Codex est vérifié RÉEL (rien de fictif) ;
> son bot Telegram (voix) reste à committer.
>
> **⏳ RESTE À FAIRE :** digest Gmail `digest_shadow.sh` rend toute erreur SQL comme un « 0 »
> (indistinguable d'une période vide — MAJOR 2/3) ; setups AMBIGUOUS invisibles du rapport ; cron
> `mt5-omni-reports` écrit mais PAS déployé ; double nom TC_TARGET_CONTAINER/MT5_CONTAINER ; garde-fou
> fuseau (Exness=UTC+0 constaté une fois, jamais re-vérifié en machine) ; purge des archives horaires
> (disque 79 %). **Consolidation git** (rien de perdu, tout sur origin) : merger bot-ai-context (zéro
> conflit vérifié) → 7outils-cool (branche ORPHELINE, 655 lignes, PR #2) → fix-notify-resilience
> (garder le repli ≠200 + ses tests) → ultracode (réconcilier gate/latches/test_ultracode_fixes.py) ;
> puis atterrir sur main (coquille vide au commit initial) ; ne JAMAIS merger le `.ex5` (recompiler).
>
> **🔴 DÉCISIONS À TOI (rien déployé sans toi, la mesure gouverne) :**
> - **Cluster cap** : code = 4 pos/4R, charte = ~2 pos/2R — aucune décision documentée pour 4.
> - **Validité des ordres** : feed EA = 48 h, annonces + mesure = 96 h (H4)/336 h (D1) → l'EA peut
>   annuler un ordre que la mesure continue de compter (exécution ≠ mesure). À trancher.
> - **Veto order-flow crypto** : ON seulement si la mesure (contrefactuel `of_counterfactual` en place)
>   prouve son apport.
> - **« Analyses de patrimoine »** (151 vidéos, le plus gros dossier) : seul cours JAMAIS transcrit —
>   hors périmètre trading à confirmer, ou lancer la transcription.
> - Sinon, côté formations : TOUS les cours de trading sont transcrits + extraits (SMC 64/64, ICT 10/10,
>   risque 3/3, stratégie 3/3, indices 38/38, DTP + ALTI + supports COOL). Tu es réellement « presque » —
>   il ne manque que l'hors-trading.

> **>>> PAUSE SÛRE — 2026-07-19, limite hebdomadaire signalée par l'utilisateur.**
> Aucun déploiement ni redémarrage VPS n'a été lancé pendant cette reprise : `ZONE_LIVE=0`
> reste la condition observée et les 13 setups existants restent intacts dans PostgreSQL.
> Le correctif local ajoute la résolution séparée des plans OMNI 1R/2R/3R, entrée profonde,
> entrée marché au vrai prix capturé, objectifs contextuels et niveaux TC uniquement frais/cohérents.
> Il sépare résultat final, valeur ouverte en R, MFE et MAE. DeepSeek renvoie désormais un JSON
> persistable (verdict, note, confiance, poids Shadow) ; donnée périmée, contradiction ou garde active
> plafonne obligatoirement sa proposition à `x1.00`, sans aucun effet sur l'exécution.
> Vérifications terminées avant pause : **195 tests orderflow OK**, **8 tests résolveur OK**,
> **8 profils `.set` / 155 entrées / 0 échec**, compilation Python OK, scripts Bash validés sur le VPS,
> compilation MQL5 antérieure **0 erreur / 0 avertissement**. Le VPS utilise encore l'ancienne image :
> **ne pas interpréter les 13 lignes comme des résultats avant la reprise**.
> Reprise exacte : contrôler le SQL des nouvelles vues sur PostgreSQL, déployer `/opt/orderflow` et
> `/opt/mt5-monitor`, reconstruire les deux conteneurs avec healthchecks, garder `ZONE_LIVE=0`, lancer
> `omni_setups_resolve.sh`, analyser les 13 setups, puis seulement rendre un verdict sur la journée.

> **>>> 2026-07-19 (~03h) : reprise + vérification totale — le système zone VIT, mais la mesure ne compte RIEN.**
> Vérifié sur pièces cette nuit (SSH VPS + Postgres + feeds + tests) : cerveau `omni-strategy` OK
> (redémarré 00:54, 16 symboles, Postgres connecté), **boucle Python→EA→Python OK** (feeds BIAS/POI/OF
> frais 01:42, l'EA répond via `ACCT.txt`), compte démo 436506275 **plat et propre** (équité 10 000,19 $,
> 0 position zone, 0 risque), bot Telegram vivant, **tests 190+4 verts**. Codex travaille en parallèle
> (~712 lignes non commitées, EA recompilé 02:31) — ses fichiers n'ont pas été touchés.
> **⚠ LE point rouge** : la chaîne de mesure zone ne résout RIEN sur le VPS — `omni_setups` = 13 setups,
> **0 résolu** ; cron `/etc/cron.d/mt5-shadow-audit` **commenté** ; `omni_setups_resolve` **non déployé** ;
> digest 21h jamais tourné. Tant que ce n'est pas branché, la refonte zone n'accumule **aucune mesure**
> (la brèche B11 « mesure fantôme » est rouverte en pratique). **Chantier n°1.**
> Détail : **§10 de `ETAT_CONSOLIDE_SESSIONS.md`**. Audit adversarial 6 dimensions en cours →
> conclusions ajoutées ici dès qu'elles tombent.

> **>>> 2026-07-16 : 4 sessions Claude paralleles consolidees en une seule.** Voir
> **`ETAT_CONSOLIDE_SESSIONS.md`** (racine) : etat consolide S1-S4, ou chaque session s'est arretee,
> ce qui est prouve/mort/ouvert, contradictions non lissees, 5 prochaines actions. Session a continuer
> = celle-ci ; S1-S4 sont desormais jetables. Ce PATCH_PLAN reste le journal maitre du chantier OMNI.
>
> **>>> 2026-07-16 (suite) : 12 contradictions TRANCHÉES par recalcul base (866 signaux resolus).**
> Voir **§9** de `ETAT_CONSOLIDE_SESSIONS.md`. Verdicts cles : (C4) plans **C>B>A**, entree marche = pire ;
> (C5) fvg_mit=1 **pas un poison**, pepite **FVG near=Y & mit≤1 PF 1.65 hors 09/07** ; (C6) **SCALP confirme
> perdant** (PF 0.789 hors 09/07), sa rehab etait le confondeur ; (C7) **retirer les 2 esperances +31 %/+35 $**,
> demo reel = **-141 $/20 trades** ; (C8) **seuils unifies E3** : PF≥1.25 & avg≥+0.10R & t-jour≥2 & DD≤14R ;
> signal fort = **TC ALIGNED robuste** (PF 1.27 hors 09/07) = deja la porte v2.16. Config live confirmee :
> `risk 2 %/cap 8 %, mtf_mode=0, AICutLosers=true` (→ recommande **false**, coupes IA mesurees -188 $).
> **Rien deploye : on laisse les compteurs se remplir.**
>
> **>>> 2026-07-16 : analyse des 28 formations trading de l'utilisateur (workflow 40 agents, 5.66M tokens).**
> Livrables dans `formations/` : **`LA_METHODE_FORMATIONS.md`** (manuel pedagogique, 8 sections, chaque concept
> SMC/ICT/Ichimoku/risque/psycho explique avec exemples) + **`PLAN_APPLICATION_OMNI.md`** (ancrage honnete :
> ce que les cours CONFIRMENT de nos edges, ce qui MANQUE et vaut un test, ce que nos mesures CONTREDISENT).
> Verdict : les formations **ne creent aucun edge nouveau** mais **confirment notre veto biais H4** (=edge #1) et
> **contredisent ce qu'elles vendent le plus** (OTE seul, scalp, gros R:R, trailing/partiel, news-sizing, grid,
> pyramidalisation, booster le risque sur conviction). 5 tests shadow prioritaires definis (FVG near hors-SCALP,
> garde-fous de compte, MEAN-REVERSION, qualite displacement CHoCH H4, entree -0.70 ATR). Dossier FINANCE mis
> de cote (incomplet, docs a venir ~16h37) -> tache #4.
>
> **>>> 2026-07-16 : supports ECRITS Alti analyses (workflow 18 agents) -> `formations/ALTI_SUPPORTS_SYNTHESE.md`.**
> Extraction PDF (texte) + Excel (formules) + PPTX + 18 images plan d'action. Verdict honnete : **~90 % redondant**
> avec les videos deja synthetisees ; le vrai apport est **OPERATIONNEL** : la formule de sizing exacte
> `Lots = ROUNDDOWN((Capital x %Risque)/(ValeurPoint x Stop_pts), 0)` (+ invariant : perte au SL = exactement le
> %risque) et **3 circuit-breakers chiffres qui alimentent DIRECTEMENT le Test 2 (garde-fous de compte)** :
> stop journalier **-2 %**, arret **3 pertes consecutives**, objectif **+1 %/jour** (anti-overtrading) -- memes
> valeurs exactes que nos seuils. 2 bugs detectes dans les Excel (a ne pas importer), et 2 pieges flagues :
> "1 %/jour -> +1103 %/an" (marketing, 0 DD/0 cout) et "sortie en 2X/partiels" (contredit FIX 1R). Calculatrice
> BMP + PPTX FICHE ANALYSE = quasi vides (VBA/images). Rien deploye.
>
> **>>> 2026-07-16 (action user) : AICutLosers = false EN LIVE sur les 11 charts.** Methode SSH .chr :
> `docker stop` conteneur MT5 -> flip `AICutLosers=true->false` dans les 11 `Default/chart*.chr` (UTF-16LE,
> backup `/tmp/chr_default_backup_20260716.tgz`) -> `docker start`. Reboot propre verifie : **11/11 INIT_OK
> en ~15s, AutoTrading ON** (`login=436506275 Exness-MT5Trial9 mode=DEMO bal=9846.09 -> ORDRES AUTORISES`),
> tv_gate=ON, exec_gate=EDGE_ONLY intacts, 11/11 charts `AICutLosers=false` post-boot. Positions restees
> ouvertes chez le broker pendant le restart. Raison : coupes IA mesurees **-188$/11 trades** (§9/C7).
> **Mesure en cours** : avec cuts OFF, les trades courent au SL/TP naturel -> on compare periode-avec-cuts
> (<=15/07) vs sans (>=16/07).
>
> **>>> 2026-07-16 (suite) : log-only `AI_WOULD_CUT` COMPILE + CHARGE en live.** Diff local vs conteneur v2.16
> = **uniquement mes 2 edits** (verifie, aucune regression) -> source poussee dans le conteneur (backup
> `/tmp/EA_OMNI_container_v216.mq5.bak`, chown 911:911). **Compile HEADLESS reussi** (le doc disait « casse »,
> c'est FAUX ici) : `docker exec -u abc ... DISPLAY=:1 wine MetaEditor64.exe /compile:MQL5\Experts\EA_OMNI.mq5`
> -> **0 errors, 0 warnings**, .ex5 regenere (158220o, 09:03). Restart terminal pour charger : **11/11 INIT_OK
> 09:04, ORDRES AUTORISES (AutoTrading ON), exec_gate=EDGE_ONLY + tv_gate=ON intacts**. Desormais : quand l'IA
> AURAIT coupe (perte>0.5R + regime dangereux), elle logge `AI_WOULD_CUT` **sans fermer** -> le trade court au
> SL/TP naturel = contrefactuel propre mesure en live. **Nouvelle capacite confirmee : compile headless OK**
> (plus besoin de MetaEditor GUI/VNC pour recompiler).

> **ETAT COURANT - 2026-07-06 fin de nuit** (bloc de navigation, mis a jour a chaque passe; le detail
> est dans les addenda chronologiques ci-dessous)
>
> - **Shadow semaine 2 ACTIF**: EA_OMNI **2.12** (19 champs de mesure + 3 plans d'entree theoriques
>   A/B/C par signal + memoire des zones), 10/10 charts (8 majors H1 + BTCUSDm + XAGUSDm), `diag=Y`,
>   demo 436506275 Exness-MT5Trial9. **29 vues d'analyse** dont `v_shadow_kpi_by_entry_plan`
>   (marche vs limit -0.35 ATR vs limit -0.70 ATR, fill simule anti-lookahead par le resolveur v2).
>   Digest Gmail quotidien avec section SMC/whiplash. Pipeline TC v2 en prod (multi-horizons,
>   couverture 210 instruments); tache Windows MT5_TC_Refresh /4h.
> - **Banc backtest local repare et etendu**: le terminal EXNESS n'existe plus -> chaine repointee
>   sur le terminal generique + compte force [Common]; `run_smc_suite.ps1` = mesure de masse des
>   flags (10 paires x 5 ans, en cours) + `tools/analyze_smc_bt.py` (tables d'esperance par flag).
> - **Verdict semaine 1** (310 signaux resolus OHLC): PF 0.8004, -33.9R, whiplash 21.9%, DD theorique
>   41 pts -> **NO-GO micro-execution**. Contextes positifs a confirmer: BTC/XAU/JPY, TC_ALIGNED,
>   MEAN-REVERSION, London/Asia, IA ACCEPTE. Section "Resolution OHLC des signaux shadow - 2026-07-05".
> - **Mesure automatisee**: cron horaire :07 = archive TC -> seed -> resolution -> rapport
>   (`/opt/mt5-monitor/shadow_eval/OMNI_SHADOW_AUDIT_latest.md`); 23 vues `v_shadow_*`;
>   Adminer sur 127.0.0.1:18080 (tunnel `ssh -L 18080:127.0.0.1:18080 vps-mt5`).
> - **TC**: fetch local residentiel uniquement (headful `TC_HEADLESS=0`); cron VPS desactive
>   (Cloudflare); scripts proxy-ready via `TC_PROXY_*`; archives en base `tc_signal_snapshots`.
> - **Pieges connus**: charts fermes (manuellement ou par update MT5) = shadow mort sans alerte ->
>   garde `shadow_liveness` cron */20min + procedure de recuperation des .chr dans l'addendum
>   "Instrumentation semaine 2"; apres `docker cp` -> `chown abc:abc`; fichier frais != publication
>   TC fraiche; seuls `SAFE_DEMO` et `VPS_FREQ_H1` sont shadow-locked (`MICRO_DEMO` est prepare
>   mais arme: ne le charger que sur GO explicite).
> - **Audit croise complet**: `reports/AUDIT_TOTAL_20260705.md` (checklist, SMC, maths, proxy/VPN).
>
> **MODE CROISIERE (semaine 2 autonome, controle sante 06/07 08:50 UTC — tout vert)** :
> conteneurs restart=unless-stopped (survivent aux reboots, les 10 EA rechargent depuis le profil
> — prouve 2x) ; boucle horaire seed/resolve/rapport auto-cicatrisante ; liveness */20min ->
> Telegram si le shadow meurt ; digests quotidiens+hebdo OK ; TC local 5 creneaux/j (PC allume ;
> PC eteint = TC_STALE fail-soft, rien ne casse). SEULE VIGILANCE HUMAINE : les alertes Telegram —
> un `shadow_liveness CRIT` = charts fermes/terminal mort -> rouvrir ou relancer Claude (procedure
> de recuperation des .chr dans l'addendum "Instrumentation semaine 2"). Recolte attendue en fin
> de semaine : verdicts live sur les contextes S1 (BTC/XAU/JPY, TC_ALIGNED, MeanRev, London),
> SCALP-H1, whiplash, fvg_mit, TREND-Overlap, htf_bias + comparaison A/B/C a n~150+/plan +
> TC_OK attendu >80% (critere checklist). NE PAS charger EA_OMNI_MICRO_DEMO_H1.set sans GO.
>
> **RATTRAPAGE TC PC ETEINT/VEILLE (06/07 ~15:45, demande utilisateur)** — 3 couches, testees :
> 1. `StartWhenAvailable` de MT5_TC_Refresh rejoue le creneau manque au reveil — **PROUVE en
>    conditions reelles** : creneau 12:50 manque (PC en veille) -> fetch execute 15:14 exit=0
>    au reveil, sans aucune intervention.
> 2. Lanceur `MT5_TC_Catchup.cmd` dans le dossier Demarrage utilisateur
>    (`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\`) : a chaque ouverture de
>    session, attend 2 min (reseau) puis appelle `tools\tc_fetch_task.cmd` minimise. Zero admin.
> 3. Garde anti-doublon DANS `tools\tc_fetch_task.cmd` : saute si `logs/tc_last_success.marker`
>    a moins de 3 h (creneaux espaces de 4-5 h -> jamais de faux skip planifie) ; marqueur ecrit
>    uniquement sur exit=0 ; git-ignore. Testee : fetch reel 15:43 exit=0 puis 2e appel
>    immediat -> `skip: fetch deja reussi il y a moins de 3h`.
> Non retenu : trigger "deverrouillage session" sur la tache elle-meme — Set/Register-ScheduledTask
> refuses sans elevation (tache creee en contexte admin) et redondant, la couche 1 etant prouvee
> au reveil. Si souhaite un jour : re-enregistrer le XML de la tache en console admin.
>
> **BILAN J+1 SEMAINE 2 (07/07 ~19:50 UTC, lecture live 464 signaux / 439 resolus)** :
> Sante parfaite : 0 CRIT liveness depuis le debut, 65 signaux/24h, 10 symboles emetteurs,
> TC pousse au VPS a chaque creneau (fichiers AI_TC_* 15:51 UTC), rattrapage TC opere.
> - **Gradient TC = 1er discriminant live POSITIF** : TC_ALIGNED PF 1.158 (+4.1R, n=52) >
>   TC_NEUTRAL 0.724 (n=343) > TC_CONTRA 0.474 (-15.9R, n=44). Monotone — le profil d'un vrai
>   signal. Confirme le contexte S1. Verdict a n>=100 ALIGNED.
> - **htf_bias (flag 2.11)** : contre-tendance H4 toxique — DOWN+BUY = -28.9R sur 37 vs
>   UP+BUY = +3.4R sur 37 (n identiques !). Candidat filtre #2 derriere SCALP-off.
> - **SCALP live CONFIRME le banc** : -18.3R, PF 0.472 (n=48), negatif sur 8/10 symboles.
>   Banc et live d'accord — le proces converge.
> - **Plans A/B/C (n=131 B/C)** : A domine partout — avg/fill A -0.159 / B -0.334 / C -0.382 ;
>   par signal A -0.151 / B -0.229 / C -0.210. B touche 107/131 (82%), rempli 90. Lecture :
>   selection adverse des limites (le pullback qui remplit est celui qui continue contre).
>   Coherent avec doctrine FIX-1R-marche. Verdict a n>=150-200.
> - **Tensions banc vs live (GARDER OUVERT, n trop court)** : fvg_mit=1 live +3.2R (n=35)
>   alors que le banc le donnait poison (-84R, n=1011) ; whiplash=Y pas pire que N live
>   (n=26). Pas de verdict — c'est exactement pour ca que le live juge.
> - Flux global -70R/439 : NORMAL (on tire tout pour mesurer, SCALP+contre-bias inclus) ;
>   la valeur est la discrimination. CHOCH n=9, TREND x Overlap n=6 : trop tot.
> - AUCUN filtre active — doctrine : attendre les n de jugement fixes ci-dessus.
>
> **v2.16 — TV ENTRE DANS L'ORCHESTRE : DOUBLE PORTE ETIQUETEE (15/07 ~23:30 UTC, decision
> utilisateur explicite : "on peut faire une exception... les faire partie de l'orchestre...
> si on fait attention a ne pas reproduire les memes erreurs")** :
> 1. PRINCIPE ACTE : l'erreur historique n'etait pas de tester mais de tester SANS ETIQUETTE.
>    v2.16 = 2e porte d'execution OR TradingView avec ATTRIBUTION par trade : cle
>    gate_src=TC|TV|BOTH|- dans le Context de CHAQUE ligne (ENTER et OBS). Jugement separe
>    par flux, seuil pre-enregistre n>=50 entrees TV (gate verdict_watch tv_exec_50, tir a
>    blanc 0/50 OK). Si TV est mesure perdant net -> on le retire, avec des chiffres.
> 2. CHAINE : tv_ratings.sh ecrit AI_TV_<SYM>.txt (note H1) dans les Common Files du conteneur
>    a :58 (11 fichiers, source distincte JAMAIS melangee aux AI_TC_*) ; EA v2.16 : TVBiasSafe()
>    (peremption comme TC), inputs ExecTVGate + ExecTVBiasMin=0.5 (bande "strong" OFFICIELLE
>    TradingView, pre-enregistree), porte TV = TV_OK & |note|>=0.5 & meme sens & JAMAIS
>    contre-biais H4 (le veto le plus solide s'applique aux deux portes). TVbias/TVstatus
>    journalises sur TOUT le flux (mesure meme sans execution).
> 3. DEPLOIEMENT : compile 0 err/0 warn, 11 .chr patches ExecTVGate=true, 11/11 INIT_OK
>    tv_gate=ON (23:29). Risque/trade INCHANGE, AllowDemoOnly=true INTACT.
> 4. ESPERANCE HONNETE DITE A L'UTILISATEUR : le flux TV est NON MESURE en execution — il peut
>    perdre ; frequence attendue en hausse (2 portes OR + crypto 24h) ; porte VPS-native (PC
>    plus requis pour le flux TV). Binance L/S et news Finnhub restent OBSERVATEURS (aucune
>    regle d'entree sans hypothese mesuree).
>
> **RESERVES ADOPTEES : FINNHUB + SENTIMENT CRYPTO (15/07 ~23:12 UTC, demande utilisateur :
> "attaque tout ça... fais les trucs dans le navigateur à ma place" + designation explicite
> du navigateur Chrome n°2 [id 108c...])** :
> 1. NAVIGATEUR : l'UUID donne etait l'id du Chrome connecte (Claude-in-Chrome), pas une cle
>    API (teste contre 10 services = invalide partout, puis matche dans list_connected_browsers).
>    Regle respectee : AUCUNE creation de compte ni saisie de mot de passe par Claude —
>    l'utilisateur s'est connecte lui-meme a Finnhub ("déjà identifié"), Claude a recupere la
>    cle sur le dashboard (compte 7ememichelcool@gmail.com) et l'a stockee dans monitor.env
>    (chmod 600, cle FINNHUB_KEY, affichage ...gl6dvg).
> 2. VERDICT FINNHUB FREE (teste depuis le VPS) : quote forex + indicateurs techniques agreges
>    = PREMIUM (403) -> l'equivalent TC de Finnhub n'est PAS accessible gratuitement, on le
>    dit. UTILE gratuit : flux de titres news forex -> collecte horaire table fh_news (dedup
>    par id, 60 titres/run) pour le futur role "contexte LLM 1x/jour" (roadmap phase 3).
> 3. SENTIMENT RETAIL : Myfxbook + DailyFX = 403 depuis le VPS (non contournes). ADOPTE a la
>    place : ratio comptes long/short Binance Futures (endpoint PUBLIC, teste OK) pour
>    BTC/ETH -> table crypto_ls, collecte horaire. MESURE SEULE, interpretation au verdict.
> 4. Collecteur unifie /opt/mt5-monitor/tv_ratings.sh (cron :58) = 3 sections : notes TV
>    (11 symboles), L/S crypto (2), news Finnhub (60 titres). Run verifie 23:12 : tout insere.
>    Miroir repo synchronise.
>
> **EQUIVALENT TC VPS-NATIF — NOTES TRADINGVIEW (14-15/07 ~23:00 UTC, demande utilisateur :
> "reprendre les recherches et adopter des choses jamais essayees pour avoir sur le VPS
> soit TC ou ses equivalents")** :
> 1. DIAGNOSTIC D'ACCES : my.ex-markets.pro depuis le VPS = 403 Cloudflare (IP datacenter).
>    LIMITE RESPECTEE : pas de contournement anti-bot (pas de proxy residentiel/stealth) —
>    TC reste sur le PC (veilleur 2h). site.recognia.com repond 200 mais inutilisable sans
>    session PA. => l'equivalent doit etre une source NATIVEMENT accessible datacenter.
> 2. JAMAIS ESSAYE ET ADOPTE : notes techniques TradingView (scanner.tradingview.com,
>    endpoint public sans auth, echelle Recommend.All [-1;+1] — meme esprit que le bias TC),
>    testees 200 OK depuis le VPS pour les 11 instruments (mapping : 8 FX+XAU = OANDA:,
>    XAG = TVC:SILVER (OANDA null), BTC/ETH = COINBASE:). Multi-TF : |60 (H1), |240 (H4), D.
> 3. DEPLOIEMENT (mesure SEULE — aucun fichier AI_TC_* ecrit, le proces TC reste PUR) :
>    /opt/mt5-monitor/tv_ratings.sh + cron :58 (snapshot avant cloture H1, 1er run 11/11
>    inseres), table tv_ratings + vues v_shadow_tv (jointure LATERAL signal<->derniere note
>    <=2h, serie >= 15/07 uniquement) et v_shadow_kpi_by_tv (migrate_tv_ratings.sql).
>    PRE-ENREGISTRE avant toute donnee : TV_ALIGNED = signe(rec_h1) concorde ET |rec_h1|>=0.10
>    (bandes officielles TV) ; TV_STRONG >= 0.50 ; verdict a n>=300 resolus joints (gate
>    verdict_watch tv_join_300, tir a blanc 0/300 OK). Miroirs repo synchronises.
>    Incident mineur : 1er patch du gate a mange les quotes SQL (astuce replace) -> repare
>    par fichier (fix_tv_gate.py), bash -n + tir a blanc re-verifies.
> 4. NON ADOPTES (recherche) : Finnhub/FMP (cle API = action utilisateur, en reserve),
>    sentiment retail (Myfxbook/IG — autre nature de signal, candidat futur), Autochartist
>    (non expose par Exness cote client verifie). Si TV_ALIGNED confirme a n>=300, il devient
>    le 1er candidat de porte VPS-natif (PC plus jamais requis pour executer).
>
> **TC "PREND EN CHARGE TOUT" — ROUTE CRYPTO + CHART ETHUSDm (14/07 ~22:50 UTC, demandes
> utilisateur : "corrige tc et fais qu'il prenne en charge tout" + "ajoute l'etherum aussi
> ether/usd" + "attache ethusd dans mt5")** :
> 1. DECOUVERTE (sonde tools/tc_probe_btc.py, 2 passes headful) : la vue crypto n'utilise PAS
>    l'API fibi (aucun appel capture — les 5 id "404" etaient un faux probleme de format) ;
>    elle est rendue COTE SERVEUR par site.recognia.com/exness/serve.shtml?symbol=<ric>
>    (ric : .BTCUSD / .ETHUSD, lus dans tc_coverage_latest.json). L'heure de publication est
>    rendue par JS -> le GET statique sort sans heure (STALE) ; il faut NAVIGUER l'iframe.
> 2. IMPLEMENTATION tc_fetch_pw.py : route "recognia" (DEFAULT_PAIRS route/ric) — navigation
>    de l'iframe du widget (fr.evaluate location.href, attente rendu <=12 s), parseur
>    parse_recognia_view (preference/pivot/cible/support/heure UTC+1, tolerant EN/FR,
>    direction = niveaux (cible vs pivot) contre-verifiee par les mots, incoherence -> saut),
>    detail via normalize() standard (pseudo-payload intraday/journey) -> compat totale EA/
>    ai_pairs/archive. BAREME PRE-ENREGISTRE crypto (TC n'y publie NI R/R NI entree) :
>    plafond bias 0.50 WEAK conf 50 si frais + niveaux coherents, sinon 0 (jamais GOOD/STRONG
>    sans R/R) -> gate-eligible au minimum (|0.50|>=ExecTCBiasMin) mais exclu de la variante
>    GATE_GOOD_FRESH ; score_model=crypto_html_v1 pour splitter en aval.
> 3. TESTE 23:44 : BTCUSD bullish pivot 63880 cible 66070 age 3.5h -> +0.500 WEAK [VPS] ;
>    ETHUSD bullish pivot 1846 cible 1937 -> +0.500 WEAK [VPS]. TC couvre les 11 instruments.
> 4. CHART 11 ETHUSDm H4 ajoute (copie chart09 BTC : id unique, symbol/description, EA v2.15b
>    memes inputs, Timeframe=16388 H4, AllowDemoOnly=true) ; conteneur redemarre. NOTE mesure :
>    ETHUSDm = serie neuve demarree 14/07 (comme BTC/XAG re-demarres en H4 le meme jour).
> 5. Sonde conservee (tools/tc_probe_btc.py, one-shot diagnostic) ; logs/tc_btc_view.html =
>    echantillon HTML pour tests parseur.
>
> **EXECUTION DU PLAN DE NIVEAU E1-E5 + EA v2.15 (14/07 ~17:00 UTC, GO utilisateur : "enchaine
> tout étape par étape ; max 2 positions en même temps c'est vraiment peu pour de l'observation")** :
> 0. DECISION UTILISATEUR ACTEE : PAS de cap d'exposition simultanee (le "max 2 par heure-cluster"
>    du plan est juge trop restrictif pour l'observation). Implemente en input CONFIGURABLE
>    `MaxSimultaneousPositions` (defaut 0 = ILLIMITE) + journalisation `acct_pos=` a chaque
>    signal pour MESURER les clusters au lieu de les brider. Honnetete d'ancrage : la rafale
>    de 07:00 du jour meme (4 positions simultanees, toutes perdantes, ~-337$) est exactement
>    le risque F5 mesure ; le bouton existe si l'utilisateur change d'avis.
> 1. E1 — EA v2.15 REPARE LE LOGGER (compile 0 err/0 warn, 10/10 INIT_OK 16:41, backups
>    *.bak-v214-20260714, profil Default.bak-v215-20260714) :
>    - `TClastBias=`/`TClastAgeH=` : dernier biais TC PARSE + age fichier journalises MEME en
>      TC_STALE/MISSING (l'etude ne pouvait pas mesurer la fraicheur : bias force a 0 sur 278
>      lignes STALE). g_tcBias reste 0 sur stale pour gate/sizing (aucun changement de comportement).
>    - Nouvel ORDER BLOCK de mesure : bougie opposee + DEPLACEMENT >=1 ATR en <=3 bougies,
>      mitigation graduee (comme FVG), `ob_dir/ob_mit/ob_near`, ob_age a VRAIE variance
>      (l'ancien : fige a 2, ob_ctx=Y a 99.1% = illisible). ComputeOBContext (gate EURUSD) INTACT.
>    - Cle `sweep=UP/DOWN/NONE` + `sweep_age` + `sweep_dist_atr` (meche qui prend le dernier
>      swing confirme anterieur puis cloture de retour) — n'existait pas, jamais mesurable avant.
>    - INIT_OK enrichi : `guards=SP-` (S=stale block, P=spread guard, C=cap cluster ; - = off).
> 2. E1 — TIMEFRAME BTC/XAG TRANCHE ET REPARE : les charts 09/10 etaient en H4 (period_size=4)
>    mais l'input EA `Timeframe=16385` (=PERIOD_H1 !) -> l'EA calculait en H1, confirmant le
>    "tf=H1 contredit le brief" de l'etude. Patch .chr a l'arret (16385->16388) : INIT_OK
>    affiche desormais TF=PERIOD_H4 sur XAGUSDm/BTCUSDm. NOTE : serie de mesure BTC/XAG
>    redemarree de fait le 14/07 (changement de TF = autre flux, ne pas melanger avant/apres).
> 3. E2 — GARDES D'EXECUTION v2.15 (execution seulement, l'OBS_SIGNAL continue sur tout) :
>    `ExecBlockStalePipelines=true` (skip si NEWS_STALE ET MACRO_STALE — 0 gagnant/16 mesure),
>    `ExecMaxSpreadATRPct=10` (skip si spread >10% de 2xATR — avg -0.37R/n=67 mesure),
>    events `EXEC_SKIP_STALE/SPREAD/CLUSTER` journalises.
> 4. E1b — PIPELINES : verdict IA/news VIVANTS depuis le fix LOT_OR_MARGIN (14/07 : 42/42 avec
>    verdict ; trou definitif 09-12/07 = 234 lignes backfillees SANS appel IA — on ne remplit
>    PAS retroactivement, un verdict a posteriori serait contamine). TC elargi : XAG/USD
>    FONCTIONNE (bullish pousse au VPS 16:44, AI_TC_XAGUSD.txt present) ; BTC/USD = id texte
>    404 -> id numerique 22905 lu dans tc_coverage_latest.json, configure dans DEFAULT_PAIRS,
>    validation au prochain fetch du veilleur. BUG CORRIGE au passage : la garde anti-doublon
>    de tc_fetch_task.cmd testait encore 3h (commentaire disait 2h) -> le veilleur appelait un
>    fetch qui se sautait lui-meme (log 17:43 rc=0 en 1 seconde = skip) ; cadence reelle etait
>    3h, maintenant vraiment 2h. VERDICT BTC (20:54, ferme) : les 5 formats d'id testes
>    (CRYPTOCURRENCY, CRYPTO, .BTCUSD:INDEX, BTC/USD:INDEX, code 22905) = fibi 404 -> le
>    white-label ex-markets.pro N'EXPOSE PAS le stream TC crypto. BTCUSD reste TC_MISSING
>    definitivement = jamais executable par la porte (mesure shadow seule) ; le "brancher TC
>    sur BTC" de l'etape 1 est CLOS en impossibilite externe, pas en oubli. 2e BUG CORRIGE
>    (18:45) : tc_fetch_pw.py sortait en exit 0 MEME
>    quand la page TC ne se chargeait pas connectee (fetch VIDE) -> le .cmd ecrivait le marker
>    de succes et le veilleur croyait TC frais 2h (vu au fetch 17:53, 0 paire poussee). Fix :
>    sys.exit(2) sur capture vide ; marker menteur efface -> le veilleur retente sous 10 min.
> 5. E3+E5 — VUES + GATES PRE-ENREGISTRES (migrate_gate_ab.sql, verdict_watch.sh patche,
>    backup .bak-gateab-20260714, miroirs repo synchronises, tir a blanc 9 gates OK) :
>    - `v_shadow_gate_ab` : 3 portes rejouees offline sur donnees OOS >= 2026.07.15 UNIQUEMENT
>      (GATE_V213 / GATE_ALIGNED sans veto H4 / GATE_GOOD_FRESH TCage<2h), brut ET net de
>      spread (cost_r = spread*point/|entry-sl|). Decision figee : adopter si n>=250, avg net>0,
>      t clusterise-jour>=2 ET PF net>=1.25.
>    - `v_shadow_remeasure` : file one-shot etape 5 (MANIP>=50, ASIA_DOWN>=100, FVG near&mit<=1
>      hors SCALP>=150, OTE_DIR opposite hors SCALP>=300, NZDUSD in-gate>=30), donnees >=15/07.
>    - verdict_watch : gates `gate_ab_*_250`, `exec_real_100` (palier etape 4 : monter si
>      avg>=+0.10R ET maxDD<=14R ET winrate50>=40-43% ; stop si DD>14R ou WR<35%/50),
>      `remeasure_*`. Etat initial : gate_ab 0/250, exec_real 10/100, remeasure 0 partout.
> 6. AUDIT ote_dir (etape 5, fait pendant l'etude) : semantique VERIFIEE dans le code —
>    ote_dir = direction de la DERNIERE impulsion swing-a-swing (BUY si swing high plus recent) ;
>    l'EA (SCALP) fade la zone dans 88% des cas ote=Y = choix de design, pas un bug de logging.
> 6bis. REVUE ADVERSE DU DIFF v2.15 (workflow 12 agents, 3 lentilles x contre-verification) :
>    9 findings bruts -> 4 CONFIRMES (tous mineurs, qualite de mesure, AUCUN bug de trading),
>    3 corriges immediatement dans v2.15b (recompile 0 err/0 warn, redeploye) :
>    (a) ob_mit ratait les retests a s-2/s-3 quand le deplacement etait a s-1 (mitigation
>        demarrait forfaitairement a s-4) -> demarre a kBest-1 (bougie du deplacement memorisee) ;
>    (b) sweep pouvait etiqueter un niveau MORT (deja balaye/casse en BOS par une bougie
>        intermediaire entre s et le swing, hors fenetre de confirmation) -> check "niveau
>        vivant" sur s+1..q-1 des deux cotes (qH/qL memorises) ;
>    (c) rupture de definition ob_ctx/ob_age au 14/07 sans marqueur -> cle `smc_ver=2` ajoutee
>        au bloc SMC ; REGLE AVAL : toute vue qui agrege ob_* doit splitter pre/post via
>        `ea_context LIKE '%smc_ver=2%'` (les vues v_shadow_kpi_by_ob* actuelles melangent —
>        peu grave, l'ancien ob_ctx etait sans variance, mais NE PAS lire leurs buckets Y bruts).
>    4e finding DOCUMENTE sans code : la garde ExecBlockStalePipelines est INERTE si
>    NewsSizing=false ou UseMacro=false (statuts OFF, jamais STALE) — operante sur les configs
>    deployees (les deux true), commentaire d'input ajoute, a garder en tete pour les suites banc.
> 7. JOUR 1 D'EXECUTION REELLE DEMO (etat 17:00 UTC, 12 ENTER / 10 CLOSE) : TP NZDUSD +151.96$
>    (le 1er trade !), rafale 07:00 = 4 positions simultanees toutes perdantes (-336.63$ :
>    3 SL pleins + 1 coupe IA), coupes IA -0.5R x6 (AICutLosers, mecanisme JAMAIS valide au
>    banc — a mesurer), sizing reduit par le Gardien apres pertes (risk 1.0->0.16%),
>    1 BLOCK_LOSS_STREAK. Net jour ~-239$ (-2.4%) — dans la variance mesuree (pire jour
>    attendu ~-2.9% a risque courant). C'est exactement le proces "100 trades avant palier".
>
> **ETUDE COMPLETE DES 16 JOURS DE SHADOW (14/07 ~07:45 UTC, demandes utilisateur : "je veux
> une vraie étude de ces 16 jours de test" + "Shadow doit me faire passer à un autre level" +
> SMC/FVG/imbalance + "les fibonnachi et le nombre d'or ?")** :
> 1. METHODE (ultracode) : export shadow_outcomes -> etude16j.csv (789 signaux x 69 col) ;
>    workflow wf_4991650b-105 = 10 analystes (1 dimension chacun : tc, htf, familles, temps,
>    plans, smc, ote, equite, symboles, ia, execution) + 1 VERIFICATEUR ADVERSE par dimension
>    (recalcul integral, mission refuter) + synthese. 23 agents, ~1.29M tokens. Chaque claim
>    porte un statut CONFIRME/AJUSTE/REFUTE. LIVRABLES : reports/ETUDE_SHADOW_16J.md (rapport),
>    reports/ETUDE_SHADOW_16J_ANNEXE.md (dossier integral par dimension), Artifact
>    https://claude.ai/code/artifact/a94c9c48-2ba9-4d3b-8b6f-e961ba3d76a0
> 2. FAITS LES PLUS SOLIDES (verifies adversairement) : flux brut perdant sans ambiguite
>    (-77R/749, PF net de spread 0.746, P(ruine 100tr)=82%) ; le vrai actif TC est le VETO
>    CONTRA (PF 0.417 t=-3.66 ; double-contra TC+H4 PF 0.210 t=-4.59, stable) — pas le boost
>    ALIGNED (fragile : 09/07 porte 59% du gain, 87% sur AUD/CHF/JPY ; coeur robuste =
>    GOOD+ALIGNED PF 1.917 t-jour 2.27) ; porte v2.13 rejouee +0.200R/trade PF 1.448 (n=79)
>    mais IC95 [-0.06;+0.45] contient zero = PLAUSIBLE PAS PROUVE ; risque par CLUSTER
>    (63.7% co-mouvement intra-heure, 4 simultanes -> bootstrap = borne basse du DD) ;
>    TC STRONG/conf 100 = drapeau de PRUDENCE (PF 0.435 t=-2.78) ; 3 kill-switches quasi
>    gratuits (STALE week-end 0/16 gagnant ; spread>10% de 2xATR avg -0.37R ; Sydney 21-22h
>    PF 0.39 + dimanche 3/3 perdants) ; LE 09/07 EST LE CONFONDEUR (fabrique le faux fix
>    SCALP, la fausse guerison contra-H4, l'essentiel d'ote_dir).
> 3. PRIORS RENVERSES / CORRIGES PAR L'ETUDE : fvg_mit=1 n'est PAS un poison (gradient brut
>    inverse, confound whiplash/famille) ; plans a perimetre constant C>B>A (le "A domine"
>    du bilan comparait A 16j a B/C 3j) ; "SCALP repare post-09/07" = artefact d'un jour
>    (hors 09/07 : -31.3R/153) ; "contra concentre metaux" REFUTE (hors metaux t=-3.73).
> 4. REPONSES UTILISATEUR : SMC = 2 cellules payent (fvg near=Y&mit<=1 : +0.411R PF 2.04
>    n=54 stable S1/S2 ; veto WITH&near=N : -0.210R n=248) + amd=MANIP zone morte (PF 0.15
>    n=23) + asia_break=DOWN casse meme TC (n=97) ; ob_ctx/ob_age/sweep NON MESURABLES
>    (defaut logger). OTE/nombre d'or : ote=Y (golden pocket) AUCUNE valeur (t=0.03, n=26) ;
>    ote_dir SAME vs OPPOSITE t=2.20 (n=405) MAIS 100% porte par les 5 derniers jours =
>    artefact de regime possible, re-mesure obligatoire. IA : toujours AUC 0.5014, pipeline
>    verdict/news MORT depuis le 08/07 (a reparer). BTC/XAG : TC 100% MISSING (a brancher).
> 5. PLAN DE PASSAGE DE NIVEAU (seuils PRE-ENREGISTRES, figes avant les donnees) :
>    E1 reparer le logger (couverture 100% cles >=14j sinon aucune decision SMC/OTE/news) ;
>    E2 caps immediats sans toucher la porte (block STALE+STALE, garde spread 10%, cap
>    2 positions/~2R par heure-cluster) ; E3 A/B shadow 6-8 sem (v2.13 vs ALIGNED-only vs
>    GOOD+ALIGNED+frais<2h ; adoption si n>=250, avg net>0, t-jour>=2 ET PF net>=1.25 —
>    sinon on dit que la porte n'etait pas un edge) ; E4 escalade reel par paliers (100
>    trades resolus ; monter si avg>=+0.10R ET DD<=14R ET winrate50>=40-43% ; stop si
>    DD>14R ou WR<35%) ; E5 file de re-mesure one-shot (MANIP, asia DOWN, composite fvg,
>    ote_dir, exclusion NZDUSD — un test chacun, seuil ecrit avant, pas de repechage).
>    Esperance honnete du segment : +31%/mois POINT CENTRAL mais IC95 [-12%;+74%] a 1%/trade.
> 6. AUCUN seuil de proces en cours modifie ; aucun filtre active (decision utilisateur).
>    6 executables PENDING (mark -1.84R) a integrer a la compta finale des 16 jours.
>
> **VEILLEUR TC RESIDENT — FRAICHEUR ~2H (14/07 ~06:05 UTC, demande utilisateur : "il faut
> que TC s'active plus souvent sur mon PC")** :
> 1. Motif : la porte v2.13 exige TC_OK (frais) — 5 creneaux/jour espaces de 4-5 h laissaient
>    des fenetres TC_STALE ou l'edge ne pouvait pas s'executer.
> 2. Contrainte : tache planifiee MT5_TC_Refresh verrouillee admin (Access is denied non
>    eleve, re-teste avant) -> contournement SANS admin :
>    - `tools/tc_watchdog.ps1` (NOUVEAU) : boucle residente, mutex Global\MT5_TC_Watchdog
>      (instance unique), verification toutes les 10 min, fetch si marker > 2 h, marche
>      ouvert seulement (skip samedi + dimanche <21h locale). Log logs/tc_watchdog.log.
>    - Startup `MT5_TC_Catchup.cmd` REECRIT : lance le veilleur au logon (delai 90 s)
>      — remplace le rattrapage one-shot (le veilleur fait rattrapage ET recurrence).
>    - `tools/tc_fetch_task.cmd` : garde anti-doublon 3 h -> 2 h (suit la nouvelle cadence).
>    - La tache planifiee existante reste en place (creneaux fixes = redondance).
> 3. PROUVE : veilleur demarre 06:03, marker 02:52 juge perime -> fetch headful complet
>    06:03->06:05, 8 paires, exit=0, fichiers pousses au VPS (age 0.3-0.7 h), marker 06:05.
>    Effet : TCage max ~2.2 h en journee PC allume (vs 4-5 h avant) -> plus de signaux
>    executables par la porte. Cout assume : une fenetre navigateur ~1-2 min toutes les 2 h.
>
> **v2.14 PLAN_D STOP-CASSURE + MODE SILENCIEUX TELEGRAM + PREMIER TRADE (14/07 ~04:55 UTC,
> demandes utilisateur : "collectionner les signaux pour des ordres stop et limit en
> anticipation" -> GO "Vas y enchaine tout en ordre" + "reduis les notifs telegram")** :
> 1. PLAN_D (MESURE SEULE, PRE-ENREGISTRE avant toute donnee — aucun ordre stop reel) :
>    ordre STOP theorique en cassure a +BreakoutATR_D=0.35xATR AU-DELA de l'entree A —
>    miroir exact du plan B (limit pullback -0.35xATR). Meme SL (2xATR), meme RR, meme
>    expiration (6 bougies H1). Question posee : le stop-entry (acheter la preuve de force)
>    bat-il A (marche) la ou B (acheter la faiblesse) perd par selection adverse ?
>    NOTE honnete : fill stop simule AU prix entry = optimiste sur gap, symetrique de
>    l'optimisme du limit. Rappel : idee limit "attendre un meilleur prix" = MESUREE
>    perdante (B -0.215/fill vs A -0.103) ; d'ou ce proces stop, pas un re-proces limit.
>    - EA v2.14 : input BreakoutATR_D + planD_entry/sl/tp dans BuildEntryPlansContext.
>      Compile 0 erreur/0 warning, deploye, conteneur redemarre, 10/10 INIT_OK
>      diag=N exec_gate=EDGE_ONLY (les .chr gardent leurs inputs ; D prend son defaut).
>    - Chaine complete etendue b/c->b/c/d : migrate_entry_plans.sql (colonnes d_*, index,
>      vue v_shadow_kpi_by_entry_plan a 4 lignes — migrate_views_all.sql ne la porte PAS,
>      verifie), seed (regexp planD_*, d_status PENDING_FILL, INSERT/UPDATE/rapport),
>      shadow_resolve.sh (export/import/UPDATE d_*), shadow_resolve_mt5.py
>      (PLAN_PREFIXES b,c,d + PLAN_ORDER_KIND, fill stop = BUY high>=entry inverse du
>      limit ; reste identique). TESTS : 6 cas unitaires stop/limit OK (fill+TP, pas de
>      cassure->CANCELLED la ou un limit se serait rempli, fill+SL, SELL, bougie ambigue,
>      regression limit) ; seed rc=0 (planD=0 normal, cles a venir) ; resolve rc=0 ;
>      vue = 4 plans. Verdict PRE-ENREGISTRE : entry_plan_d_150 (filled>=150, symetrique
>      du proces B) ajoute a verdict_watch.sh, tir a blanc n=0/150 OK.
>    - Backups : *.bak-pland-20260714 (5 scripts + verdict_watch) ; EA .bak-v213-20260714 ;
>      miroirs repo re-synchronises.
> 2. MODE SILENCIEUX TELEGRAM (FEED_QUIET=1 dans monitor.env) :
>    - RESTENT : NOUVELLE POSITION / POSITION FERMEE (vrais trades demo), gardes de
>      RISQUE declenchees (DAILY_LOSS/DRAWDOWN/LOSS_STREAK/MAX_TRADES/EXPOSURE/
>      POSITION_OPEN), ALERTE OMNI (erreurs), verdicts du veilleur, digest quotidien.
>    - MASQUES (mesure DB + avis IA conserves, trace [feed] dans le log) : signaux shadow
>      non TC-alignes (FEED_SKIP=2), blocs d'ANALYSE (MTF contra, OB absent...),
>      messages "AUCUN SIGNAL" (TELEGRAM_NOTIFY_NO_SIGNAL_MODE=off).
>    - Backup : monitor.sh.bak-pland-20260714.
> 3. PREMIER TRADE REEL DEMO DE L'HISTOIRE DU PROJET (14/07 04:54:54, apres recharge
>    utilisateur du demo a 10 000 $) : NZDUSDm BUY 0.58 lot @ 0.57880, SL 0.57705,
>    TP 0.58142, risque 1.02 % — signal TREND TC-aligne (bias 0.75, score GOOD, conf 77,
>    htf FLAT) passe par la porte, deal #2418728684 execute en 227 ms, SL/TP au broker.
> 4. Piege re-note : `ssh -n` + heredoc stdin = script avale par /dev/null (1 occurrence,
>    detectee par verification post-deploiement systematique -> rejoue sans -n).
>
> **PASSAGE EN EXECUTION DEMO v2.13 "EDGE ONLY" (14/07 ~04:10 UTC, DECISIONS UTILISATEUR
> explicites : "désactive shadow" puis "je passe en exécution réelle sur le compte démo
> avec tout ce qui marche")** :
> 1. CAUSE RACINE de l'incident LOT_OR_MARGIN TRANCHEE via l'interface VNC (KasmVNC web) :
>    le compte demo 436506275 affiche **Solde: 10.00 USD / Marge libre: 10.00** — Exness a
>    rogne le solde dans la nuit du 08 au 09/07 (2e occurrence du "piege capital 10$", deja
>    vu sur 436237293). Mecanisme exact : base=10>0 (RISK_CAP s'imprimait), risque ~1% =
>    0.10$ -> lotCalc<minLot (l.733) ; BoostRiskToMinLot inapplicable (need ~25% > cap 8%).
> 2. EA v2.13 compile et deploye (0 erreur, 0 warning, MetaEditor headless **--user abc**,
>    piege "wine not owned by you" si root) :
>    - Nouveaux inputs : `ExecOnlyMeasuredEdge` (defaut false) + `ExecTCBiasMin` (0.5).
>    - `MeasuredEdgePass(dir)` : execute UNIQUEMENT si TC_OK & |TCbias|>=0.5 & meme sens
>      (PF 1.49 mesure n=115) ET pas contre-biais H4 (toxique -0.20R/180). NA/FLAT ne
>      bloquent pas. Tout signal hors segment -> LogSignalObservation = OBS_SIGNAL shadow :
>      LA MESURE CONTINUE SUR TOUT LE FLUX (executes = ENTER_*, non-executes = OBS_*).
>    - INIT_OK enrichi : `exec_gate=EDGE_ONLY|OFF` pour verification en une ligne de log.
>    - Backups conteneur : EA_OMNI.mq5/.ex5.bak-v212-20260714 ; source locale src/ a jour.
> 3. Bascule des 10 charts SANS GUI : le profil vivant est
>    `MQL5/Profiles/Charts/Default/chart01..10.chr` (UTF-16LE, LF, bool en true/false) —
>    PAS `Profiles/Charts/` (stale). docker stop NE resauvegarde PAS le profil (SIGTERM) ->
>    editer a l'arret est sur. Patch python (volume hote
>    /var/lib/docker/volumes/metatrader-5-umed_mt5-config/_data) sur les 10 charts :
>    `DiagnosticOnly=false` + `ExecOnlyMeasuredEdge=true` + `ExecTCBiasMin=0.5`.
>    Backup profil : Default.bak-execgate-20260714. **AllowDemoOnly=true INTACT partout**
>    (le compte REEL reste bloque par l'EA — seule l'execution DEMO est ouverte).
> 4. VERIFIE apres redemarrage : 10/10 charts `INIT_OK ... diag=N exec_gate=EDGE_ONLY`
>    (log Experts 04:09:44), bouton Trading Algo actif, connexion broker OK (~190 ms).
> 5. VERROU RESTANT (action utilisateur) : recharger le demo depuis l'Espace Personnel
>    Exness (solde 10$ -> aucun lot possible ; des la recharge, le premier signal TC-aligne
>    non contre-biais s'executera au prochain H1). Claude ne se connecte pas au PA Exness
>    (identifiants = action utilisateur).
> 6. Attendu apres recharge : ~2-3 trades/jour sur le segment mesure (TC aligne ~15% du
>    flux), risque/trade ~0.8-1.6% selon multiplicateurs, esperance mesuree +0.22R/signal
>    (p~0.05, PAS garanti — c'est le proces live "argent demo" du segment).
>
> **GRAND BILAN J+16 + INCIDENT LOT_OR_MARGIN (14/07 ~03:50 UTC, demande utilisateur :
> "ça fait plusieurs jours et maintenant il est temps de tout évaluer")** :
> 1. INCIDENT DETECTE ET REPARE : depuis le 09/07 00:00, 100 % des signaux EA sortaient en
>    `OBS_LOT_OR_MARGIN` (CalculateLot false) au lieu d'`OBS_SIGNAL` -> plus AUCUNE insertion
>    dans shadow_outcomes pendant 4 jours de marche (09-13/07). Diagnostic :
>    - EA vivant (CSV H1 ecrit chaque heure), connexion broker OK (re-auth 09 et 12/07),
>      solde POSITIF (RISK_CAP imprime = le test base<=0 est passe ; solde implicite ~10 k$
>      au 08/07 : lot 0.19 a 0.50 % sur 26 pips EURUSD).
>    - Cause racine NON tranchee entre : tick_value nul (OrderCalcProfit+fallback), lot<minLot
>      (exclu : 10 k$), ou margin>freeM (leverage/etat compte demo Trial9 ?). Instrumentation
>      EA (print de la branche fautive) = seul moyen de trancher -> backlog v2.13.
>    - REPARATION (le lot est SANS OBJET en shadow, tout se mesure en R ; les plans
>      entree/SL/TP/contexte sont complets dans les lignes LOT_OR_MARGIN) :
>      a) shadow_outcomes_seed.sh l.90 : WHERE reason IN ('OBS_SIGNAL','OBS_LOT_OR_MARGIN')
>      b) monitor.sh case l.300 + retry l.400 : + OBS_LOT_OR_MARGIN (notifs/IA futures)
>      c) Backups : *.bak-lotmargin-20260714 ; miroirs repo re-synchronises (scp).
>      d) Rattrapage rejoue : seed rc=0 + resolve rc=0 -> 09/07:58, 10/07:71, 11/07:4,
>         12/07:19, 13/07:82, 14/07:8 signaux recuperes, 0 pending. ZERO perte de mesure.
>    - Piege re-confirme : docker exec -i dans un heredoc SSH mange la suite du script
>      (le seed l'a fait) -> commandes suivantes en ssh -n separes.
> 2. VERDICTS : les 6 seuils pre-enregistres sont TOUS atteints. entry_plans_150 avait
>    alerte le 09/07 06:50 (cron) ; apres rattrapage, verdict_watch relance manuellement
>    -> 5 alertes Telegram envoyees (tc_aligned 115, scalp 190, htf_contra 180,
>    fvg_mit1 116, whiplash 104). Etat verdict_state/ : 6 fichiers (alerte unique chacun).
> 3. CHIFFRES DU BILAN (749 resolus au 14/07 03:50 UTC, tout le flux) :
>    - GLOBAL -77.0R/749, PF 0.825 (normal : on tire tout pour mesurer).
>    - TC : gradient monotone RENFORCE. ALIGNED +24.8R, PF 1.491, avg +0.216 (n=115) >
>      NEUTRAL PF 0.789 (n=559) > CONTRA -31.0R, PF 0.417 (n=75). t-stat ALIGNED ~1.99
>      (sd 1.162) -> p~0.05 : au bord de la significativite, PAS encore une preuve
>      (plusieurs hypotheses testees en parallele). Stabilite hebdo : +7.4R(n30) /
>      -0.6(n2) / +17.7R(n76) / +0.4(n7) -> jamais de grosse semaine negative.
>    - CONTRE-BIAIS H4 (DOWN+BUY / UP+SELL) : -35.9R/180, avg -0.200, t~-2.4 (p~0.015).
>      VERDICT LIVE : toxique confirme -> candidat filtre n.1 (retrait = +36R sur la periode).
>    - PLANS A/B/C : A avg/fill -0.103 > C -0.160 > B -0.215 (fill A 95 %, B 85 %, C 68 %).
>      VERDICT : selection adverse des limites pullback confirmee, PLAN_A (marche) reste roi.
>    - SCALP : RETOURNEMENT. Avant 09/07 : -25.6R/82 ; 09-14/07 : +14.6R/108. Total
>      -11.0R/190, PF 0.900. VERDICT : la condamnation banc n'est PAS confirmee live —
>      variance enorme, pas de verdict definitif. Le masquage feed reste (bruit) mais
>      la famille N'EST PAS morte ("il y a toujours de l'espoir" : mesure, pas dogme).
>    - fvg_mit=1 : la tension live (+3.2R/35 au 07/07) s'est RESORBEE : -8.7R/116 ->
>      le banc (poison) avait raison, le live etait du bruit court. Tension fermee.
>    - whiplash=Y : +1.7R/104, avg +0.016 -> le banc ("a bloquer") n'est PAS confirme
>      live. Ne pas bloquer. Tension fermee.
>    - PREMIUM (TC aligne ET biais H4 aligne) : +6.7R/41, PF 1.351, avg 0.163 — positif
>      mais n'ajoute PAS a TC seul (0.163 < 0.216) ; n=41 trop court, a re-mesurer.
> 4. Telegram : toujours 22 echecs "parse entities" au total = AUCUNE recidive depuis le
>    07/07 ; /tmp/tg_failed_last.txt vide. Incident du 07/07 clos (rafale unique).
> 5. AUCUN filtre active (doctrine : decision consciente utilisateur, pas d'automatisme).
>    Prochaine decision proposee : filtrer contre-biais H4 du flux d'etude OU le garder
>    et pre-enregistrer un 2e proces OOS ; TC_ALIGNED : continuer jusqu'a n>=200.
>
> **CHANTIER FLUX PROPRE + VEILLEUR DE VERDICTS (07/07 ~21:00 UTC, demande utilisateur :
> "retirons au max les provocateurs de faux signaux... previens-moi si un verdict tombe")** :
> 1. `feed_grade()` dans monitor.sh (VPS + miroir repo) : le flux Telegram est classe.
>    - MASQUE du feed (mesure DB conservee, [feed] dans le log) : familles condamnees par
>      3 proces concordants (banc H4 + banc M15 + live) = **SCALP seul** a ce jour.
>      Configurable via FEED_SUPPRESS_FAMILIES dans monitor.env (defaut "SCALP").
>    - TAGUE (pas retire — encore en proces) : "TC CONTRA", "CONTRE-BIAIS H4" (avertissements),
>      "TC ALIGNE" / "PREMIUM TC+H4" (etoiles). Regle tc : |tc_bias|>=0.5 et signe vs dir.
>    - Teste unitairement (6 cas) + en prod : SCALP NZDUSD 21:01 et AUDUSD 21:05 masques.
>    - Backup : monitor.sh.bak-feedgrade-20260707.
> 2. `verdict_watch.sh` + cron 06:50 UTC quotidien (/etc/cron.d/mt5-verdict-watch) : alerte
>    Telegram UNE FOIS (etat verdict_state/) quand un n de jugement PRE-ENREGISTRE est atteint.
>    Seuils fixes a l'avance (anti-surajustement) : TC_ALIGNED>=100 resolus (53 au 07/07),
>    PLAN_B filled>=150 (95), SCALP live>=100 (51), contre-biais H4>=100 (50), fvg_mit=1>=100
>    (37), whiplash=Y>=100 (29). Aux rythmes actuels : 1ers verdicts attendus la semaine
>    du 13/07 (TC aligne ~6 j, plans ~4 j). Tir a blanc OK (6 gates lus, 0 alerte).
> 3. INCIDENT OUVERT (non bloquant) : 22 echecs Telegram "can't parse entities <20/<25," dans
>    LE cycle 21:00-21:05 (celui du deploiement), puis PLUS AUCUN sur les cycles suivants.
>    html_sanitize teste OK sur le script deploye ; diff backup/deploye = uniquement les blocs
>    voulus ; aucun '<' dans les ea_context recents. Cause non identifiee (rafale de backlog au
>    moment du deploiement ?). tg() INSTRUMENTE : tout prochain echec dumpe le message exact
>    dans /tmp/tg_failed_last.txt -> diagnostic en une lecture. Perte reelle : 11 notifications
>    (les signaux restent en DB + rapports horaires, zero perte de mesure).
> Rappel doctrine appliquee : on ne retire du FEED que le condamne mathematiquement
> incorrigeable ; l'EA continue de TOUT generer et la DB de TOUT mesurer (le proces continue,
> y compris pour SCALP — s'il se rachete en live a n>=100, le veilleur le dira).

Date: 2026-06-27  
Racine auditee: `C:\Users\hp\Documents\PROJET_ULTME`

## Decision appliquee

Le moteur a ete securise sans retirer les options avancees acceptees: IA, news, macro, Trading Central, streak sizing, MultiTF, trailing/BE/partial et familles agressives restent disponibles. La strategie d'entree n'a pas ete changee. Les correctifs portent sur les plafonds, la fraicheur des donnees, le journal, la compilation, les sets, les secrets et le classement des CSV.

## Vision systeme final

L'objectif n'est plus d'empiler des EAs concurrents. `EA_OMNI.mq5` devient le cerveau unique: multi-strategies, multi-timeframes, multi-paires, gestion de position et calcul du risque. Les autres EAs restent des reliques utiles pour lire l'historique du projet ou recuperer des idees, mais ils ne doivent plus etre traites comme des candidats a deployer a cote d'OMNI.

La cible est un systeme autonome MT5 qui:

- trade automatiquement sans emotion;
- detecte plusieurs types de contexte marche;
- adapte le risque selon performance, news, volatilite, macro, TC et drawdown;
- peut exploiter les periodes dangereuses avec un mode specifique, pas en augmentant aveuglement;
- ne depasse jamais ses limites dures;
- laisse une trace scientifique de chaque decision pour savoir ce qui a marche, ce qui a echoue, et pourquoi.

Le point essentiel: le robot ne suit aucune source aveuglement. Il confronte la lecture technique d'OMNI, les niveaux Trading Central, le contexte DeepSeek, les news FairEconomy, les donnees FRED, la performance recente et les limites de risque. Une source seule ne doit jamais faire exploser le risque. Une acceleration forte reste possible, mais seulement comme cas rare, plafonne, journalise, et uniquement quand les briques actives sont fraiches, valides, non defensives et alignees.

## Position sur les backtests

Les backtests restent utiles pour tester le moteur interne: compilation, non-regression, calcul de lot, stops, trailing, drawdown, journalisation, formats CSV et robustesse generale. Ils ne sont pas suffisants pour valider l'avantage des briques externes comme Trading Central, DeepSeek, FRED, FairEconomy, sessions Exness, rate limits, latence VPS ou erreurs de donnees.

Decision de travail: ne plus utiliser les rankings de backtests comme preuve finale de rentabilite pour OMNI complet. Pour OMNI + IA + TC + news, la preuve doit venir d'un forward/demo controle, avec PostgreSQL comme carnet de bord et des comparaisons par regime:

- signal OMNI seul;
- OMNI + DeepSeek macro;
- OMNI + news;
- OMNI + FRED/macro;
- OMNI + Trading Central;
- tout aligne;
- sources contradictoires;
- sources absentes/perimees.

Un backtest qui ignore TC/news/IA en temps reel peut rassurer sur la plomberie, mais il ne tranche pas la valeur du systeme final. La mesure pertinente devient: decision live, donnees fraiches au moment du signal, statut des modules, lot final, resultat, drawdown et contexte complet.

## Architecture fonctionnelle OMNI

### 1. `EA_OMNI.mq5` - cerveau unique

Role: moteur central qui decide d'acheter ou vendre, gere les positions, applique les filtres, calcule le risque et journalise chaque decision.

Probleme resolu: remplacer l'humain qui hesite, panique, surtrade ou coupe mal. OMNI execute mecaniquement des familles de strategie:

- CHoCH / cassure de structure;
- tendance Donchian;
- retour a la moyenne Bollinger/RSI;
- scalp momentum;
- mode AUTO qui choisit selon regime;
- fallback optionnel `AutoFallbackSignals` pour augmenter la frequence en essayant plusieurs detecteurs sur la meme bougie.

OMNI est mathematique: il lit prix, ATR, EMA, ADX, RSI, swings, volatilite et sessions. Il ne "voit" pas naturellement les supports/resistances/pivots comme un humain sur un graphique. C'est pour cela que Trading Central garde une vraie place dans le systeme.

### 2. DeepSeek - analyseur contextuel

Role: lire un contexte macro/news/performance et produire un multiplicateur ou un verdict de risque.

Ce qu'il ne fait pas: DeepSeek ne decide pas du trade. Il ne remplace pas le signal OMNI et ne doit pas inventer une direction.

Probleme resolu: eviter qu'OMNI trade comme si chaque jour etait identique. Le marche peut etre calme, nerveux, en crise, rate-limite cote donnees, sous evenement CPI/NFP/FOMC, ou en stress credit. DeepSeek donne une note de contexte qui module la taille, surtout pour eviter de prendre un gros risque au mauvais moment.

Implementation:

- `ai_regime.sh`: contexte macro global defensif, ecrit `AI_RISK.txt`;
- `ai_pairs.sh`: contexte par paire, ecrit `AI_RISK_<PAIR>.txt` et `AIWHY_<PAIR>.txt`;
- `monitor.sh`: avis IA post-signal en observation pour enrichir PostgreSQL/Telegram.

Garde-fou applique: si TC/news/FRED sont absents, perimes ou invalides, `ai_pairs.sh` ne permet plus un multiplicateur superieur a `1.0`.

### 3. Trading Central - grille de niveaux

Role: apporter une lecture externe des zones: tendance TC, supports, resistances, pivots, objectifs, biais directionnel et qualite risk/reward.

Probleme resolu: OMNI peut detecter un signal mathematique mais manquer l'ancrage humain/visuel des niveaux. TC donne une boussole de prix: un achat juste sous resistance majeure ou une vente sur support majeur doit etre traite differemment d'un signal qui va dans le sens de la grille TC.

Integration voulue:

- confirmation: si OMNI et TC vont dans le meme sens, TC peut autoriser un renfort mesure;
- contradiction: si TC contredit OMNI, le lot est reduit ou le signal peut etre bloque dans une future version;
- absence/peremption: TC est ignore et journalise (`TC_MISSING` ou `TC_STALE`), sans hausse de risque.

Fragilite connue: session Exness, 2FA, Cloudflare/JWT, profil Playwright, schema Trading Central. Cette fragilite technique ne justifie pas de jeter TC si sa valeur de niveaux est utile; elle impose seulement un mode degrade propre.

### 4. FairEconomy - calendrier des annonces

Role: donner les annonces economiques a fort impact: taux, emploi, inflation, banques centrales, etc.

Probleme resolu: eviter que le robot confonde volatilite structurelle et choc de news. Une news peut provoquer slippage, gaps, spread anormal et faux signaux.

Mode actuel:

- `ai_news_window.sh` ecrit `AI_NEWS.txt`;
- news proche => reduction defensive;
- calendrier indisponible/rate-limite => cache si possible; sinon prudence;
- jamais d'augmentation de risque sur calendrier absent.

Evolution souhaitable: au lieu de fuir toutes les news, creer un mode "post-news" mesure: attendre l'impulsion, verifier spread/ATR, utiliser TC pour les niveaux, puis trader une continuation ou un rejet avec lot reduit et sortie rapide.

### 5. FRED - donnees macro longues

Role: fournir une lecture macro plus lente: VIX, stress credit, regimes dollar, inflation/taux selon les series utilisees.

Probleme resolu: completer la vision court terme par un contexte de fond. Un signal technique n'a pas la meme qualite en regime de stress qu'en regime calme.

Mode actuel:

- `macro_live.sh` calcule un facteur global `AI_MACRO.txt`;
- `ai_regime.sh` donne a DeepSeek le contexte FRED;
- si FRED est absent ou incoherent, l'IA ne doit pas conclure a un calme total.

### 6. Scripts Python/Bash - ponts de donnees

Role: traduire le monde externe en fichiers simples que MT5 sait lire dans `Common/Files`.

Scripts principaux:

- `ai_news_window.sh` -> `AI_NEWS.txt`;
- `macro_live.sh` -> `AI_MACRO.txt`;
- `ai_regime.sh` -> `AI_RISK.txt`;
- `ai_pairs.sh` -> `AI_RISK_<PAIR>.txt` + raisons;
- `tc_signals.py`/`tc_signals.sh` -> `AI_TC_<PAIR>.txt`;
- `monitor.sh`/`monitor_multi.sh` -> PostgreSQL + Telegram.

Regle de coherence: ces scripts sont des traducteurs, pas des decideurs finaux. Ils fournissent des multiplicateurs/statuts; OMNI applique les limites et journalise.

### 7. PostgreSQL - carnet de bord scientifique

Role: stocker les signaux, trades, contextes, verdicts IA, news, resultats, comptes et metadonnees.

Probleme resolu: sortir de l'impression subjective. Si un mois plus tard on veut savoir si DeepSeek, TC, news ou FRED ont aide, PostgreSQL doit permettre de filtrer:

- par paire;
- par session;
- par raison d'entree;
- par statut TC/news/IA/macro;
- par lot final et risque final;
- par outcome;
- par drawdown traverse.

Sans cette base, impossible de progresser scientifiquement.

### 8. Telegram - alerte temps reel

Role: envoyer les evenements importants sur telephone: entree, sortie, blocage, erreur TC, verdict IA, etat du compte.

Probleme resolu: ne pas rester colle au VPS. Telegram est un systeme d'observation et d'alerte, pas une source de decision.

Correction appliquee: fallback de variables `TELEGRAM_TOKEN/TELEGRAM_CHAT` et `TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID`, erreurs curl loggees, timeframe reel dans les messages.

### 9. Gardes de securite - limites dures

Role: empecher le systeme de se ruiner meme si une brique externe se trompe.

Gardes actifs:

- `RiskPercentMax`: plafond final apres tous les multiplicateurs;
- drawdown depuis equity peak reel;
- perte journaliere;
- risque agrege ouvert;
- max trades/jour;
- max positions/symbole;
- stale guard IA/news/macro/TC;
- mode demo/reel explicite par `.set`.

Principe: les outils peuvent proposer, OMNI dispose, les gardes imposent.

## Synergie de decision

Cycle logique d'un signal:

1. OMNI detecte un signal technique sur une paire/timeframe.
2. OMNI calcule le contexte interne: regime, tendance, ADX, RSI, ATR, session, spread.
3. OMNI lit les fichiers-ponts externes: DeepSeek, news, macro, TC.
4. Chaque source recoit un statut: OK, absent, perime, invalide, off.
5. Le risque brut part de `RiskPercentBase`.
6. Les multiplicateurs s'appliquent seulement s'ils sont valides.
7. Une amplification doit etre confirmee par TC ou par alignement multi-timeframe.
8. Avec `StrictAmplifyAllGreen=true`, toute hausse au-dessus du risque brut est refusee si une brique active est absente, perimee, invalide, defensive ou contradictoire.
9. `RiskPercentMax` plafonne obligatoirement le risque final.
10. Le trade est pris, reduit, bloque ou journalise selon les garde-fous.
11. Le contexte complet est ecrit dans le CSV/PostgreSQL/Telegram.

Cas types:

| Situation | Comportement voulu |
|---|---|
| OMNI + TC + contexte macro + news calmes alignes | Lot normal, renforce, voire acceleration forte si toutes les conditions strictes sont vertes; toujours sous `RiskPercentMax`. |
| OMNI OK mais TC contredit | Reduction du lot; future evolution possible: blocage si contradiction forte sur support/resistance majeure. |
| OMNI OK mais news proche | Reduction defensive ou mode post-news specifique, pas de hausse aveugle. |
| OMNI OK mais FRED/DeepSeek indique stress | Reduction ou pause selon regime. |
| Source externe absente/perimee | Source ignoree, statut journalise, aucune hausse basee sur cette source. |
| Drawdown/perte journaliere/risque agrege depasse | Blocage dur, quelle que soit l'opinion IA/TC. |

Cette logique transforme un tas d'outils et d'IA en systeme coherent: chaque brique couvre une faille des autres. OMNI couvre la discipline d'execution; TC couvre les niveaux; DeepSeek couvre le contexte; FairEconomy couvre le calendrier; FRED couvre le fond macro; PostgreSQL couvre la preuve; Telegram couvre la surveillance; les gardes couvrent le risque de catastrophe.

### Acceleration forte sous conditions strictes

La demande utilisateur est conservee: le systeme peut accelerer fortement le risque quand tout est vraiment aligne. Le correctif ne supprime donc pas les multiplicateurs IA/news/macro/TC/streak, il impose seulement une condition de coherence avant de depasser `RiskPercentBase`.

Regle active dans `EA_OMNI.mq5`: OMNI calcule d'abord le risque brut, applique tous les multiplicateurs, puis calcule aussi `risk_def`, c'est-a-dire le risque brut avec uniquement les multiplicateurs defensifs conserves. Si `StrictAmplifyGreen()` refuse, `riskPct` revient a `risk_def` et non au risque brut; les reductions defensives ne sont donc plus perdues. Le contexte journalise `strict_cap=Y`.

Conditions exigees quand les modules sont actifs:

- EquityGuard ne reduit pas le risque;
- IA fichier ou embarquee OK et multiplicateur non defensif;
- news OK et multiplicateur non defensif;
- macro/FRED OK et multiplicateur non defensif;
- Trading Central OK, dans le meme sens que le trade, avec biais au moins `AmplifyConfirmTCMin`;
- MultiTF non defensif si active;
- streak sizing non defensif si actif;
- boost min-lot autorise au-dessus du risque brut seulement si ce meme feu vert strict est vrai;
- plafond final `RiskPercentMax` applique apres tout.

Resultat: l'acceleration forte n'est pas interdite, elle devient rare par construction. Elle ne peut plus venir d'un vieux fichier, d'une session TC expiree, d'un calendrier rate-limite, d'une IA neutre par defaut ou d'un simple boost technique de lot minimum.

## Patchs appliques

### EA_OMNI - risque final

- `RiskPercentMax` est maintenant un vrai plafond final dans la fonction active `CalculateLot`.
- Ordre de calcul applique:
  1. `rawRisk = RiskPercentBase`
  2. application des multiplicateurs `EquityGuard`, IA, news, streak, macro, MultiTF, TC
  3. controle `StrictAmplifyAllGreen`: si amplification mais contexte pas totalement vert, retour a `risk_def` pour conserver les reductions defensives
  4. confirmation directionnelle si amplification restante
  5. `riskPct = min(riskPct, RiskPercentMax)`
  6. boost min-lot seulement si le besoin reste `<= RiskPercentMax` et, en mode strict, si le contexte est totalement vert
  7. re-plafond final `riskPct = min(riskPct, RiskPercentMax)`
- Journalisation ajoutee dans `Context`: `risk_raw`, `risk_pre`, `risk_def`, `risk_final`, `risk_cap`, multiplicateurs, statuts externes, `strict_cap`, `confirm_cap`, `max_cap`.
- Log terminal ajoute: `OMNI|RISK_CAP|...` quand le strict all-green, une confirmation ou le plafond coupe le risque.
- Le nom legacy public `CalculateLotLegacyUnused` renvoie maintenant vers `CalculateLot`; l'ancien corps est isole sous `CalculateLotLegacyCodeUnused` et n'est pas appele.

### EA_OMNI - drawdown

- `GetDrawdownPercent()` n'utilise plus `HistorySelect` + balance courante + deals historiques.
- Nouvelle logique: drawdown courant depuis le pic reel d'equity du compte stocke dans `GlobalVariable` `EQPEAK.ACCOUNT`.
- Log terminal ajoute: `OMNI|DD|equity=... peak=... dd=... limit=...`.
- `Context` recoit aussi `dd_equity`, `dd_peak`, `dd_pct`, `dd_limit` lors des blocages DD.
- Le nom legacy public `GetDrawdownPercentLegacyUnused` renvoie maintenant vers `GetDrawdownPercent`; l'ancien corps est isole sous `GetDrawdownPercentLegacyCodeUnused` et n'est pas appele.

### EA_OMNI - IA/news/macro/Trading Central

- Donnee absente/perimee/invalide => multiplicateur neutre, aucune hausse de risque.
- Codes journalises:
  - IA: `AI_MISSING`, `AI_STALE`, `AI_INVALID`, `AI_OK`, `AI_OFF`, `AI_EMBEDDED`
  - News: `NEWS_MISSING`, `NEWS_STALE`, `NEWS_INVALID`, `NEWS_OK`, `NEWS_OFF`
  - Macro: `MACRO_MISSING`, `MACRO_STALE`, `MACRO_INVALID`, `MACRO_OK`, `MACRO_OFF`
  - TC: `TC_MISSING`, `TC_STALE`, `TC_INVALID`, `TC_OK`, `TC_LOG_ONLY`
- `TCConfMultiplierSafe()` n'amplifie jamais si `g_tcStatus != "TC_OK"`.
- `ComputeContext()` remet les statuts a zero par signal et logge les statuts externes.

### Scripts pont IA/news/TC

- `tools/ai_regime.sh`, `tools/ai_news_window.sh`, `tools/ai_pairs.sh`: ecriture atomique via `.tmp` puis `mv`.
- `tools/tc_signals.sh`: le daemon TC produit dans le conteneur `tc-scraper`, puis copie explicitement `AI_TC_*.txt` vers le Common Files du conteneur cible demo/forward.
- Objectif: aucun multiplicateur externe ne doit etre lu partiellement ni depuis le mauvais conteneur.

### Observabilite Postgres

- `infra/vps/trading-pg/schema.sql` et `migrate_multi_account.sql` portent maintenant les colonnes deja utilisees par les moniteurs:
  `account`, `ea_context`, `ai_verdict`, `ai_note`, `ai_risque`, `ai_reason`, `news_flag`, `news_events`.
- Cela corrige le risque d'echec silencieux des inserts/updates IA/news dans `forward_trades`.

### Compilation

- `tools/compile.ps1` attend mieux MetaEditor, lance la fenetre cachee, puis copie le `.ex5` recompile dans `src/`.
- Tous les `.mq5` dont le `.ex5` etait obsolete ont ete recompiles.

### Logs/backtests

- Ajout de `tools/rank_universal.py`.
- Il separe avant classement: `valid_backtests`, `diagnostics`, `families_rejected`, `forward_demo`.
- Il lit les formats recents EA_OMNI/EA_FOREX et les anciens journaux 34 colonnes.
- Par defaut il ecrit sur stdout et ne cree pas de rapport supplementaire.

### Secrets

- Ajout de `.gitignore` pour bloquer: `.claude/`, `*.har`, `monitor.env`, `.env`, storage states, cles privees, logs MT5 locaux.
- Les scripts de backtest qui contenaient un login/mot de passe en clair ont ete externalises vers:
  - `BT_LOGIN`
  - `BT_PASSWORD`
  - `BT_SERVER`
  - `BT_STANDARD_LOGIN`
  - `BT_STANDARD_SERVER`
- Aucun HAR ni historique `.claude` n'a ete supprime brutalement.

## Fichiers modifies

Sources et binaires:

- `src/EA_OMNI.mq5`
- `src/EA_OMNI.ex5`
- `src/EA_AG_TRADER.ex5`
- `src/EA_CHOCH_H4.ex5`
- `src/EA_FOREX.ex5`
- `src/EA_MEANREV.ex5`
- `src/EA_TREND.ex5`
- `src/EA_V1B.ex5`
- `src/EA_V5A_DIAG_FIXED2R.ex5`
- `src/EA_V5A_SYNERGY_TRADER.ex5`

Sets:

- `sets/SAFE_DEMO/EA_OMNI_SAFE_DEMO.set`
- `sets/RESEARCH_AGGRESSIVE/EA_OMNI_RESEARCH_AGGRESSIVE.set`
- `sets/USER_ACCEPTED_ADVANCED/EA_OMNI_USER_ACCEPTED_ADVANCED.set`
- `sets/USER_ACCEPTED_ADVANCED/EA_OMNI_VPS_FREQ_H1.set`
- `sets/EA_OMNI_ALL.set`
- `sets/EA_OMNI_AUTO.set`
- `sets/EA_OMNI_XAU.set`

Outils et infra:

- `.gitignore`
- `tools/compile.ps1`
- `tools/rank_universal.py`
- `tools/ai_regime.sh`
- `tools/ai_news_window.sh`
- `tools/ai_pairs.sh`
- `tools/macro_live.sh`
- `tools/tc_signals.sh`
- `tools/tc_signals.py`
- `tools/tc_fetch_pw.py`
- `infra/vps/mt5-monitor/monitor.sh`
- `infra/vps/mt5-monitor/monitor_multi.sh`
- `infra/vps/trading-pg/schema.sql`
- `infra/vps/trading-pg/migrate_multi_account.sql`

Scripts de backtest dont les secrets ont ete externalises:

- `tools/bench_8pairs.sh`
- `tools/breadth_oos.sh`
- `tools/breadth_test.sh`
- `tools/gold_h1_improve.sh`
- `tools/gold_oos.sh`
- `tools/intraday_test.sh`
- `tools/meanrev_oos.sh`
- `tools/ml_10y.sh`
- `tools/multipos_test.sh`
- `tools/news_filter_test.sh`
- `tools/phase2_probe.sh`
- `tools/portfolio_final.sh`
- `tools/portfolio_fix.sh`
- `tools/regime_test.sh`
- `tools/regime_grid_test.sh`
- `tools/run_zero_suite.sh`
- `tools/standard_scalp.sh`
- `tools/standard_retest.sh`
- `tools/scalp_test.sh`
- `tools/vps_choch_breadth.sh`
- `tools/vps_depth_probe.sh`

Effet externe MetaTrader: `tools/compile.ps1` a aussi deploye/compile les sources dans le dossier Experts du terminal:
`C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\53785E099C927DB68A545C249CDBCE06\MQL5\Experts`.

## Rapport de compilation

MetaEditor utilise: `C:\Program Files\MetaTrader 5 EXNESS\MetaEditor64.exe`

| Source | Binaire | Date source | Date ex5 apres compile | Statut |
|---|---|---:|---:|---|
| `EA_AG_TRADER.mq5` | `EA_AG_TRADER.ex5` | 2026-06-21 02:21:18 | 2026-06-27 21:12:56 | OK, 0 erreur, 0 warning |
| `EA_CHOCH_H4.mq5` | `EA_CHOCH_H4.ex5` | 2026-06-21 02:21:44 | 2026-06-27 21:12:59 | OK, 0 erreur, 0 warning |
| `EA_FOREX.mq5` | `EA_FOREX.ex5` | 2026-06-24 04:27:44 | 2026-06-27 21:13:02 | OK, 0 erreur, 0 warning |
| `EA_MEANREV.mq5` | `EA_MEANREV.ex5` | 2026-06-24 04:21:18 | 2026-06-27 21:13:05 | OK, 0 erreur, 0 warning |
| `EA_OMNI.mq5` | `EA_OMNI.ex5` | 2026-06-28 04:43:00 | 2026-06-28 04:47:29 | OK, 0 erreur, 0 warning |
| `EA_TREND.mq5` | `EA_TREND.ex5` | 2026-06-24 04:20:42 | 2026-06-27 21:13:08 | OK, 0 erreur, 0 warning |
| `EA_V1B.mq5` | `EA_V1B.ex5` | 2026-06-16 21:22:44 | 2026-06-27 21:13:12 | OK, 0 erreur, 0 warning |
| `EA_V5A_DIAG_FIXED2R.mq5` | `EA_V5A_DIAG_FIXED2R.ex5` | 2026-06-17 14:09:27 | 2026-06-27 21:13:15 | OK, 0 erreur, 0 warning |
| `EA_V5A_SYNERGY_TRADER.mq5` | `EA_V5A_SYNERGY_TRADER.ex5` | 2026-06-17 14:08:32 | 2026-06-27 21:13:18 | OK, 0 erreur, 0 warning |

Verification finale: les 38 sources `.mq5` de `src/` ont maintenant un `.ex5` present et non obsolete.

## Rapport coherence des `.set`

Familles creees:

| Famille | Fichier | Risque | Reelle/demo | Notes |
|---|---|---|---|---|
| `SAFE_DEMO` | `sets/SAFE_DEMO/EA_OMNI_SAFE_DEMO.set` | `RiskPercentBase=1`, `RiskPercentMax=1`, `MaxAggregateRiskPct=4`, DD 12 | `AllowDemoOnly=true` | Conserve IA/news/macro en defensif; TC log-only; `StrictAmplifyAllGreen=true`. |
| `RESEARCH_AGGRESSIVE` | `sets/RESEARCH_AGGRESSIVE/EA_OMNI_RESEARCH_AGGRESSIVE.set` | `RiskPercentBase=5`, `RiskPercentMax=10`, `MaxAggregateRiskPct=30`, DD 50 | `AllowDemoOnly=true` | Recherche aggressive/demo; IA/news/TC peuvent augmenter si donnees fraiches, valides et all-green. |
| `USER_ACCEPTED_ADVANCED` | `sets/USER_ACCEPTED_ADVANCED/EA_OMNI_USER_ACCEPTED_ADVANCED.set` | `RiskPercentBase=3`, `RiskPercentMax=20`, `MaxAggregateRiskPct=20`, DD 30 | `AllowDemoOnly=false` | Reel explicitement possible si ce set est charge; toutes les hausses restent all-green, plafonnees et journalisees. |

Sets OMNI existants conserves:

| Fichier | Lecture coherence | Risque visible |
|---|---|---|
| `sets/EA_OMNI_ALL.set` | Nom ambigu: correspond a une famille avancee/legacy, pas a SAFE. | base 2, max 20, aggregate 40, DD 99, TC on, IA peut augmenter seulement si all-green strict. |
| `sets/EA_OMNI_AUTO.set` | Auto agressif/research. Nom coherent sur strategie auto mais pas sur niveau de risque. | base 3, max 20, DD 30, max trades 10, TC on, IA peut augmenter seulement si all-green strict. |
| `sets/EA_OMNI_XAU.set` | XAU specifique avance. | base 1, max 20, DD 99, acceleration all-green stricte. |

Conclusion `.set`: les nouvelles familles correspondent a leur nom. Les sets racine historiques sont conserves mais doivent etre traites comme legacy/advanced, pas comme SAFE.

## Trading Central / News / IA - cablage

- `EA_OMNI` bloque tout multiplicateur externe haussier si fichier absent, stale ou invalide.
- `tc_signals.sh` corrige le cablage conteneur: production dans `tc-scraper`, copie atomique vers conteneur cible.
- `ai_regime.sh`, `ai_news_window.sh`, `ai_pairs.sh` ecrivent atomiquement.
- Les statuts `TC_MISSING`, `NEWS_STALE`, `AI_STALE`, etc. sont imprimes et inclus dans `Context`.

Point restant: le fetch Trading Central direct depuis le VPS depend encore de la session Exness/Recognia et de Cloudflare. Si le scraper VPS ne produit rien, l'EA neutralise TC et journalise le statut au lieu d'augmenter le risque. Le workflow local `tc_fetch_pw.py` contourne ce blocage operationnellement en poussant des fichiers `AI_TC_*.txt` frais depuis l'IP residentielle du PC utilisateur, sans stocker les cookies dans le repo.

## Logs et backtests

Execution de controle:

```text
CSV_CLASSIFICATION
valid_backtests;168
diagnostics;31
families_rejected;138
forward_demo;0

VALID_BACKTEST_RANKING
1;146 trades;win 32.2;net 71.69;PF 1.22;logs\runs\EA_AG_SESSION_FILTER_USDJPYm_H1_dep1000_20250601_20260601.csv
2;229 trades;win 38.0;net 6.36;PF 1.01;logs\runs\EA_AG_GBPUSDm_H1_dep1000_20250601_20260601.csv
```

Ancien risque: `tools/rank_results.ps1` suppose un vieux format fixe 34 colonnes et peut melanger des familles. Nouveau chemin recommande: `python tools\rank_universal.py --top 20`.

## Audit secrets

Fichiers/classes sensibles identifies:

| Zone | Statut |
|---|---|
| `mcool_report/my.exness.com.har` | Tres sensible: HAR Exness/Recognia, cookies/session/tokens. 10.05 MB, 435 hits auth/session/token-like. |
| `mcool_report/my.exness.com_suite.har` | Tres sensible: HAR Exness/Recognia. 1.09 MB, 170 hits auth/session/token-like. |
| `.claude/` | Tres sensible: 214 fichiers, 54.8 MB; 130 fichiers avec hits secret-like/session/IP/account/email. |
| `docs/DEPLOY_VPS_FORWARD.md` | Contient IP VPS, compte demo, procedure d'acces, references a mots de passe. |
| `infra/vps/monitor.env.example` | Exemple seulement, mais mentionne les noms de secrets et cookies attendus. |
| `tools/*.sh` anciens | Plusieurs scripts contenaient un login/mot de passe en clair; corrige vers variables d'environnement. |

Procedure de nettoyage recommandee:

1. Rotater immediatement les mots de passe Exness demo/backtest qui ont ete presents en clair dans les scripts.
2. Revoquer/renouveler les sessions Exness/Recognia capturees dans les HAR.
3. Regenerer les tokens Telegram/DeepSeek/FRED si une valeur reelle a ete collee dans `.claude`, un HAR ou un log.
4. Garder les valeurs reelles uniquement dans `monitor.env` local/VPS avec permissions strictes.
5. Ne pas versionner `.claude/`, HAR, storage states, `.env`, cles privees.
6. Si un depot Git est initialise plus tard, nettoyer l'historique avec un outil type `git filter-repo` avant push public/prive partage.

## Verifications effectuees

- `EA_OMNI.mq5`: compile MetaEditor OK, 0 erreur, 0 warning.
- Tous les `.mq5` obsoletes: recompiles OK, 0 erreur, 0 warning.
- Verification finale: aucun `.ex5` obsolete dans `src/`.
- `python tools\rank_universal.py --top 5`: OK.
- `python -m py_compile tools\rank_universal.py`: OK.
- Recherche des secrets exacts retires des scripts: plus de `7Exnesscool`, `Login=81676671`, `Login=436237293` hors HAR/logs/reports/.claude exclus.

Verification non faite:

- `bash -n` local impossible dans cette session Windows, mais verification `bash -n` effectuee sur les scripts actifs du VPS.
- Aucun forward/demo live run marche ouvert lance apres patch; le marche etait ferme et l'EA n'a pas ete attache volontairement.

## Risques restants

- Le set `USER_ACCEPTED_ADVANCED` permet le reel (`AllowDemoOnly=false`) par choix explicite. Il doit etre charge volontairement et surveille.
- Les anciens corps legacy restent lisibles sous `LegacyCodeUnused`, mais les noms legacy publics critiques renvoient maintenant vers les fonctions securisees; le chemin actif ne les appelle pas.
- `UseEmbeddedAI=true` depend d'un WebRequest live et d'un cache; le chemin fichier est mieux controle par stale guard.
- Trading Central reste fragile: session Exness/Recognia, schema de detail TC, Cloudflare/cookies et fraicheur du scraper.
- Le classement universel separe les familles, mais ne prouve pas une edge; les petits echantillons restent a ignorer.
- `.gitignore` empeche les futurs ajouts, mais ne retire pas les secrets deja presents des dossiers locaux ni d'un eventuel historique Git.
- L'acceleration forte du risque est possible par choix utilisateur, mais seulement sous `StrictAmplifyAllGreen=true` et toujours sous `RiskPercentMax`; elle reste a mesurer en forward/demo avant tout passage reel.
- Aucune IA, news ou Trading Central ne peut garantir zero trade perdant; le moteur garantit maintenant le plafond, la neutralisation des donnees invalides et la tracabilite.

## Addendum VPS OMNI - 2026-06-27

Objectif traite: ameliorer `EA_OMNI` sur le VPS `vps-mt5` pour un mode demo plus frequent, mieux cable a l'IA/news/macro/Trading Central, sans retirer les options avancees acceptees par l'utilisateur.

### Patchs appliques apres audit

Fichiers locaux modifies:

| Fichier | Modification |
|---|---|
| `src/EA_OMNI.mq5` | Ajout `AutoFallbackSignals`; en `Strategy=5`, l'AUTO peut essayer Trend, MeanRev, Scalp puis CHoCH si le detecteur principal ne donne rien. Ajout log `NO_SIGNAL`. Suppression de la double lecture TC (`TCBias()` puis `TCBiasSafe()`); seul `TCBiasSafe()` reste actif. Ajout `StrictAmplifyAllGreen`, `StrictAmplifyGreen()`, `DefensiveRisk()` et trace `risk_def/strict_cap`: l'acceleration au-dessus de `RiskPercentBase`, y compris boost min-lot, exige que les briques actives soient fraiches, valides, non defensives et alignees; si ce n'est pas le cas, les reductions defensives sont conservees. Les wrappers legacy critiques renvoient vers les chemins securises. |
| `src/EA_OMNI.ex5` | Recompile apres patch OMNI. |
| `sets/USER_ACCEPTED_ADVANCED/EA_OMNI_VPS_FREQ_H1.set` | Set VPS H1 oriente frequence, maintenant `SHADOW_READY`: `AllowDemoOnly=true`, `DiagnosticOnly=true`, `Strategy=5`, `AutoFallbackSignals=true`, `RiskPercentBase=2`, `RiskPercentMax=8`, `MaxDailyLossPercent=8`, `MaxDrawdownPercent=25`, `UseAIRisk/UseMacro/NewsSizing/UseTCConfluence=true`, `MultiTFMode=0`, `MaxTradesPerDay=12`, `StrictAmplifyAllGreen=true`. |
| `infra/vps/mt5-monitor/monitor.sh` | Telegram robuste avec fallback `TELEGRAM_TOKEN/CHAT` et `TELEGRAM_BOT_TOKEN/CHAT_ID`; JSON DeepSeek construit via Python; timeframe reel dans les alertes; skip propre des conteneurs absents. |
| `infra/vps/mt5-monitor/monitor_multi.sh` | Meme durcissement Telegram/JSON IA/timeframe reel pour le multi-compte. |
| `tools/ai_pairs.sh` | Prompt IA par paire renforce; integration statut/biais TC; modele par defaut `deepseek-chat`; cache calendrier; cap automatique a `1.0` si TC/news/FRED absent, perime ou invalide. |
| `tools/ai_regime.sh` | Prompt macro defensif renforce, temperature 0, Telegram fallback. |
| `tools/ai_news_window.sh` | Cache calendrier; si calendrier absent/rate-limite et aucun cache valide, multiplicateur prudent `0.8` au lieu de faux calme `1.0`. |
| `tools/macro_live.sh` | Ecriture atomique `AI_MACRO.txt`; Telegram fallback. |
| `tools/tc_signals.sh` | Recable vers le conteneur `tc-scraper` au lieu de `mt5-backtest`, puis copie atomique des `AI_TC_*.txt` vers le Common Files MT5. |
| `tools/tc_signals.py` | Paires TC elargies a 8 symboles; parsing SSE imbrique `journey/intraday/shortTerm`; mapping `attractive/unattractive`; version copiee dans `/opt/mt5-monitor` et `tc-scraper`. |
| `tools/tc_fetch_pw.py` | Fetch TC local/residentiel: support `TC_HEADLESS=0`, capture token TC `logs/v3`, fallback bearer/query token, parsing SSE imbrique, push atomique `AI_TC_*.txt` vers le VPS. |

### Deploiement VPS effectue

Sauvegardes:

- Host: `/opt/mt5-monitor/backup-20260627205103`
- Conteneur MT5 demo: `/tmp/omni_backup_20260627205103`

Fichiers deployes sur `vps-mt5`:

| Cible VPS | Statut |
|---|---|
| `/opt/mt5-monitor/monitor.sh` | remplace, `bash -n` OK |
| `/opt/mt5-monitor/monitor_multi.sh` | remplace, `bash -n` OK |
| `/opt/mt5-monitor/ai_pairs.sh` | remplace, `bash -n` OK |
| `/opt/mt5-monitor/ai_regime.sh` | remplace, `bash -n` OK |
| `/opt/mt5-monitor/ai_news_window.sh` | remplace, `bash -n` OK |
| `/opt/mt5-monitor/macro_live.sh` | remplace, `bash -n` OK |
| `/opt/mt5-monitor/tc_signals.sh` | remplace, `bash -n` OK |
| `/opt/mt5-monitor/tc_signals.py` | copie documentaire |
| `/opt/mt5-monitor/sets/EA_OMNI_VPS_FREQ_H1.set` | ajoute |
| `/opt/mt5-monitor/monitor.env` | `TC_PAIRS` elargi et quote; `JOURNALS` inclut `EA_OMNI_VPS_FREQ_H1.csv:OMNI_H1` |
| `tc-scraper:/data/tc_signals.py` | remplace, `python -m py_compile` OK |
| `metatrader-5-umed-mt5-1:/config/.wine/drive_c/Program Files/MetaTrader 5/MQL5/Experts/EA_OMNI.ex5` | remplace |
| `metatrader-5-umed-mt5-1:/config/.wine/drive_c/Program Files/MetaTrader 5/MQL5/Experts/EA_OMNI.mq5` | remplace |
| `metatrader-5-umed-mt5-1:/config/.wine/drive_c/Program Files/MetaTrader 5/MQL5/Presets/EA_OMNI_AUTO.set` | remplace par le profil VPS H1 |
| `metatrader-5-umed-mt5-1:/config/.wine/drive_c/Program Files/MetaTrader 5/MQL5/Presets/EA_OMNI_VPS_FREQ_H1.set` | ajoute |
| `metatrader-5-umed-mt5-1:/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EA_OMNI_VPS_FREQ_H1.set` | ajoute |

### Compilation et validations

| Controle | Resultat |
|---|---|
| `powershell -ExecutionPolicy Bypass -File tools\compile.ps1 -Source src\EA_OMNI.mq5` | OK, 0 erreur, 0 warning; dernier run apres `DefensiveRisk/risk_def` OK |
| `python -m py_compile tools/tc_fetch_pw.py tools/tc_signals.py tools/rank_universal.py` | OK |
| VPS `bash -n` scripts actifs | OK |
| VPS `tc-scraper python -m py_compile /data/tc_signals.py` | OK |
| Test Telegram via API | OK (`TELEGRAM_OK`, message de smoke test envoye) |
| Test Gmail/SMTP | OK (`SMTP_OK`, email de smoke test envoye) |
| `ai_news_window.sh` | OK, `AI_NEWS=1.0` au dernier run |
| `macro_live.sh` | OK, `AI_MACRO=0.8`, regime NEUTRE |
| `ai_regime.sh` | OK, `AI_RISK=0.85`, regime NEUTRAL |
| `ai_pairs.sh` | OK, fichiers par paire ecrits; aucune paire > `1.0` quand TC/news sont incomplets ou perimes |
| `tc_signals.sh` | Script VPS OK mais bloqué par Cloudflare/session Exness; workflow local `tc_fetch_pw.py` OK et fichiers `AI_TC_*.txt` pousses |
| Redemarrage `metatrader-5-umed-mt5-1` | OK; `terminal64.exe` relance |
| Dernier redeploiement strict all-green | Source, binaire et preset recopies sur VPS sans attache EA forcee |

Etat MT5 apres redemarrage:

```text
21:05:24 authorized on Exness-MT5Trial9
21:05:25 terminal synchronized
21:05:25 trading has been enabled - hedging mode
0 positions, 0 orders
```

### Trading Central

Correction effectuee: `tc_signals.sh` utilise maintenant `tc-scraper`, qui contient Playwright et le profil `/data/tc_profile`.

Resultat du run:

```text
[tc_signals] aucun appel fibi capte (session Exness expiree ?) -> relancer tc_login.py
[tc_signals] 0 signal -> rien ecrit (EA neutralise via AIStaleGuard).
```

Action lancee: `tc_login.py` a ete demarre dans `tc-scraper` pour 30 minutes avec Chromium visible. Le dernier controle sans attache n'a plus affiche de processus `tc_login/chromium`, donc la fenetre est probablement expiree. Acces attendu via tunnel SSH lors du prochain rafraichissement:

```text
ssh -L 6080:127.0.0.1:6080 vps-mt5
http://127.0.0.1:6080/vnc.html
```

Apres connexion Exness + 2FA dans noVNC et ouverture de la page Analyst Views, relancer:

```text
ssh vps-mt5 "/opt/mt5-monitor/tc_signals.sh"
```

Etat initial avant reconnexion locale: les anciens `AI_TC_*.txt` etaient perimes et l'EA les neutralisait (`TC_STALE`/`TC_MISSING` selon le symbole). Etat corrige dans la section suivante: fichiers TC frais pousses depuis le PC local.

### Reconnexion TC locale - 2026-06-28

Constat: le challenge Cloudflare tourne en boucle dans le conteneur VPS `tc-scraper`, meme avec Playwright/noVNC et validation manuelle. Ce comportement correspond a l'IP datacenter du VPS. La solution appliquee ne contourne pas Cloudflare: elle utilise la session locale du PC utilisateur, donc une IP residentielle, puis pousse uniquement les fichiers-ponts `AI_TC_*.txt` vers le VPS.

Workflow applique:

1. Lancement local de `tools/tc_login.py` avec le profil persistant `C:\Users\hp\tc_profile`.
2. Connexion Exness + switch de domaine vers `my.ex-markets.pro`.
3. Chargement local des Vues techniques / Analyst Views.
4. Execution locale de `tools\tc_fetch_pw.py` en mode visible: `TC_HEADLESS=0`.
5. Capture du token Trading Central emis par `api.tradingcentral.com/logs/v3?token=...` quand la page ne declenche plus automatiquement `fibi`.
6. Appels directs `fibi/v2/trading-strategies/stream` pour les 8 paires.
7. Push atomique vers `metatrader-5-umed-mt5-1:/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/AI_TC_<SYM>.txt`.

Correctifs appliques:

- `tools/tc_fetch_pw.py`: support `TC_HEADLESS=0`, capture du token TC `logs/v3`, fallback `fibi` par bearer/query token, parsing des SSE imbriques `journey/intraday`, ecriture atomique VPS, mapping `attractive` comme confluence forte.
- `tools/tc_signals.py`: meme parsing imbrique et mapping `attractive/unattractive`; copie de cohérence sur `/opt/mt5-monitor/tc_signals.py` et `tc-scraper:/data/tc_signals.py`.

Derniere collecte locale poussee vers le VPS:

| Fichier | Biais TC | Lecture |
|---|---:|---|
| `AI_TC_XAUUSD.txt` | `+0.900` | TC bullish, RR attractive |
| `AI_TC_EURUSD.txt` | `-0.100` | TC bearish mais RR unfavorable, donc faible |
| `AI_TC_USDJPY.txt` | `+0.900` | TC bullish, RR attractive |
| `AI_TC_GBPUSD.txt` | `-0.900` | TC bearish, RR attractive |
| `AI_TC_USDCHF.txt` | `+0.900` | TC bullish, RR attractive |
| `AI_TC_AUDUSD.txt` | `-0.900` | TC bearish, RR attractive |
| `AI_TC_USDCAD.txt` | `+0.100` | TC bullish mais RR unfavorable, donc faible |
| `AI_TC_NZDUSD.txt` | `-0.900` | TC bearish, RR attractive |

Verification VPS:

- 8 fichiers `AI_TC_*.txt` presents dans `Common/Files`.
- Aucun fichier temporaire `AI_TC_*.tmp` ou `AI_TC_*.txt.tmp` restant.
- Hash `tools/tc_signals.py` local = `/opt/mt5-monitor/tc_signals.py` = `tc-scraper:/data/tc_signals.py`: `43d58e43ada3a6f50d3306886ccec54d120ed758e6dbcf2339a2a9a440a6c78c`.
- Hash local `tools/tc_fetch_pw.py`: `254aecf4aae8fd4937dab6ef6535a75d93e4f93d930cee78f1f99db0af5017fc`.

Effet sur OMNI: tant que ces fichiers restent sous la limite de fraicheur (`AIStaleMaxHours`), `TCBiasSafe()` peut retourner `TC_OK`. Une confluence TC forte peut confirmer la direction et participer a `StrictAmplifyAllGreen`; une contradiction TC reduit le lot selon `TCContraMult`; une peremption future redeviendra `TC_STALE` et neutralisera la hausse de risque.

Regle d'exploitation: les cookies/profils restent locaux et ne doivent pas etre commits. Pour rafraichir TC apres expiration de session, relancer localement:

```powershell
$env:TC_HEADLESS="0"
python tools\tc_fetch_pw.py
Remove-Item Env:\TC_HEADLESS
```

Si le profil local expire completement, relancer d'abord `python tools\tc_login.py`, passer Exness/2FA/domain switch, fermer Chromium pour sauvegarder, puis relancer `tc_fetch_pw.py`.

### Points de controle critiques

- Le profil H1 vise une frequence plus elevee, mais ne peut pas garantir 3 trades/jour: le marche etait ferme et aucun signal live ne peut etre valide le samedi 2026-06-27.
- Le binaire et le preset sont deployes, mais l'attache effective de l'EA a un chart n'est pas prouvee: il n'y a pas de log `MQL5/logs/20260627.log` ni de ligne `CHOCH|INIT_OK` apres redemarrage. Aucune attache ne doit etre forcee tant que l'utilisateur veut d'abord rendre OMNI parfait.
- Le conteneur affiche un avertissement `mt5linux server` sur le port 8001, mais `terminal64.exe` tourne et le terminal est autorise. A surveiller si des scripts Python dependants de `mt5linux` sont utilises.
- Le fournisseur calendrier FairEconomy a repondu `Rate Limited` pendant les tests. Les scripts utilisent maintenant un cache et deviennent prudents en absence de JSON valide.
- Les modules IA/TC/news peuvent aider a exploiter les contextes, y compris volatils. L'acceleration forte est autorisee seulement quand `StrictAmplifyAllGreen=true` valide toutes les briques actives; `RiskPercentMax`, DD, perte journaliere et risque agrege restent les controles finaux.

### Controle sans attache - dernier etat VPS

Controle realise sans attacher OMNI a un chart:

| Element | Etat constate |
|---|---|
| `tc-scraper` | Up |
| `metatrader-5-umed-mt5-1` | Up; `terminal64.exe` tourne |
| `mt5-backtest-mt5-1` | Up |
| `trading-pg-db-1` | Up |
| Scripts `/opt/mt5-monitor/*.sh` actifs | `bash -n` OK |
| `tc-scraper:/data/tc_signals.py` | `python -m py_compile` OK |
| MT5 demo | terminal lance; pas de log MQL5 du jour, donc pas d'attache EA prouvee |
| `AI_NEWS.txt` | present, derniere valeur observee `1.0`; age controle environ 5 min |
| `AI_MACRO.txt` | present, derniere valeur observee `0.8`; age controle environ 65 min |
| `AI_RISK.txt` | present, derniere valeur observee `0.85`; rafraichi par `ai_regime.sh` |
| `AI_RISK_<PAIR>.txt` | presents; valeurs defensives/neutralisees quand TC/news incomplets |
| `AI_TC_*.txt` | presents et rafraichis par workflow local `tc_fetch_pw.py`; valeurs dernier controle: XAUUSD `0.900`, EURUSD `-0.100`, USDJPY `0.900`, GBPUSD `-0.900`, USDCHF `0.900`, AUDUSD `-0.900`, USDCAD `0.100`, NZDUSD `-0.900`; VPS direct reste bloque par Cloudflare |
| `EA_OMNI_VPS_FREQ_H1.set` | present dans `Common/Files` et `MQL5/Presets`; `AllowDemoOnly=true`, `DiagnosticOnly=true` |

Conclusion de controle: la plomberie IA/news/macro/monitoring fonctionne sans attache. Trading Central est frais via workflow local; le bloc restant avant execution reste l'attache volontaire d'OMNI quand le moteur sera juge pret, plus l'automatisation/monitoring de la fraicheur TC.

### Concordance local/VPS

Controle de hashes SHA-256 effectue apres les derniers patchs et redeploiement shadow:

| Composant | Resultat |
|---|---|
| `/opt/mt5-monitor/ai_pairs.sh` | identique a `tools/ai_pairs.sh` |
| `/opt/mt5-monitor/ai_regime.sh` | identique a `tools/ai_regime.sh` |
| `/opt/mt5-monitor/ai_news_window.sh` | identique a `tools/ai_news_window.sh` |
| `/opt/mt5-monitor/macro_live.sh` | identique a `tools/macro_live.sh` |
| `/opt/mt5-monitor/tc_signals.sh` | identique a `tools/tc_signals.sh` |
| `tc-scraper:/data/tc_signals.py` | identique a `tools/tc_signals.py` |
| `metatrader-5-umed-mt5-1:/.../Experts/EA_OMNI.mq5` | identique a `src/EA_OMNI.mq5` |
| `metatrader-5-umed-mt5-1:/.../Experts/EA_OMNI.ex5` | identique a `src/EA_OMNI.ex5` |
| `metatrader-5-umed-mt5-1:/.../Presets/EA_OMNI_VPS_FREQ_H1.set` | identique au set local |
| `metatrader-5-umed-mt5-1:/.../Presets/EA_OMNI_AUTO.set` | identique au set VPS H1, volontairement remplace |
| `metatrader-5-umed-mt5-1:/.../Common/Files/EA_OMNI_VPS_FREQ_H1.set` | identique au set local |

Hashes exacts du dernier controle:

| Fichier | SHA-256 |
|---|---|
| `src/EA_OMNI.mq5` et VPS Experts | `e8e6ce9a969953b99ede180e563b80204f566fba4d1d6010fccceac98b232c2e` |
| `src/EA_OMNI.ex5` et VPS Experts | `3bc0cae9bf288981875b46b2a1fb0ee9f4cb954f4d02249f3563405f0b213eaa` |
| `sets/USER_ACCEPTED_ADVANCED/EA_OMNI_VPS_FREQ_H1.set`, VPS Presets, `EA_OMNI_AUTO.set` VPS et Common Files | `57c2848079f8996589c0eb6c2f0b2ba279f11f6b3323bb14000fd0d33fc20c52` |

Controle texte distant: `AllowDemoOnly=true`, `DiagnosticOnly=true` et `StrictAmplifyAllGreen=true` sont presents dans le preset VPS; l'input strict existe dans `EA_OMNI.mq5`, et `risk_def`, `strict_cap`, `confirm_cap`, `max_cap` sont presents dans `g_riskCtx`.

Conclusion: les correctifs locaux critiques sont bien ceux qui tournent ou sont disponibles sur le VPS. Le point restant est l'attache volontaire d'OMNI en shadow sur les graphiques, pas le deploiement.

### Maturite actuelle des modules

| Module | Niveau actuel | Ce qui est OK | Ce qui manque avant confiance forte |
|---|---|---|---|
| `EA_OMNI` moteur | Pret pour shadow, pas encore attache execution | Compile, risque plafonne, DD corrige, contexte journalise, profil H1 pret, acceleration stricte all-green active | Attache volontaire en `DiagnosticOnly=true`, observation marche ouvert |
| DeepSeek macro | Fonctionnel | `AI_RISK.txt` ecrit, prompt defensif, valeur recente observee | Suivi des couts/API, mesure live par regime |
| DeepSeek par paire | Fonctionnel prudent | `AI_RISK_<PAIR>.txt` ecrits, cap a 1.0 si donnees externes faibles | Meilleure qualite calendrier/TC pour permettre renforts justifies |
| FairEconomy | Degrade mais controle | Cache ajoute, rate-limit gere prudemment | Source secondaire ou miroir calendrier pour eviter dependance unique |
| FRED/macro | Fonctionnel | `AI_MACRO.txt` ecrit, stress macro lu | Ajouter plus de series utiles par paire/pays |
| Trading Central | Fonctionnel via fetch local; VPS direct fragile | `AI_TC_*.txt` frais pousses depuis le PC local, parser nested SSE corrige, neutralisation si stale | Automatiser rafraichissement local/residentiel, archivage niveaux, watchdog `TC_STALE` |
| PostgreSQL | Structure prete | Tables/vues et moniteurs compatibles | Feature store signal par signal plus complet |
| Telegram | Fonctionnel | Test API OK, fallback variables, erreurs loggees | Alertes de sante planifiees: TC stale, calendrier rate-limite, fichier-pont stale |
| Gmail/SMTP | Fonctionnel | Test SMTP OK via `monitor.env`; digest scripts compatibles Gmail | Surveiller quotas SMTP et passer par n8n/dashboard plus tard |
| Backtests | Limites reconnues | Utiles pour non-regression/plomberie | Ne doivent plus valider seuls IA/TC/news |

### Etat operationnel pour attache shadow

Etat final de cette passe:

- `EA_OMNI.mq5` et `EA_OMNI.ex5` sont recompiles, deployes et verifies par hash dans `metatrader-5-umed-mt5-1`.
- Le preset VPS a ete force en shadow: `AllowDemoOnly=true`, `DiagnosticOnly=true`.
- Sur le VPS, `EA_OMNI_AUTO.set` est une copie du preset shadow `EA_OMNI_VPS_FREQ_H1.set`.
- Les donnees IA/TC existent et sont fraiches au dernier controle; si elles deviennent absentes/perimees, OMNI journalise `AI_STALE`, `NEWS_STALE`, `MACRO_STALE` ou `TC_STALE` et n'utilise pas ces donnees pour amplifier.
- Telegram et Gmail/SMTP ont ete testes sans exposer les secrets.
- Conteneurs observes actifs: `metatrader-5-umed-mt5-1`, `tc-scraper`, `mt5-backtest-mt5-1`, `trading-pg-db-1`, `traefik-plnz-traefik-1`, `n8n-u8fj-n8n-1`.

Instruction d'attache immediate: charger `EA_OMNI` avec `EA_OMNI_VPS_FREQ_H1.set` ou `EA_OMNI_AUTO.set` sur le VPS. Le mode attendu dans les logs est `diag=Y`; aucun ordre ne doit etre envoye tant que `DiagnosticOnly=true`. Les traces attendues sont `OBS_SIGNAL`, `DIAG_NO_ORDER`, `NO_SIGNAL` et le contexte `risk_raw/risk_def/risk_final`.

Limite connue non maquillee: le blocage "TC oppose fortement + prix sur zone majeure" n'est pas encore complet, car le pont EA lit aujourd'hui un biais numerique `AI_TC_<PAIR>.txt`, pas encore les niveaux prix TC detailles. Le comportement actuel reduit deja une contradiction TC via `TCContraMult` et bloque l'amplification si TC est absent, perime, invalide ou contradictoire. Le blocage sur zone majeure doit etre ajoute apres creation d'un fichier-pont de niveaux TC, sans inventer de niveaux.

## Solutions qui font avancer le projet

Ces actions renforcent le systeme sans le freiner ni supprimer les outils avances.

### 1. Mode shadow scientifique avant attache reelle

Objectif: verifier OMNI complet sans prendre de positions.

Implementation proposee:

- attacher OMNI uniquement en `DiagnosticOnly=true` sur les paires cibles;
- journaliser tous les signaux avec `Context` complet;
- garder DeepSeek/TC/FairEconomy/FRED actifs;
- stocker les signaux dans PostgreSQL;
- comparer ce que le trade aurait fait avec les statuts externes du moment.

Avantage: on teste la vraie synergie live, pas un backtest incapable de reproduire TC/session/news/API.

### 2. Feature store PostgreSQL

Ajouter une table ou vue qui capture a chaque signal:

- valeurs brutes `AI_RISK`, `AI_RISK_PAIR`, `AI_MACRO`, `AI_NEWS`, `AI_TC`;
- statuts `AI_OK/STALE/MISSING`, `TC_OK/STALE/MISSING`, etc.;
- age de chaque fichier-pont;
- spread, ATR, ADX, RSI, session, regime OMNI;
- raison d'entree et famille strategique;
- risk_raw, risk_pre, risk_final, risk_cap, strict_cap, confirm_cap, max_cap;
- resultat theorique ou reel.

Avantage: on pourra prouver si TC, DeepSeek ou news ameliorent vraiment le systeme sans faire confiance aux backtests.

### 3. Trading Central resiliency

Ne pas abandonner TC. Le rendre robuste:

- cron de controle toutes les heures: si `AI_TC_*.txt` > 6h, envoyer Telegram `TC_STALE`;
- commande de relance login guidee: tunnel noVNC + `tc_login.py`;
- archive des niveaux TC dans PostgreSQL (`TC_VIEWS.jsonl` -> table);
- verification schema: si TC change son format, le script echoue proprement et n'ecrit pas de faux biais;
- plus tard: separer biais directionnel et niveaux prix, pas seulement un score `-1..+1`.

Avantage: TC reste la grille de niveaux, mais ne devient jamais un point de rupture silencieux.

### 4. Mode exploitation des periodes dangereuses

Ne pas seulement fuir les periodes dangereuses. Creer un mode dedie:

- pre-news: reduction ou attente, pas d'entree impulsive avant annonce;
- pendant news: blocage si spread/ATR anormal;
- post-news: apres un delai court, autoriser seulement breakout/retest confirme;
- utiliser TC pour supports/resistances et objectifs;
- lot reduit au depart, puis renfort possible seulement si `StrictAmplifyAllGreen` reste vert; trailing plus reactif, sortie rapide si retour violent;
- tout sous `RiskPercentMax`, DD et perte journaliere.

Avantage: le robot peut profiter de la volatilite sans confondre opportunite et chaos.

### 5. Contradiction TC forte

Ajouter un mode optionnel:

- TC faible/neutre: aucun effet;
- TC oppose legerement: lot reduit;
- TC oppose fortement + prix sur zone majeure: blocage;
- TC aligne fortement + contexte macro/news OK: autorisation d'un renfort limite.

Avantage: OMNI ne trade plus "dans le vide" des prix; il tient compte des zones cles.

### 6. Gouvernance des sets

Conserver les sets agressifs mais les rendre explicites:

- `SAFE_DEMO`: pour verifier plomberie;
- `RESEARCH_AGGRESSIVE`: pour apprendre vite en demo;
- `USER_ACCEPTED_ADVANCED`: pour choix utilisateur assume;
- `VPS_FREQ_H1`: pour forward/demo H1 frequente, pas pour reel non surveille.

Avantage: on n'interdit pas les options avancees, on sait simplement ce qui est charge.

### 7. Tableau de bord decisionnel

Construire une vue simple depuis PostgreSQL:

- trades/signaux par jour;
- taux de win par regime;
- impact TC aligne vs contradictoire;
- impact news proche vs calme;
- impact DeepSeek risk-off/risk-on;
- drawdown par semaine;
- erreurs de donnees externes;
- age des fichiers-ponts.

Avantage: les decisions d'amelioration deviennent factuelles.

### 8. Definition de "pret a attacher"

Avant d'attacher OMNI pour execution, exiger:

- TC reconnecte ou mode degrade clairement accepte;
- scripts externes OK pendant au moins une session ouverte;
- PostgreSQL recoit les signaux shadow;
- Telegram alerte les erreurs;
- `RiskPercentMax` visible dans les logs;
- aucun fichier-pont stale non journalise;
- profil `.set` choisi explicitement;
- marche ouvert et spread normal.

Ce n'est pas un frein: c'est la checklist qui evite de lancer un systeme puissant avec une brique muette.

## Plan d'action immediat sans attache execution

Objectif: faire avancer OMNI vers le robot autonome coherent sans l'attacher en execution avant que les briques soient stables.

### Phase A - stabiliser les donnees externes

1. Maintenir le rafraichissement Trading Central via `tc_fetch_pw.py` local/residentiel; ne pas compter sur le VPS direct tant que Cloudflare boucle.
2. Ajouter un watchdog TC: si un fichier TC depasse 6h, Telegram envoie `TC_STALE` et OMNI reste neutre sur TC.
3. Ajouter une source calendrier secondaire ou un cache plus long pour que FairEconomy rate-limite ne transforme pas toute la journee en donnees inconnues.
4. Journaliser l'age des fichiers-ponts dans PostgreSQL, pas seulement leur valeur.

Critere de sortie: pendant une session marche ouverte, `AI_NEWS`, `AI_MACRO`, `AI_RISK`, `AI_RISK_<PAIR>` et `AI_TC_<PAIR>` existent, sont frais ou explicitement marques stale, et Telegram signale les anomalies.

### Phase B - shadow live complet

1. Attacher OMNI en `DiagnosticOnly=true` seulement.
2. Utiliser `EA_OMNI_VPS_FREQ_H1.set` ou un clone shadow explicite.
3. Laisser tourner au moins plusieurs sessions Londres/New York.
4. Stocker tous les signaux dans PostgreSQL avec contexte complet.
5. Ne pas juger sur PnL backtest; juger sur coherence de decision:
   - source OK ou stale correctement identifiee;
   - pas d'amplification sur donnees absentes;
   - `strict_cap=Y` quand une amplification est refusee faute d'alignement total;
   - contradictions TC detectees;
   - news proche reduit ou bloque;
   - `RiskPercentMax` visible dans `Context`;
   - aucun signal sans trace.

Critere de sortie: on peut relire un signal et expliquer exactement pourquoi OMNI aurait achete/vendu, quel lot il aurait pris, quelles briques etaient OK, lesquelles etaient ignorees, et quelle limite l'a plafonne.

### Phase C - micro-execution demo

Seulement apres Phase A+B:

1. Activer execution demo avec risque minimal et `MaxTradesPerDay` bas.
2. Garder TC/news/IA actifs mais plafonnes.
3. Mesurer slippage, spread, latence, erreurs d'ordre et ecart entre signal shadow et execution reelle.
4. Ne pas augmenter le risque au-dessus du profil choisi tant que les alertes sante ne sont pas propres.

Critere de sortie: le robot passe plusieurs jours demo avec logs complets, aucun stale silencieux, aucun depassement de limite, et des decisions explicables.

### Phase D - optimisation de croissance

La croissance forte ne doit venir qu'apres preuve live:

1. Identifier les regimes qui marchent vraiment dans PostgreSQL.
2. Augmenter le risque uniquement sur regimes prouves et alignes: OMNI + TC + macro + news + performance, avec `StrictAmplifyAllGreen=true`.
3. Garder un plafond global et une reduction automatique en drawdown.
4. Ajouter un mode post-news dedie si les donnees montrent que la volatilite post-annonce apporte une edge.

Principe final: viser une croissance forte, mais uniquement par regimes mesures. Le systeme doit pouvoir accelerer quand les conditions sont alignees et ralentir automatiquement quand une brique manque, contredit ou devient perimee.

## Memo utilisateur conserve pour la suite

Date: 2026-06-28. Section conserve les decisions utilisateur, distingue ce qui a ete applique maintenant et ce qui reste volontairement pour une prochaine passe.

### Clarification risque et `StrictAmplifyGreen`

Decision utilisateur:

- `RiskPercentMax` est un seuil infranchissable dans tous les cas.
- L'amplification reste autorisee, mais seulement si toutes les briques actives sont d'accord, fraiches, valides et non defensives.
- Si une brique est perimee, invalide, absente ou contredit le signal, aucune amplification ne doit passer.
- Les reductions defensives doivent rester possibles et ne doivent jamais contourner le plafond final.

Correction appliquee dans cette passe: si un module defensif reduit le risque mais que d'autres multiplicateurs haussiers compensent cette reduction, le mode strict ne revient plus a `rawRisk`. Il neutralise les multiplicateurs haussiers non autorises, conserve les multiplicateurs defensifs via `risk_def`, puis applique `RiskPercentMax` en plafond final.

Profils revus pour l'immediat:

- `SAFE_DEMO`: `DiagnosticOnly=true`, `AllowDemoOnly=true`, risque plafonne a `1%`.
- `USER_ACCEPTED_ADVANCED/EA_OMNI_VPS_FREQ_H1.set`: `SHADOW_READY`, `DiagnosticOnly=true`, `AllowDemoOnly=true`, risque plafonne a `8%`.
- `EA_OMNI_AUTO.set` sur le VPS: copie du preset shadow `EA_OMNI_VPS_FREQ_H1.set`.
- `RESEARCH_AGGRESSIVE` reste disponible comme famille de recherche demo agressive; ne pas charger pour l'attache immediate tant que le shadow VPS n'a pas produit de traces propres.

### Sequence acceptee

1. Stabiliser les donnees externes.
2. Lancer un mode shadow sans execution pour observer les decisions.
3. Passer seulement ensuite a une micro-execution en demo.
4. Optimiser la croissance uniquement apres mesures live.

### Contradiction TC forte acceptee

Mode cible a ajouter:

- TC faible/neutre: aucun effet.
- TC oppose legerement: lot reduit.
- TC oppose fortement + prix sur zone majeure: blocage.
- TC aligne fortement + contexte macro/news OK: renfort limite autorise.

### Memo conteneurs et future plateforme admin

Points utilisateur a conserver:

- `trading-pg-db-1` n'est pas relie a Traefik et n'a pas d'interface web directe.
- Ne pas oublier Traefik dans toute future architecture conteneurs.
- Verifier l'utilite future de `tc-scraper` maintenant que TC fonctionne surtout via fetch local/residentiel.
- Verifier l'utilite future de `mt5-backtest-mt5-1` en mode headless: le garder seulement s'il sert encore aux controles, compilations, non-regressions ou donnees historiques.
- A terme, relier proprement les conteneurs autour de `metatrader-5-umed-mt5-1`.
- Ajouter ensuite n8n et une application web admin sur PostgreSQL pour tout gerer sans passer par MT5, fichiers, Telegram ou SSH.

Vision dashboard future:

- etat de chaque paire: signal OMNI, biais TC, contexte DeepSeek, risque final;
- decisions du robot: entree, refus, multiplicateurs appliques et raisons;
- performances live: trades ouverts/fermes, drawdown, P&L, regimes;
- sante des briques externes: age `AI_TC_*.txt`, session TC, FairEconomy, FRED, fichiers IA;
- logs et alertes organises au-dela de Telegram;
- IA d'analyse: performances, faiblesses, optimisations, comparaison strategies, explication gains/pertes;
- workflows n8n: alertes predictives, rapports hebdomadaires, comparaison comptes demo/reel/paires.

## Addendum renforcement OMNI shadow - 2026-06-28

Decision utilisateur appliquee: `shadow seulement`. Aucun ordre ne doit partir. Les ameliorations de cette passe renforcent donc la logique mathematique, les donnees exploitees et les traces, sans activer l'execution.

### Commande TC locale validee

Commande correcte pour recharger Trading Central depuis le PC local:

```powershell
$env:TC_HEADLESS="0"
python tools\tc_fetch_pw.py
Remove-Item Env:\TC_HEADLESS -ErrorAction SilentlyContinue
```

Resultat observe: `token TC: True`, 8 paires lues, fichiers pousses vers le VPS. Le mode headless peut echouer si la session navigateur ne reveille pas la page; dans ce cas `TC_HEADLESS=0` est le bon mode.

### TC enrichi

Avant, OMNI ne recevait qu'un score `AI_TC_<PAIR>.txt` entre `-1` et `+1`. Maintenant `tools/tc_fetch_pw.py` et `tools/tc_signals.py` ecrivent aussi:

- `AI_TC_DETAIL_<PAIR>.txt`
- trend TC;
- horizon;
- ratio risque/recompense;
- assessment TC;
- pivot;
- entree conseillee ou zone d'entree;
- supports;
- resistances;
- cibles;
- date de publication TC.
- age reel de publication TC: `published_age_h`;
- etat de fraicheur du contenu TC: `freshness=fresh/old/unknown`.

Exemple de controle VPS frais apres fetch local:

- `AI_TC_XAUUSD.txt = 0.900`
- `AI_TC_DETAIL_XAUUSD.txt` contient `trend=bullish`, `rr=1.93`, `assessment=attractive`, `pivot=4040.0`, `entry=4061,4075`, `published_age_h=32.4`, `freshness=fresh`
- `AI_TC_GBPUSD.txt = -0.900`
- `AI_TC_DETAIL_GBPUSD.txt` contient `trend=bearish`, `rr=1.89`, `assessment=attractive`

Protection ajoutee: si la publication TC depasse `TC_MAX_PUBLISHED_HOURS` (36h par defaut), le script neutralise le biais TC (`bias=0.000`) meme si le fichier vient d'etre regenere. Cela evite de traiter une vieille vue TC comme une information fraiche.

### OMNI: plan shadow mathematique renforce

`EA_OMNI.mq5` lit maintenant les details TC et enrichit le contexte CSV:

- `TCtrend`
- `TCrr`
- `TCassess`
- `TCpivot`
- `TCtargets`
- `tc_plan`
- `tc_reason`
- `tc_rr`
- `tc_dist_atr`

En shadow, `OBS_SIGNAL` ne journalise plus seulement `lot=0`. OMNI calcule maintenant le plan theorique complet:

1. entree theorique du tick courant;
2. SL/TP ATR de base;
3. si TC est fort, frais et aligne: tentative de plan `TC_LEVELS`;
4. verification distance entree TC <= `TCEntryMaxATRDistance`;
5. verification stop du bon cote;
6. verification cible du bon cote;
7. verification RR minimum;
8. recalcul du risque et du lot theorique sur le SL effectivement retenu;
9. journalisation `OBS_SIGNAL` avec `lot`, `riskPct`, `risk_raw`, `risk_def`, `risk_final`, `tc_plan`.

Inputs ajoutes au preset shadow:

- `TCUseLevelsInShadow=true`
- `TCStrongBiasMin=0.70`
- `TCEntryMaxATRDistance=1.20`

Ce changement ne force pas TC. Si le niveau TC est absent, perime, trop loin, contradictoire ou mathematiquement invalide, OMNI garde le plan ATR et journalise pourquoi.

### Telegram: execution des cron et scripts `.sh`

Ajout de `/opt/mt5-monitor/cron_notify.sh`.

Chaque cron actif lance maintenant son script via ce wrapper, mais Telegram n'est plus spamme a chaque execution reussie. Le comportement final est:

- execution OK: journalisee dans `/var/log/mt5-cron-events.log`, pas de Telegram immediat;
- execution en erreur: Telegram immediat avec script, code retour, duree et dernieres lignes;
- resume matin et soir via `/opt/mt5-monitor/cron_summary.sh`;
- masquage automatique tokens, mots de passe, emails, JWT dans Telegram et dans les logs du wrapper.

Crons couverts:

- `monitor.sh` toutes les 5 min;
- `digest_html.sh` daily/weekly/monthly/yearly;
- `digest_shadow.sh` daily/weekly/monthly/yearly;
- `ai_regime.sh`;
- `ai_news_window.sh`;
- `ai_pairs.sh`;
- `macro_live.sh`.

Roles simples:

- `monitor.sh`: observe MT5, remplit PostgreSQL, envoie les alertes signaux/erreurs;
- `digest_html.sh`: rapport Gmail performance;
- `digest_shadow.sh`: rapport Gmail shadow complet;
- `ai_regime.sh`: risque macro global avec DeepSeek;
- `ai_news_window.sh`: annonces economiques proches;
- `ai_pairs.sh`: risque IA par paire;
- `macro_live.sh`: contexte macro/FRED.

Smoke tests effectues: `quiet_smoke` journalise sans spam Telegram; `cron_summary(morning)` OK; sortie sensible masquee (`token=***MASKED***`, email masque).

### Telegram: shadow OMNI detaille

`monitor.sh` et `monitor_multi.sh` lisent maintenant aussi:

- `OBS_SIGNAL`
- `DIAG_NO_ORDER`
- `NO_SIGNAL`
- `OBS_*`
- `DIAG_*`
- `BLOCK_*`
- `SPREAD_TOO_HIGH`
- `LOT_OR_MARGIN`
- `REGIME_PAUSE`
- `NO_TICK`
- `INVALID_*`
- `GLOBAL_SL_HALT`

Pour `OBS_SIGNAL` et `DIAG_NO_ORDER`, Telegram recoit le plan theorique: paire, sens, entree, SL, TP, lot theorique, risque final, news, contexte OMNI complet, avis DeepSeek shadow, note, risque principal et raison.

### Gmail: rapport shadow complet

Ajout de `/opt/mt5-monitor/digest_shadow.sh`.

Le rapport est maintenant en HTML style: cartes de resume, tableaux lisibles, et texte simple. Il evite les libelles techniques autant que possible.

Rapports planifies:

- journalier;
- hebdomadaire;
- mensuel;
- annuel.

Contenu:

- evenements totaux;
- signaux shadow observes;
- plans diagnostic;
- bougies sans signal;
- signaux bloques;
- erreurs/stale/missing;
- note IA moyenne;
- evenements proches de news;
- repartition par raison;
- repartition par EA/paire;
- derniers evenements et contextes;
- sante des fichiers IA/TC avec age et valeur courte.
- activite recente des cron/scripts `.sh` avec role simple.

Smoke test effectue: `digest_shadow(daily) exit=0`.

### Sessions Forex ajoutees en shadow

OMNI tient maintenant compte des grandes sessions, sans changer la strategie d'entree et sans bloquer les signaux. Le but est d'observer proprement si le contexte horaire aide vraiment:

- Sydney: ouverture calme, spreads potentiellement plus larges;
- Tokyo: contexte plus adapte JPY/AUD/NZD et range;
- Londres: contexte plus adapte EUR/GBP et mouvement directionnel;
- Londres + New York: zone la plus active, spreads souvent plus bas, mouvement rapide;
- New York: contexte USD/XAU plus actif.

Implementation:

- `UseSessionContext=true` dans le profil `USER_ACCEPTED_ADVANCED`;
- heures configurees en `GMT+1` par defaut via `SessionUseGMTClock=true` et `SessionGMTOffsetHours=1`: Sydney `22-7`, Tokyo `0-9`, Londres `8-17`, New York actif `13-22`;
- le contexte shadow contient maintenant `session=...`, `session_style=...` et `pair_fit=...`;
- les sessions sont journalisees dans CSV/Telegram/Gmail pour mesurer, pas encore utilisees comme coupe-circuit.

Decision de surete: ne pas transformer les sessions en filtre dur avant observation. Le risque principal serait de rendre OMNI trop silencieux le premier jour. Apres 24/48h de shadow, les sessions pourront moduler doucement le risque ou le type de signal, par exemple favoriser le momentum pendant Londres/New York et le range pendant Tokyo.

### Deploiement et controles de cette passe

Compilation:

- `EA_OMNI.mq5`: OK, 0 erreur, 0 warning.

Validations:

- `python -m py_compile tools\tc_fetch_pw.py tools\tc_signals.py tools\rank_universal.py`: OK.
- VPS `bash -n monitor.sh monitor_multi.sh tc_signals.sh cron_notify.sh cron_summary.sh digest_shadow.sh`: OK.
- VPS `python3 -m py_compile /opt/mt5-monitor/tc_signals.py`: OK.
- `tc-scraper:/data/tc_signals.py`: py_compile OK.
- `digest_shadow(daily)`: OK.
- `cron_summary(morning)`: OK.
- TC local headful: OK, 8 paires, details pousses.

Hashes deployes:

| Fichier | SHA-256 |
|---|---|
| `src/EA_OMNI.mq5` et VPS Experts | `a36c99bb7c97b0a3a4783d67b70386ea3ce88735ae51df44afb8124a36cd9a08` |
| `src/EA_OMNI.ex5` et VPS Experts | `d7d36713fdec54ddac1de4e2117837612a91c4e6fdfdfe37575e6a2428a6b4ad` |
| `EA_OMNI_VPS_FREQ_H1.set`, `EA_OMNI_AUTO.set` VPS et Common Files | `20e9d4b0fed4c67db0838d25ce68a7d70557fcde92ac88e0edd3776518465be1` |
| `/opt/mt5-monitor/monitor.sh` | `cf0de7da09ce869b68f9fa64615b22aa6cf7ee0ddd23102673d9ead72d884e6e` |
| `/opt/mt5-monitor/monitor_multi.sh` | `b57db843f0188bcec06a2c40e311c4f4db59fdd9703c41118c83287acba10724` |
| `/opt/mt5-monitor/tc_signals.sh` | `e12ffdd91e443e344d713af32e049a9a9c18d91892fa9680bce767498760b841` |
| `tools/tc_fetch_pw.py` | `512e19e77763062e78436f7f558dd55f5e398bb90a2a8555e03fdb8507c533ad` |
| `/opt/mt5-monitor/tc_signals.py` et `tc-scraper:/data/tc_signals.py` | `ea32ffd960cf446f517bb82a7f0c00dcb5edc66525e34ae0fab715c302fd16a6` |
| `/opt/mt5-monitor/cron_notify.sh` | `423a3ba1858a6f50b614e2fda898520150c6757083d573e33ef0d6b18c806fb1` |
| `/opt/mt5-monitor/cron_summary.sh` | `ecee63d47361cb71e85aaf71b483b0e76bafe68bd4ba57a4a441a4e32d93a55a` |
| `/opt/mt5-monitor/digest_shadow.sh` | `4a1ea89097ce411dfd6aadf2c34e065768931b04edd1d626aa745043920cb886` |

### Etat pour demain

Attacher `EA_OMNI` avec `EA_OMNI_VPS_FREQ_H1.set` ou `EA_OMNI_AUTO.set`.

Etat attendu:

- `DiagnosticOnly=true`;
- `AllowDemoOnly=true`;
- aucun ordre;
- logs `OBS_SIGNAL`, `NO_SIGNAL`, `OBS_LOT_OR_MARGIN` ou `DIAG_NO_ORDER`;
- contexte contenant `risk_raw/risk_def/risk_final` et, si TC est exploitable, `tc_plan=TC_LEVELS`;
- Telegram notifie les signaux, refus, erreurs; les cron OK sont resumes matin/soir, les cron en erreur alertent immediatement;
- Gmail envoie les rapports classiques et shadow.

Risque restant connu: Trading Central publie des vues avec une date propre; le marche etait ferme au moment du controle. Relancer la commande TC locale en mode visible avant l'ouverture ou avant l'attache si les fichiers depassent la limite de fraicheur.

## Verification live shadow - 2026-06-28 soir

Etat apres attache d'OMNI sur le VPS `vps-mt5`:

- conteneur `metatrader-5-umed-mt5-1`: actif;
- terminal MT5: `terminal64.exe` actif;
- compte detecte: demo Exness Trial;
- `DiagnosticOnly=true` et `AllowDemoOnly=true` dans le preset;
- OMNI charge sur les graphiques H1 apres quelques deinit/reinit normaux;
- journal actif: `EA_OMNI_VPS_FREQ_H1.csv`.

Evenements observes en base PostgreSQL sur la fenetre live:

- `OBS_SIGNAL`: 7;
- `NO_SIGNAL`: 21;
- avis IA shadow remplis: 7/7;
- note IA moyenne sur signaux: 6.3/10;
- aucun ordre reel detecte dans le journal shadow.

Signaux notes:

- USDJPY BUY: risque final 0.79%, avis `ATTENDRE` puis `ACCEPTE` selon bougie, spread a surveiller;
- AUDUSD SELL: risque final 0.79%, avis `ACCEPTE`, contexte baissier coherent;
- XAUUSD BUY: risque final 1.60%, avis `ATTENDRE`, spread Sydney trop eleve;
- GBPUSD SELL: risque final 0.88%, avis `ATTENDRE`, TC faible et spread/session a surveiller;
- NZDUSD SELL: risque final 1.36%, avis `ACCEPTE`;
- BTCUSD SELL: risque final 1.60%, avis `REFUSE`, car TC/IA par paire manquants et spread tres eleve.

Corrections appliquees pendant la verification:

- `monitor.sh` et `monitor_multi.sh`: correction de l'enregistrement IA shadow. Une note vide n'est plus envoyee a PostgreSQL comme nombre; elle devient `NULL` proprement. Les avis IA ne restent plus en `?` / `non precise`.
- `monitor.sh`: ajout d'un rattrapage automatique des signaux shadow recents sans avis IA.
- `monitor.sh` et `monitor_multi.sh`: le vieux conteneur `metatrader-5-8haa-mt5-1` arrete ne pollue plus les logs par defaut.
- `monitor.env`: `AI_MODEL=deepseek-chat` pour l'avis post-signal, car `deepseek-reasoner` peut produire un raisonnement sans JSON final avec un budget court.
- `digest_shadow.sh`: le rapport Gmail signale maintenant `PUBLICATION_ANCIENNE` quand un fichier TC est frais mais que la publication Trading Central est perimee (`freshness=old`).
- `EA_OMNI.mq5`: `LoadTCDetailSafe()` marque maintenant `TC_STALE` si `AI_TC_DETAIL_*` contient `freshness=old` ou `freshness=stale`.

Point TC constate:

- les fichiers `AI_TC_*` existent, mais certaines publications TC sont trop anciennes;
- le script TC a bien neutralise le biais (`0.000`), donc TC ne peut pas augmenter le risque;
- le correctif EA rend le libelle coherent (`TC_STALE` au lieu d'un `TC_OK` trompeur), mais les instances deja attachees doivent etre rechargees pour afficher ce nouveau libelle dans les futurs contextes EA.

Controles:

- compilation `EA_OMNI.mq5`: OK, 0 erreur, 0 warning;
- `monitor.sh`, `monitor_multi.sh`, `digest_shadow.sh`: `bash -n` OK;
- `digest_shadow(daily)`: OK, rapport Gmail envoye;
- source et binaire OMNI corriges deployes dans `MQL5/Experts`.

Hashes apres cette verification:

| Fichier | SHA-256 |
|---|---|
| `src/EA_OMNI.mq5` et VPS Experts | `a36c99bb7c97b0a3a4783d67b70386ea3ce88735ae51df44afb8124a36cd9a08` |
| `src/EA_OMNI.ex5` et VPS Experts | `d7d36713fdec54ddac1de4e2117837612a91c4e6fdfdfe37575e6a2428a6b4ad` |
| `/opt/mt5-monitor/monitor.sh` | `cf0de7da09ce869b68f9fa64615b22aa6cf7ee0ddd23102673d9ead72d884e6e` |
| `/opt/mt5-monitor/monitor_multi.sh` | `b57db843f0188bcec06a2c40e311c4f4db59fdd9703c41118c83287acba10724` |
| `/opt/mt5-monitor/digest_shadow.sh` | `4a1ea89097ce411dfd6aadf2c34e065768931b04edd1d626aa745043920cb886` |

## Verification post-detachement et incident MetaEditor - 2026-06-29

Demande utilisateur: OMNI a ete detache de tous les graphiques, puis MetaEditor dans le conteneur umed a retourne `EX5 write error` avec `1 errors, 0 warnings`.

Constat:

- `terminal64.exe` tourne toujours dans `metatrader-5-umed-mt5-1`, mais les logs indiquent bien le retrait d'OMNI sur les graphiques:
  - EURUSD, USDJPY, AUDUSD retires vers 23:06 UTC;
  - GBPUSD, USDCAD, USDCHF, XAGUSD, BTCUSD, XAUUSD, NZDUSD retires vers 23:13 UTC;
  - lignes `OMNI|DEINIT|reason=1` presentes.
- `EA_OMNI_VPS_FREQ_H1.csv` n'a plus ete modifie apres 23:00:01 UTC.
- PostgreSQL ne montre plus de nouveaux evenements OMNI apres la vague de 23:00 UTC.
- Le disque du conteneur est sain: `/config` utilise environ 39%, donc l'erreur n'est pas un manque d'espace.

Cause probable de `EX5 write error`:

- les fichiers `EA_OMNI.mq5`, `EA_OMNI.ex5` et les presets avaient ete copies dans le conteneur via `docker cp`;
- ils appartenaient a `root:root`;
- MetaEditor/MT5 tourne avec l'utilisateur `abc`;
- apres une tentative de compilation, `EA_OMNI.ex5` avait disparu du dossier `Experts`, ce qui correspond a une tentative de reecriture interrompue.

Correction appliquee:

- restauration de `EA_OMNI.mq5`, `EA_OMNI.ex5`, `EA_OMNI_VPS_FREQ_H1.set` et `EA_OMNI_AUTO.set` dans le conteneur umed;
- changement de proprietaire en `abc:abc`;
- droits `rw` pour l'utilisateur/groupe;
- test effectue en utilisateur `abc`: `WRITE_OK_AS_ABC`.

Etat apres correction:

| Fichier umed | Proprio | Droits | SHA-256 |
|---|---:|---:|---|
| `MQL5/Experts/EA_OMNI.mq5` | `abc:abc` | `664` | `a36c99bb7c97b0a3a4783d67b70386ea3ce88735ae51df44afb8124a36cd9a08` |
| `MQL5/Experts/EA_OMNI.ex5` | `abc:abc` | `664` | `d7d36713fdec54ddac1de4e2117837612a91c4e6fdfdfe37575e6a2428a6b4ad` |
| `MQL5/Presets/EA_OMNI_VPS_FREQ_H1.set` | `abc:abc` | `664` | `20e9d4b0fed4c67db0838d25ce68a7d70557fcde92ac88e0edd3776518465be1` |

Limite constatee:

- une tentative de test CLI `wine MetaEditor64.exe /?` sous le conteneur s'est bloquee, puis a ete arretee sans toucher a `terminal64.exe`;
- il ne restait plus de processus MetaEditor apres nettoyage;
- le test fiable retenu ici est donc: fichiers presents, droits corriges, ecriture possible par `abc`, logs OMNI detaches, disque OK.

Regle pour la suite:

- apres tout `docker cp` vers le conteneur MT5, appliquer `chown abc:abc` sur les fichiers MQL5/Presets copies;
- si l'utilisateur compile manuellement dans MetaEditor, verifier que `EA_OMNI.ex5` appartient bien a `abc:abc` avant de conclure a une erreur de code.

## Point essentiel identifie - 2026-06-29

Le risque principal du projet n'est plus la compilation seule. Le point le plus important est la coherence entre:

- la version exacte compilee manuellement dans umed;
- les fichiers externes disponibles au moment du signal;
- le symbole attache au graphique;
- le comportement d'OMNI quand une brique ne couvre pas ce symbole.

Decision utilisateur confirmee:

- la compilation manuelle dans MetaEditor umed devient la reference d'execution;
- le code source `EA_OMNI.mq5` reste la reference lisible, mais le `.ex5` actif peut avoir un hash different apres compilation manuelle;
- TC, IA, news et macro ne demandent aucune recompilation: OMNI lit leurs fichiers pendant l'execution.

Etat compile manuel:

- apres correction des droits, MetaEditor umed a recompile `EA_OMNI.mq5` a 23:23:32 UTC;
- resultat journal MetaEditor: `0 errors, 0 warnings`;
- `.mq5` actif: hash `a36c99bb7c97b0a3a4783d67b70386ea3ce88735ae51df44afb8124a36cd9a08`;
- `.ex5` compile manuellement dans umed: hash `af3a50b09408b41f032f73069fb4f82538848d2f68e74e997b73e2e39d906406`.

Etat TC apres rafraichissement utilisateur:

- les fichiers TC ont bien ete reecrits recemment;
- mais les publications Trading Central qu'ils contiennent restent anciennes:
  - XAUUSD: `published_age_h=51.6`, `freshness=old`, bias `0.000`;
  - EURUSD: `published_age_h=44.4`, `freshness=old`, bias `-0.000`;
  - USDJPY: `published_age_h=44.4`, `freshness=old`, bias `0.000`;
- conclusion: le rafraichissement technique TC a fonctionne, mais TC n'a pas fourni de nouvelle analyse exploitable. OMNI doit donc neutraliser TC et ne pas amplifier grace a TC.

Point symbole universel:

- l'utilisateur veut pouvoir ajouter n'importe quelle paire, metal, crypto ou autre instrument;
- actuellement OMNI cherche les ponts IA/TC avec une cle de 6 caracteres (`AI_RISK_<SYM6>.txt`, `AI_TC_<SYM6>.txt`);
- cela marche pour `EURUSDm`, `USDJPYm`, `XAUUSDm`, `BTCUSDm`, `XAGUSDm`;
- cela devient fragile pour des symboles plus longs comme `BTCUSDTm`, indices, energies ou CFDs non-Forex;
- les scripts TC ne couvrent actuellement que les instruments explicitement recuperes depuis Trading Central;
- quand un symbole n'est pas couvert, le comportement attendu doit etre: pas d'amplification externe, log clair `AI_MISSING/TC_MISSING`, et decision shadow mesurable.

Decision technique a prendre ensuite:

- ajouter une fonction de normalisation symbole centralisee dans OMNI et les scripts (`EURUSDm -> EURUSD`, `BTCUSDTm -> BTCUSDT`, `US500m -> US500`, etc.);
- ajouter un rapport de couverture par symbole: `OMNI_OK`, `AI_OK/MISSING/STALE`, `TC_OK/MISSING/STALE`, `NEWS_OK`, `MACRO_OK`;
- pour les symboles non couverts par TC, ne pas bloquer automatiquement OMNI en shadow, mais interdire toute amplification basee sur TC et afficher explicitement que TC n'a pas vote.

## Patch essentiel final avant attachement shadow - 2026-06-29

Objectif de cette passe: fermer les incoherences qui pouvaient donner une fausse lecture IA/TC avant d'attacher OMNI en shadow.

### 1. Normalisation symbole OMNI / IA / TC

Probleme corrige:

- OMNI et plusieurs scripts tronquaient le symbole a 6 caracteres;
- cela marche pour `EURUSD`, `XAUUSD`, `BTCUSD`, mais casse les symboles longs ou suffixes broker comme `BTCUSDTm`, `US500m`, `EURUSD.pro`;
- consequence possible: OMNI lit `AI_TC_BTCUSD.txt` alors que le vrai symbole externe attendu est `BTCUSDT`, ou considere une brique absente alors qu'elle existe sous un autre nom.

Correction appliquee:

- ajout de `ExternalSymbolKey` dans `EA_OMNI.mq5`;
- ajout de `SymbolBridgeKey()` dans OMNI;
- les lectures `AI_RISK_*`, `AI_TC_*`, `AI_TC_DETAIL_*` et le contexte de session utilisent maintenant cette cle;
- le contexte journalise maintenant `sym_key=...`;
- tous les profils `EA_OMNI*.set` exposent `SymbolToTrade=` et `ExternalSymbolKey=`.

Regle pratique:

- pour les paires standard, laisser `ExternalSymbolKey=` vide;
- pour un symbole non standard, mettre manuellement la cle de fichier attendue, par exemple `ExternalSymbolKey=BTCUSDT` ou `ExternalSymbolKey=US500`;
- cette option ne change pas la strategie, elle change seulement le nom des fichiers IA/TC que l'EA lit.

### 2. Trading Central: donnees riches, mais jamais faussement fraiches

Corrections appliquees:

- `tc_fetch_pw.py`, `tc_fetch_local.py` et `tc_signals.py` utilisent la meme logique de cle symbole;
- `TC_PAIRS` vide ne fait plus planter `tc_signals.py`;
- `tc_signals.py` accepte maintenant aussi une configuration avancee par objet, par exemple `{"BTC/USD":{"symbol":"BTCUSDT","asset_class":"CRYPTO"}}`;
- `tc_signals.sh` efface `/data/out/AI_TC_*.txt` et `/data/out/AI_TC_DETAIL_*.txt` avant chaque fetch: une session TC expiree ne peut plus recopier de vieux fichiers et leur donner une date recente;
- un cron TC a ete ajoute dans `/etc/cron.d/mt5-ai`: `17 */6 * * * ... tc_signals.sh ...`;
- si la session VPS expire, le script ecrit `0 signal -> rien ecrit`; OMNI garde alors les anciens fichiers Common jusqu'a leur expiration/stale guard, sans fausse reecriture.

Etat constate:

- la session Playwright VPS `tc-scraper` est actuellement expiree: `aucun appel fibi capte`;
- le refresh local headless a aussi echoue a capter la session;
- la commande locale headful reste la bonne pour recharger TC quand Cloudflare bloque:

```powershell
$env:TC_HEADLESS="0"
python tools\tc_fetch_pw.py
Remove-Item Env:\TC_HEADLESS
```

Important: recharger TC ne demande jamais de recompiler OMNI. OMNI lit les fichiers TC pendant l'execution.

Etat des donnees TC Common apres verification:

- fichiers `AI_TC_*` presents pour 8 symboles: `XAUUSD`, `EURUSD`, `USDJPY`, `GBPUSD`, `USDCHF`, `AUDUSD`, `USDCAD`, `NZDUSD`;
- publications TC encore anciennes (`freshness=old`, environ 44h a 52h);
- biais TC neutralises a `0.000` / `-0.000`;
- donc TC ne doit pas amplifier pour l'instant.

### 3. IA par paire: regeneration apres correction TC

Probleme corrige:

- `ai_pairs.sh` utilisait seulement l'age du fichier `AI_TC_*`;
- si `AI_TC_DETAIL_*` disait `freshness=old`, l'IA par paire ne le voyait pas assez clairement.

Correction appliquee:

- `ai_pairs.sh` lit maintenant aussi `AI_TC_DETAIL_<SYM>.txt`;
- si `freshness=old` ou `freshness=stale`, le statut TC devient `OLD_PUBLICATION`;
- toute amplification au-dessus de 1.0 est plafonnee si TC/news/FRED sont absents, perimes ou invalides.

Action effectuee:

- execution manuelle de `/opt/mt5-monitor/ai_pairs.sh` apres patch;
- tous les fichiers `AI_RISK_<SYM>.txt` ont ete regeneres a `1.00`;
- les raisons indiquent que TC est absent/perime ou non exploitable pour amplifier.

Conclusion: les briques IA restent actives, mais aucune ancienne decision IA par paire ne pousse le risque au-dessus de 1.0 sur la base d'un TC perime.

### 4. Telegram, Gmail, cron

Etat confirme:

- `monitor.sh` tourne toutes les 5 minutes via `/etc/cron.d/mt5-monitor`;
- les jobs IA/news/macro/TC passent par `cron_notify.sh`;
- Telegram ne recoit pas chaque cron par defaut: il recoit les erreurs, sauf si `CRON_NOTIFY_ALWAYS=1`;
- `cron_summary.sh` envoie un resume matin et soir avec le role simple de chaque script;
- `digest_shadow.sh` affiche maintenant dynamiquement les fichiers `AI_RISK_*`, `AIWHY_*`, `AI_TC_*`, `AI_TC_DETAIL_*` trouves dans Common Files, au lieu de surveiller seulement quelques paires fixes.

Verification cron:

- `/etc/cron.d/mt5-monitor`: monitor, rapports Gmail, resume matin/soir;
- `/etc/cron.d/mt5-ai`: `ai_regime.sh`, `ai_news_window.sh`, `tc_signals.sh`, `ai_pairs.sh`, `macro_live.sh`;
- `cron_notify.sh` et `cron_summary.sh`: `bash -n` OK.

### 5. Compilation et deploiement

Compilation locale:

- `EA_OMNI.mq5`: 0 erreur, 0 warning;
- binaire genere: `src/EA_OMNI.ex5`.

Deploiement VPS:

- `MQL5/Experts/EA_OMNI.mq5`;
- `MQL5/Experts/EA_OMNI.ex5`;
- `MQL5/Presets/EA_OMNI_VPS_FREQ_H1.set`;
- proprietaire restaure en `abc:abc`;
- droits `664`, donc MetaEditor umed peut reecrire le `.ex5`.

Hashes de reference apres cette passe:

| Fichier | SHA-256 |
|---|---|
| `src/EA_OMNI.mq5` / VPS Experts | `df7a729e5ec198c6798c988c8e27ad28973e589d6ba9f37149931bab92d61fb4` |
| `src/EA_OMNI.ex5` / VPS Experts | `67d696f6b954b7dcad487d86b82ea53c8e39e459b8ab0f4fa7ad55faea7178c3` |
| `/opt/mt5-monitor/tc_signals.sh` | `65ab25fd4d551cfc0dd03416213e92e738d5b7e2a9b74bfda65eaf1cdde9485a` |
| `/opt/mt5-monitor/tc_signals.py` | `223ca2d72c67d3fed4e109b68fb1b636465df3cd4b6e5f4b43ca53d23944121a` |
| `/opt/mt5-monitor/ai_pairs.sh` | `d7053f5d68b8ebbba35c601a0354a41fc1e532bd151f2900f4f9da104f19cbd2` |
| `/opt/mt5-monitor/monitor.sh` | `6178ac7ee7c158dab4c58f1ed798010065ab75ca5e3d6911dfdac16306162854` |
| `/opt/mt5-monitor/monitor_multi.sh` | `606bbb7fec8e1859fa7cca1c93f85c139b619ac23be379f06a40d50dc21eac77` |
| `/opt/mt5-monitor/digest_shadow.sh` | `0dfbae01fc50f363d473842a380385c9ed0bd3e1770a914e3760c12dcf767c8f` |
| `sets/USER_ACCEPTED_ADVANCED/EA_OMNI_VPS_FREQ_H1.set` / VPS Presets | `46ff18eda2163663392c21679cb1e922bb788eb275757394c4a8cbff76473001` |

Validation scripts:

- `python -m py_compile`: OK pour `tc_fetch_pw.py`, `tc_fetch_local.py`, `tc_signals.py`;
- `bash -n` VPS: OK pour `ai_pairs.sh`, `tc_signals.sh`, `monitor.sh`, `monitor_multi.sh`, `digest_shadow.sh`, `cron_notify.sh`, `cron_summary.sh`;
- `tc-scraper:/data/tc_signals.py`: `py_compile` OK.

### 6. Fonctionnement OMNI actuel, en mots simples

Profil shadow recommande actuel:

- `EA_OMNI_VPS_FREQ_H1.set`;
- `Strategy=5` = AUTO;
- `Timeframe=H1`;
- `DiagnosticOnly=true`: aucun ordre reel n'est envoye;
- `RiskPercentBase=2.0`, `RiskPercentMax=8.0`;
- `StrictAmplifyAllGreen=true`: si une brique manque, est perimee ou contredit, elle ne doit pas servir a amplifier;
- `TCUseLevelsInShadow=true`: les niveaux TC enrichissent le plan shadow quand ils sont frais.

Strategies internes:

- CHoCH: cherche un changement de structure sur bougie cloturee, avec swings confirmes;
- Trend: breakout Donchian quand le marche bouge fort;
- Mean Reversion: Bollinger + RSI quand le prix est a un extreme de range;
- Scalp: bougie momentum, surtout utile sur petits timeframes si active;
- AUTO: choisit selon regime:
  - volatilite forte -> Trend breakout;
  - tendance ADX forte -> CHoCH;
  - range extreme -> Mean Reversion;
  - range calme -> CHoCH;
  - si `AutoFallbackSignals=true`, essaie aussi Trend, MeanRev, Scalp, CHoCH avant de conclure `NO_SIGNAL`.

Synergie attendue:

- OMNI produit le signal technique;
- TC donne les niveaux/pivots/cibles si la publication est fraiche;
- DeepSeek observe et note le contexte, mais ne remplace pas OMNI;
- FairEconomy marque les annonces proches;
- FRED/macro donne le stress de fond;
- PostgreSQL garde la trace scientifique;
- Telegram alerte;
- Gmail resume proprement.

### 7. Etat shadow et risques restants

Etat base PostgreSQL sur les dernieres 24h:

- 42 evenements shadow;
- 7 `OBS_SIGNAL`;
- 0 avis IA manquant sur `OBS_SIGNAL` / `DIAG_NO_ORDER`;
- dernier evenement ingere: `2026-06-28 23:00:04 UTC`.

Etat attachement:

- `EA_OMNI_VPS_FREQ_H1.csv` n'a pas ete modifie apres `2026-06-28 23:00 UTC`;
- cela indique qu'OMNI n'ecrit plus de nouveaux evenements depuis le detachement;
- apres attachement, le monitor devrait reprendre a la prochaine bougie cloturee.

Risques restants avant observation:

- TC VPS n'est pas reconnecte: le cron TC tourne maintenant, mais ne produira rien tant que la session Exness/TC de `tc-scraper` n'est pas renouvelee;
- TC local headless ne capte pas la session: utiliser `TC_HEADLESS=0` si besoin;
- les publications TC actuelles sont anciennes: OMNI/IA les traitent comme neutres/non amplifiantes;
- pour observer tous les symboles couverts TC, il faut attacher OMNI en shadow sur chaque symbole broker voulu, ou utiliser `SymbolToTrade`/`ExternalSymbolKey` par instance;
- les symboles non couverts par TC restent autorises en shadow, mais TC ne vote pas et ne peut pas amplifier.

Decision finale de cette passe:

- les options avancees ne sont pas supprimees;
- le reel n'est pas interdit arbitrairement dans le code, mais le profil conseille reste shadow/demo;
- IA/news/macro/TC restent actifs;
- aucune brique externe ne doit augmenter le risque sans donnee fraiche et valide;
- la prochaine etape utile est l'observation shadow sur plusieurs symboles, pas l'optimisation de croissance.

## Statut final pre-attachement shadow - 2026-06-29

Decision TC VPS:

- le conteneur `tc-scraper` tourne, mais sa session Exness/Trading Central est expiree;
- test direct `/opt/mt5-monitor/tc_signals.sh`: `aucun appel fibi capte`, `0 signal -> rien ecrit`;
- le cron TC automatique a donc ete desactive dans `/etc/cron.d/mt5-ai`;
- le script reste installe pour des tests manuels futurs, VPN/proxy ou reconnexion noVNC;
- pour l'instant, la methode fiable reste le refresh local:

```powershell
$env:TC_HEADLESS="0"
python tools\tc_fetch_pw.py
Remove-Item Env:\TC_HEADLESS
```

Point important: refresh TC local ou VPS ne demande jamais de recompiler OMNI.

Etat final controle avant rattachement:

| Controle | Resultat |
|---|---|
| `EA_OMNI.mq5` / `EA_OMNI.ex5` dans umed | presents, `abc:abc`, droits `664` |
| Preset `EA_OMNI_VPS_FREQ_H1.set` | present, `abc:abc`, droits `664` |
| Scripts `monitor`, `ai_pairs`, `tc_signals`, `digest_shadow`, cron wrappers | syntaxe OK |
| `tc_signals.py` host et `tc-scraper` | `py_compile` OK |
| PostgreSQL 24h | 42 evenements, 7 signaux shadow, 0 avis IA manquant |
| `AI_NEWS.txt` | recent |
| `AI_MACRO.txt` | recent |
| `AI_RISK_<SYM>.txt` | regeneres, actuellement `1.00` |
| `AI_TC_*` / `AI_TC_DETAIL_*` | presents mais publications anciennes, donc neutres |
| Cron TC VPS | desactive volontairement |
| Cron monitor/news/macro/ai_pairs/Gmail/Telegram summary | actifs |

Feu vert operationnel:

- OMNI peut etre rattache en shadow avec `EA_OMNI_VPS_FREQ_H1.set`;
- le profil doit rester `DiagnosticOnly=true` pour cette phase;
- si TC est absent/perime, OMNI continue d'observer sans amplifier grace a TC;
- les premiers signaux apres rattachement doivent apparaitre dans `EA_OMNI_VPS_FREQ_H1.csv`, PostgreSQL, Telegram et le rapport Gmail shadow.

## Mise a jour TC frais avant attachement - 2026-06-29

Verification apres refresh TC:

- les fichiers `AI_TC_DETAIL_*` sont maintenant `freshness=fresh` pour les 8 paires suivies;
- le mode neutre TC ne s'applique plus globalement: il ne s'applique que pour une paire absente, perimee ou invalide;
- une paire fraiche repasse en `TC_OK` et OMNI lit son `AI_TC_<SYM>.txt` au signal suivant;
- l'etat est donc par symbole, pas global.

Valeurs TC lues dans Common Files:

| Paire | Biais TC | Lecture |
|---|---:|---|
| XAUUSD | `+0.900` | haussier fort |
| USDJPY | `+0.900` | haussier fort |
| USDCHF | `+0.900` | haussier fort |
| NZDUSD | `-0.900` | baissier fort |
| AUDUSD | `-0.100` | baissier faible / non attractif |
| EURUSD | `-0.100` | baissier faible / non attractif |
| GBPUSD | `-0.100` | baissier faible / non attractif |
| USDCAD | `-0.100` | baissier faible / non attractif |

Precision sur le scoring TC:

- le scoring actuel est volontairement conservateur: `0.900` seulement quand TC est frais, directionnel et attractif; `0.100` quand TC donne une direction mais que le rapport/assessment est faible;
- ce score n'est pas une decision finale de trading;
- OMNI garde les details TC dans le contexte: trend, RR, assessment, pivot, entree, targets, supports/resistances;
- en shadow, on pourra juger si ce scoring est trop pauvre et le remplacer ensuite par une logique plus riche basee sur les niveaux + avis DeepSeek;
- pour le lancement shadow, le scoring faible ne bloque pas OMNI: il empeche seulement un renfort fort base sur TC.

Action effectuee:

- `ai_pairs.sh` a ete relance apres TC frais;
- les fichiers `AI_RISK_<SYM>.txt` ont ete regeneres;
- aucune amplification dangereuse n'est forcee par l'IA par paire.

GO:

- OMNI est pret pour attachement shadow.

## Scoring TC v2 avant attachement - 2026-06-29

Probleme corrige:

- l'ancien score TC transformait une tendance TC defavorable en petit vote directionnel (`-0.100` ou `+0.100`);
- cela pouvait etre trompeur: `trend=bearish` + `assessment=unfavorable` veut souvent dire "surveiller / ne pas exploiter", pas "vendre un peu";
- le score etait trop pauvre et ne regardait pas assez les niveaux.

Nouveau moteur:

- ajout de `tools/tc_scoring.py`;
- `tc_fetch_pw.py`, `tc_signals.py` et `tc_fetch_local.py` utilisent le meme moteur;
- ajout de `tools/tc_rescore_common.py` pour rescorrer les fichiers TC deja presents dans Common Files;
- `ai_pairs.sh` transmet maintenant a DeepSeek le detail du score TC: `score_action`, `score_confidence`, `score_reason`, RR, assessment et trend;
- OMNI journalise maintenant dans le contexte: `TCscore`, `TCconf`, `TCreason`.

Regles principales:

- publication ancienne ou date inconnue -> `bias=0.000`;
- tendance absente -> `bias=0.000`;
- `assessment=unfavorable/unattractive` ou RR faible -> `WATCH_ONLY`, donc neutre;
- niveaux coherents + RR correct + assessment attractif -> `GOOD`;
- niveaux coherents + RR tres fort -> `STRONG`;
- l'IA TC optionnelle (`TC_AI_SCORING=1`) peut aider, mais elle ne peut pas retourner un vote oppose automatique: si elle contredit la tendance TC, le score est neutralise.

Rescoring applique dans MT5 Common Files:

| Paire | Ancien risque | Nouveau score TC |
|---|---|---|
| AUDUSD | pouvait devenir `-0.100` | `-0.000`, `WATCH_ONLY`, RR limite / assessment defavorable |
| EURUSD | pouvait devenir `-0.100` | `-0.000`, `WATCH_ONLY`, RR faible / assessment defavorable |
| GBPUSD | pouvait devenir `-0.100` | `-0.000`, `WATCH_ONLY`, RR faible / assessment defavorable |
| USDCAD | pouvait devenir `-0.100` | `-0.000`, `WATCH_ONLY`, RR limite / assessment defavorable |
| NZDUSD | direction TC exploitable | `-0.750`, `GOOD`, confiance 77 |
| USDCHF | direction TC exploitable | `+0.750`, `GOOD`, confiance 69 |
| USDJPY | direction TC exploitable | `+0.750`, `GOOD`, confiance 69 |
| XAUUSD | direction TC forte | `+0.950`, `STRONG`, confiance 100 |

Validation:

- `python -m py_compile` OK pour les scripts TC;
- `bash -n` OK pour `ai_pairs.sh`, `tc_signals.sh`, `monitor.sh`, `digest_shadow.sh`;
- `EA_OMNI.mq5` recompile: `0 errors, 0 warnings`;
- source/binaire redeployes dans `metatrader-5-umed-mt5-1` avec proprietaire `abc:abc`.

Hashes apres scoring TC v2:

| Fichier | SHA-256 |
|---|---|
| `src/EA_OMNI.mq5` / VPS Experts | `49c1089b04e9dc49333f29a36a165980d01ab09f004c23951928e671df96a181` |
| `src/EA_OMNI.ex5` / VPS Experts | `8a4228e6755205f2e14b619a64aa393515aa6073ca1b9a9b5ca9aee51b38a960` |
| `/opt/mt5-monitor/ai_pairs.sh` | `fa52c7fee69b9e8f2192e96f0bad22e033f5ad49ae9c00b4da2c076989cea6e7` |
| `tools/tc_scoring.py` | `cdb4bb30e99d15462a0e3d464c027b531b87d771fcc90f2f528076686cec4310` |
| `tools/tc_rescore_common.py` | `873718c8142b5244b50be0bf654e500615ccb7b29fa80d7ee0af83a4d4f3dbcb` |
| `/opt/mt5-monitor/tc_signals.py` | `28974154df9766b10b35959eda395eadcf79c0d464b48998aaaa9dae3345374f` |

GO final:

- OMNI peut etre attache maintenant avec `EA_OMNI_VPS_FREQ_H1.set`;
- rester en shadow (`DiagnosticOnly=true`);
- les logs shadow permettront maintenant de voir non seulement `TCbias`, mais aussi pourquoi TC vote ou reste neutre.

## Correction fuseau horaire TC - 2026-06-29

Constat utilisateur confirme:

- les timestamps Trading Central sont publies en GMT+0 / UTC;
- l'heure locale utilisateur est GMT+1;
- le calcul de fraicheur etait deja correct car il compare les dates en UTC;
- le risque etait surtout humain: lire `23:32 UTC` comme si c'etait l'heure locale.

Correction appliquee:

- ajout de `published_local_gmt1` dans les fichiers `AI_TC_DETAIL_*`;
- ajout de `TCage` et `TCpubLocal` dans le contexte journalise par OMNI;
- `TC_LOCAL_OFFSET_HOURS=1` est la valeur par defaut, modifiable sans changer le code;
- `tc_rescore_common.py` a rescorrige les fichiers TC existants pour ajouter l'heure locale.

Exemples verifies:

| Paire | Publication UTC TC | Heure locale GMT+1 | Score |
|---|---|---|---|
| XAUUSD | `2026-06-28T23:32:00+00:00` | `2026-06-29 00:32 GMT+1` | `STRONG`, `+0.950` |
| USDJPY | `2026-06-28T23:41:00+00:00` | `2026-06-29 00:41 GMT+1` | `GOOD`, `+0.750` |
| USDCHF | `2026-06-28T23:43:00+00:00` | `2026-06-29 00:43 GMT+1` | `GOOD`, `+0.750` |
| NZDUSD | `2026-06-28T23:33:00+00:00` | `2026-06-29 00:33 GMT+1` | `GOOD`, `-0.750` |

Validation finale:

- `EA_OMNI.mq5`: compile OK, `0 errors`, `0 warnings`;
- source/binaire deployes dans umed avec proprietaire `abc:abc`;
- scripts TC/IA valides;
- les fichiers TC lus par OMNI contiennent maintenant a la fois l'heure UTC brute et l'heure locale GMT+1.

## Telegram NO_SIGNAL enrichi - 2026-06-29

Probleme observe apres attachement:

- les alertes Telegram `SHADOW OMNI - AUCUN SIGNAL` etaient trop pauvres;
- elles indiquaient seulement qu'OMNI n'avait pas trouve de setup, sans donner les informations utiles;
- en plus, OMNI ecrivait `NO_SIGNAL` avant `ComputeContext()`, donc le contexte technique et externe etait absent sur ces lignes.

Corrections appliquees:

- `EA_OMNI.mq5`: `ComputeContext()` est maintenant execute avant `NO_SIGNAL`;
- `monitor.sh` et `monitor_multi.sh`: les alertes `NO_SIGNAL` affichent maintenant:
  - paire, timeframe, session;
  - etat clair: aucun setup complet, aucun ordre envoye;
  - spread et ATR;
  - news proches;
  - Trading Central: fraicheur, biais, score, confiance, RR, assessment, publication locale GMT+1, raison;
  - IA par paire: multiplicateur et raison;
  - macro et news globales;
  - contexte OMNI si la ligne CSV le contient.

Note operationnelle:

- les scripts Telegram corriges sont actifs immediatement;
- le contexte OMNI complet dans les lignes `NO_SIGNAL` sera visible apres rechargement de l'EA compile corrige;
- source/binaire deployes dans umed:
  - `EA_OMNI.mq5`: `4e1b8b800d900a55d1b63e6c53e0588159c67ea417afafab462d36a21c2d48e4`;
  - `EA_OMNI.ex5`: `c5212dd9a7d58ae0fd429ff905e6a6c6c10d1b07b2743a96331bbbc05290895f`.

## Telegram multi-destinataires - 2026-06-29

Demande utilisateur:

- ajouter le destinataire Telegram `7514084927` pour qu'il recoive aussi les notifications OMNI.

Correction appliquee:

- `/opt/mt5-monitor/monitor.env`: `TELEGRAM_CHAT_ID` contient maintenant 2 destinataires;
- les scripts Telegram acceptent des IDs separes par virgule, point-virgule ou espace;
- les erreurs d'envoi Telegram sont journalisees par destinataire, sans bloquer les autres destinataires.

Fichiers deployes sur le VPS:

| Fichier | SHA-256 VPS |
|---|---|
| `/opt/mt5-monitor/monitor.sh` | `81ed474635887ae2f7cf8d7bc398539c52438b70a583b8ddd92f9f8988f5acc0` |
| `/opt/mt5-monitor/monitor_multi.sh` | `94bbe6016ab878876fe91c5651316aa6f9b4bc911640d726538cc657ce2ce8d3` |
| `/opt/mt5-monitor/cron_notify.sh` | `ca14af1ebc44216d1ae39c7a7c639cc0ac3256d852551a079840682f51354ca9` |
| `/opt/mt5-monitor/cron_summary.sh` | `1521eab19c3a1efc0f3999295dc82686501dd81d213469bea33cf041afb55e5f` |
| `/opt/mt5-monitor/tc_signals.sh` | `5232875316ed1d1bb5d137d3024da5d3f159fded9c4d4a5e8e64a36198ac1ede` |
| `/opt/mt5-monitor/tc_signals.py` | `b8cd7147b27f00083a2f4ad8f20b11b1faa62150496871ce5fbf71951e9b829c` |
| `/opt/mt5-monitor/ai_regime.sh` | `fa8361fee34840371eb442d864a5f01053f6966bc4521f79728dcd1c4e2a3708` |
| `/opt/mt5-monitor/ai_pairs.sh` | `ec3b533876ab908635cd8f1ecc1624b9816190c119985065ce3ea5505059d569` |
| `/opt/mt5-monitor/macro_live.sh` | `9eb073a608c9a85e438deb8303dbf5d1b7fdbbc2f2ae32307fa70cff3dd365f8` |

Validation:

- `bash -n` OK sur tous les scripts deployes;
- `python -m py_compile /data/tc_signals.py` OK dans `tc-scraper`;
- premier test Telegram vers `7514084927`: refuse avec `Bad Request: chat not found`, car le bot n'etait pas encore demarre par le destinataire;
- apres demarrage du bot par le destinataire: test Telegram OK.

Interpretation:

- la configuration VPS est prete;
- le prochain message OMNI/cron/IA partira vers les deux destinataires;
- si un destinataire bloque le bot plus tard, l'erreur sera journalisee pour cet ID sans bloquer l'autre destinataire.

## Verification post-rattachement OMNI - 2026-06-29

Etat observe apres recompilation/rattachement utilisateur:

- `EA_OMNI_VPS_FREQ_H1.csv` est bien alimente dans le Common Files du conteneur `metatrader-5-umed-mt5-1`;
- lignes shadow observees:
  - `NO_SIGNAL` sur plusieurs paires, avec session, regime, ADX/RSI, TC et contexte;
  - `OBS_SIGNAL` observe sur `AUDUSDm`, donc le moteur de detection shadow fonctionne et journalise un signal theorique sans ordre;
  - `BTCUSDm` et `XAGUSDm` apparaissent avec `TC_MISSING`, attendu tant qu'aucun fichier `AI_TC_BTCUSD.txt` ou `AI_TC_XAGUSD.txt` n'est produit;
  - `XAUUSDm`, `USDJPYm`, `USDCHFm`, `NZDUSDm` lisent bien les donnees TC enrichies.

Incoherence corrigee:

- certaines lignes `NO_SIGNAL` affichaient `AI_PENDING/NEWS_PENDING/MACRO_PENDING` alors que les fichiers etaient presents;
- cause: `ComputeContext()` journalisait le contexte avant de rafraichir les statuts IA/news/macro, sauf quand un vrai signal declenchait ensuite `CalculateLot()`;
- correction: ajout de `RefreshExternalStatusForLog()` appele dans `ComputeContext()`;
- l'appel ne declenche pas DeepSeek embarque: si `UseEmbeddedAI=true`, le statut est note `AI_EMBEDDED` sans WebRequest;
- `MarkExternalEvent()` deduplique maintenant les codes pour eviter `AI_MISSING,AI_MISSING`.

Compilation/deploiement:

- compilation locale `tools\compile.ps1 -Source src\EA_OMNI.mq5`: `0 errors, 0 warnings`;
- deploiement dans `metatrader-5-umed-mt5-1:/config/.wine/drive_c/Program Files/MetaTrader 5/MQL5/Experts/`;
- droits: `abc:abc`, mode `664`.

Hashes deployes:

| Fichier | SHA-256 |
|---|---|
| `EA_OMNI.mq5` / VPS Experts | `fa48daf5b89e1e244b06e1cba0946f2cdba7db35e1f56117493eeeda472573c2` |
| `EA_OMNI.ex5` / VPS Experts | `9a0ac15aac2ba4421dfaf1408a7ba0345088ea6db80cd811dd7f3b5973d5c049` |

Note operationnelle:

- l'instance deja attachee garde l'ancien code en memoire;
- pour activer cette correction de journalisation `NO_SIGNAL`, detacher puis rattacher OMNI une derniere fois;
- la correction ne change ni la strategie, ni les entrees, ni les sorties, ni le calcul du risque.

## Filtre Telegram NO_SIGNAL - 2026-06-29

Demande utilisateur:

- tout journaliser, mais ne pas saturer Telegram avec tous les `NO_SIGNAL` H1;
- continuer a recevoir tous les signaux achat/vente, signaux shadow, blocages, erreurs et alertes importantes.

Correction appliquee:

- les lignes `NO_SIGNAL` continuent d'etre lues et stockees par le monitor;
- Telegram n'envoie plus tous les `NO_SIGNAL`;
- mode actif dans `/opt/mt5-monitor/monitor.env`:
  - `TELEGRAM_NOTIFY_NO_SIGNAL=1`;
  - `TELEGRAM_NOTIFY_NO_SIGNAL_MODE=important`;
  - `TELEGRAM_NO_SIGNAL_COOLDOWN_MIN=360`;
  - `TELEGRAM_NO_SIGNAL_TC_REQUIRED="XAUUSD EURUSD USDJPY GBPUSD USDCHF AUDUSD USDCAD NZDUSD"`.

Regles du mode `important`:

- envoie si une grosse news est proche;
- envoie si une donnee externe est absente, perimee ou invalide: `AI_*`, `NEWS_*`, `MACRO_*`, `TC_STALE`, `TC_INVALID`, `TC_DETAIL_*`;
- envoie si Trading Central est attendu mais absent sur une paire de la liste TC principale;
- envoie si Trading Central est tres fort (`TCscore=STRONG` ou `TCconf>=80`) mais OMNI ne valide pas de setup;
- envoie si le contexte OMNI est absent du CSV;
- anti-spam: meme paire + meme raison = au maximum une notification toutes les 360 minutes.

Fichiers deployes:

| Fichier | SHA-256 VPS |
|---|---|
| `/opt/mt5-monitor/monitor.sh` | `4bf62944214befb5b8980dc51fc6f01f866643092979ce5658fe8bb1b83bb676` |
| `/opt/mt5-monitor/monitor_multi.sh` | `dd6b24778840d0f00289932bdcb9064a9497231c8107c2658502f9e2cf556fd5` |

Validation:

- `bash -n /opt/mt5-monitor/monitor.sh /opt/mt5-monitor/monitor_multi.sh`: OK;
- aucune recompilation OMNI necessaire;
- changement actif des le prochain cycle monitor/cron.

## Audit OMNI Shadow semaine 1 - 2026-07-04

Contexte:

- checklist utilisateur datee du 2026-07-03;
- verification executee le 2026-07-04 sur `vps-mt5`;
- objectif: verifier la coherence apres une semaine shadow et decider si la micro-execution demo est raisonnable.

### Correctifs appliques pendant l'audit

1. Restauration de la trace locale OMNI:

- le VPS contenait bien `EA_OMNI.mq5` et `EA_OMNI.ex5`;
- le dossier local `src/` etait vide au moment de l'audit;
- copie restauree depuis `metatrader-5-umed-mt5-1` vers le workspace local.

Hashes restaures:

| Fichier | SHA-256 |
|---|---|
| `src/EA_OMNI.mq5` | `fa48daf5b89e1e244b06e1cba0946f2cdba7db35e1f56117493eeeda472573c2` |
| `src/EA_OMNI.ex5` | `9a0ac15aac2ba4421dfaf1408a7ba0345088ea6db80cd811dd7f3b5973d5c049` |

2. Correction Telegram HTML:

- le monitor rejetait certaines alertes Telegram quand le contexte OMNI contenait des caracteres interpretes comme balises HTML, exemple erreur Telegram `Unsupported start tag "20"`;
- ajout d'un `html_sanitize()` dans `monitor.sh` et `monitor_multi.sh`;
- les balises utiles `<b>`, `<i>`, `<code>` restent autorisees, le contexte brut est echappe;
- securisation complementaire: si la note IA est vide, `ai_note=NULL` au lieu d'une chaine vide.

Hashes deployes:

| Fichier | SHA-256 VPS |
|---|---|
| `/opt/mt5-monitor/monitor.sh` | `cbc33407934c27313e0f58605c8480e20a83bf780da860ddcd8dace0978420b2` |
| `/opt/mt5-monitor/monitor_multi.sh` | `2f7cd8bda85e2f835d657190a6366d71d4e2eea7780cbd0549145210845fbe40` |

Validation:

- `bash -n /opt/mt5-monitor/monitor.sh /opt/mt5-monitor/monitor_multi.sh`: OK.

### Etat infrastructure

| Point | Resultat |
|---|---|
| Horloge VPS | `2026-07-04 09:22 UTC` |
| `metatrader-5-umed-mt5-1` | running, 0 restart depuis `2026-07-03 09:37 UTC` |
| `trading-pg-db-1` | running, 0 restart depuis `2026-07-03 09:37 UTC` |
| `tc-scraper` | running, 0 restart depuis `2026-07-03 09:37 UTC` |
| `mt5-backtest-mt5-1` | running, 0 restart depuis `2026-07-03 09:37 UTC` |
| Cron monitor | actif toutes les 5 minutes via `/etc/cron.d/mt5-monitor` |
| Cron IA/news/macro | actif via `/etc/cron.d/mt5-ai` |
| Cron TC VPS | desactive/commented: `# 17 */6 * * * ... tc_signals.sh` |
| Tunnel/VPN/proxy TC visible | aucun tunnel SSH/VPN/proxy residentiel detecte; seulement des `docker-proxy` normaux |

Conclusion infrastructure:

- le systeme est vivant et les crons fonctionnent;
- on ne peut pas affirmer "7 jours sans crash" car les conteneurs ont redemarre le 2026-07-03;
- depuis ce redemarrage: 0 restart conteneur observe;
- point critique: TC n'est pas autonome sur VPS. Les fichiers TC frais existent, mais ils viennent tres probablement du refresh local/manual, pas d'un cron VPS fiable.

### Etat fichiers externes au 2026-07-04

| Source | Etat |
|---|---|
| `AI_NEWS.txt` | frais, valeur `1.0` |
| `AI_MACRO.txt` | frais, valeur `0.8` |
| `AI_RISK.txt` | frais, valeur `0.80` |
| `AI_RISK_<PAIR>.txt` | frais pour les 8 paires principales |
| `AI_TC_<PAIR>.txt` | frais pour les 8 paires principales |
| `BTCUSD` / `XAGUSD` TC | manquants, attendu tant que TC ne produit pas ces fichiers |

TC actuel observe:

| Paire | Score | Publication locale | Action |
|---|---:|---|---|
| XAUUSD | `0.750` | `2026-07-03 18:47 GMT+1` | GOOD |
| EURUSD | `-0.750` | `2026-07-04 04:02 GMT+1` | GOOD |
| USDJPY | `0.750` | `2026-07-04 04:02 GMT+1` | GOOD |
| GBPUSD | `-0.750` | `2026-07-04 04:02 GMT+1` | GOOD |
| USDCHF | `0.750` | `2026-07-04 04:02 GMT+1` | GOOD |
| AUDUSD | `0.750` | `2026-07-04 04:02 GMT+1` | GOOD |
| USDCAD | `0.950` | `2026-07-04 04:02 GMT+1` | STRONG |
| NZDUSD | `-0.750` | `2026-07-03 20:38 GMT+1` | GOOD |

### Audit Trading Central

| Question | Verdict |
|---|---|
| VPN/Proxy VPS operationnel ? | Non detecte. Pas de tunnel/proxy visible. |
| `tc_signals.sh` relance via cron ? | Non en actif: ligne cron TC commentee. Dernier log VPS: session Exness expiree / aucun appel fibi. |
| `tc_fetch_pw.py` capture tous les signaux du jour ? | Non. Il parcourt la liste de paires et ecrit un seul etat courant par paire. |
| Historique TC en PostgreSQL ? | Non. `AI_TC_<PAIR>.txt` et `AI_TC_DETAIL_<PAIR>.txt` sont ecrases a chaque fetch. |
| Horizon intraday/ST/MT capture ? | `horizon` est capture, mais un seul horizon/record est stocke par paire; pas de separation `intraday`, `shortTerm`, `mediumTerm`. |
| OMNI utilise differemment les horizons TC ? | Non. OMNI lit `TCbias`, niveaux, RR, score, mais ne route pas encore differemment Intraday vs ST/MT. |
| Couverture dynamique TC ? | Non. `TC_PAIRS` est une liste statique de 8 paires. |
| Commentaires TC captures ? | Partiel: `title` est capture; les commentaires longs/mots-cles riches ne sont pas exploites. |
| Probabilites TC capturees ? | Non visible comme champ dedie; le scoring actuel derive `score_action` et `score_confidence` depuis RR/assessment/niveaux. |

Decision TC:

- ne pas passer en micro-execution tant que TC reste manuel si `UseTCConfluence=true`;
- action utile: creer une table `tc_signals` et archiver chaque fetch avec `published`, `horizon`, `score`, `levels`, `comment`, `source`, au lieu d'ecraser uniquement les fichiers pont.

### Audit IA / regime / indicateurs

| Point | Verdict |
|---|---|
| `ai_pairs.sh` | ecrit des multiplicateurs par paire, pas des verdicts binaires; plage effective `[0.3,1.3]` avec plafonnement si TC/news/FRED manquent. |
| `ai_regime.sh` | ecrit `AI_RISK.txt`, multiplicateur defensif `[0.3,1.0]`; FRED utilise VIX et spread credit HY. |
| `macro_live.sh` | ecrit `AI_MACRO.txt`, actuellement `0.8`; utilise `macro_live.py` dans `mt5-backtest-mt5-1`. |
| `ComputeContext()` | calcule et journalise regime, session, tendance EMA, ADX, RSI, TC et statuts externes. |
| Indicateurs OMNI | ATR, EMA, ADX, RSI, Bollinger, Donchian, swings. Pas de MACD/Stochastic redondants. |
| TradingView/MCP | pas ajoute pour indicateurs standards; architecture shell/Python suffisante a ce stade. |
| TC niveaux en shadow | oui: `ApplyTCShadowPlan()` peut recalculer SL/TP shadow avec pivot/support/resistance/targets si TC est fort et aligne. |

### Mesures semaine shadow

Source: `EA_OMNI_VPS_FREQ_H1.csv` + `forward_trades`, fenetre ingeree sur 7 jours.

| Mesure | Valeur |
|---|---:|
| Lignes CSV OMNI | 1175 |
| Lignes PostgreSQL analysees | 1176 |
| `NO_SIGNAL` | 848 |
| `OBS_SIGNAL` | 310 |
| `BLOCK_POSITION_OPEN` | 14 |
| `OBS_LOT_OR_MARGIN` | 4 |

Signaux par paire:

| Paire | OBS_SIGNAL |
|---|---:|
| USDJPYm | 35 |
| USDCHFm | 34 |
| USDCADm | 33 |
| AUDUSDm | 32 |
| BTCUSDm | 32 |
| GBPUSDm | 30 |
| NZDUSDm | 30 |
| EURUSDm | 29 |
| XAUUSDm | 28 |
| XAGUSDm | 27 |

Signaux par regime:

| Regime | OBS_SIGNAL |
|---|---:|
| TENDANCE | 238 |
| VOLATILITE | 56 |
| MEAN-REVERSION | 16 |

Signaux par session:

| Session | OBS_SIGNAL |
|---|---:|
| Asia_Sydney_Tokyo | 98 |
| London | 74 |
| Overlap_London_NewYork | 71 |
| NewYork | 40 |
| Tokyo | 15 |
| Sydney | 12 |

Utilisation externe sur `OBS_SIGNAL`:

| Statut | Count | Ratio |
|---|---:|---:|
| AI_OK | 267 / 310 | 86.1% |
| NEWS_OK | 285 / 310 | 91.9% |
| MACRO_OK | 287 / 310 | 92.6% |
| TC_OK | 86 / 310 | 27.7% |
| TC_STALE | 165 / 310 | 53.2% |
| TC_MISSING | 59 / 310 | 19.0% |

Risque:

| Mesure | Resultat |
|---|---:|
| Lignes avec `risk_final` | 314 |
| `risk_final` max | 2.00% |
| `risk_cap` | 8.00% |
| depassements `risk_final > risk_cap` | 0 |
| depassements `risk_final > 8` | 0 |
| `strict_cap=Y` | 32 |
| `confirm_cap=Y` | 0 |
| `max_cap=Y` | 0 |

Whiplash:

- inversions BUY/SELL sur la meme paire en moins de 3 bougies H1: `68 / 310`;
- ratio: `21.9%`;
- seuil de validation utilisateur: `< 10%`;
- statut: echec du critere, necessite filtre anti-whiplash avant micro-execution.

IA shadow:

| Avis IA | Count |
|---|---:|
| ATTENDRE | 187 |
| REFUSE | 93 |
| ACCEPTE | 28 |
| IA_INDISPONIBLE | 2 |

News shadow:

| Flag | Count |
|---|---:|
| CALME | 172 |
| ? | 109 |
| NEWS | 29 |

Remarque: les `?` sur news dans PostgreSQL indiquent que le monitor n'a pas toujours pu qualifier le calendrier au moment de l'analyse. C'est a ameliorer avant micro-execution.

### Performance shadow / PF

Statut: non calculable proprement avec les donnees actuelles.

Cause:

- `OBS_SIGNAL` journalise l'entree theorique, SL, TP et risque;
- aucune table ne marque ensuite si le SL ou TP theorique a ete touche;
- il n'existe pas encore de `shadow_outcomes` avec `hit_tp`, `hit_sl`, `time_to_hit`, `MFE`, `MAE`, `result_R`;
- donc PF, drawdown theorique et ratio SL/TP touches ne peuvent pas etre verifies scientifiquement sur la semaine.

Conclusion: le critere `PF > 1.0` n'est pas valide, non pas parce que PF est mauvais, mais parce que la mesure n'existe pas encore.

### Decision micro-execution demo

| Critere | Condition | Resultat |
|---|---|---|
| Stabilite technique | 0 crash / erreur critique | Partiel: 0 restart depuis 2026-07-03, mais pas 7 jours prouves |
| Donnees externes | TC_OK et AI_OK > 80% | Echec: AI_OK 86.1%, TC_OK 27.7% |
| Risque | `risk_final <= 8%` | OK: 0 depassement |
| Drawdown shadow | max < 20% | Non mesurable sans table outcomes |
| Performance | PF > 1.0 | Non mesurable sans table outcomes |
| Cohérence | whiplash < 10% | Echec: 21.9% |

Verdict:

- pas de GO pour `DiagnosticOnly=false` aujourd'hui;
- GO pour continuer shadow avec systeme plus propre;
- conditions minimales avant micro-demo:
  1. rendre TC autonome ou assumer officiellement un refresh local planifie;
  2. ajouter un tracker de resultats shadow;
  3. reduire le whiplash;
  4. baisser le profil micro-demo prevu a `RiskPercentBase=1`, `MaxTradesPerDay=3` quand le passage sera decide.

### Actions recommandees, ordre utile

1. `shadow_outcomes`

- creer une table PostgreSQL `shadow_outcomes`;
- pour chaque `OBS_SIGNAL`, suivre pendant N bougies si SL/TP theorique est touche;
- stocker `result_R`, `hit`, `bars_to_hit`, session, regime, TC_OK/TC_STALE, AI_OK, news;
- cela donnera enfin PF, DD, paires rentables, sessions utiles, strategie gagnante/perdante.

2. Anti-whiplash

- ajouter un mode shadow mesurable:
  - bloquer inversion sur meme paire si signal inverse arrive sous 3 bougies;
  - exception seulement si ADX fort, TC fort dans le nouveau sens, et news/macro non defensifs;
  - journaliser `BLOCK_WHIPLASH`.

3. TC robuste

- laisser le cron TC VPS desactive tant que Cloudflare bloque;
- formaliser le refresh local ou tunnel:
  - `TC_HEADLESS=0 python tools\tc_fetch_pw.py` apres login local;
  - ou service proxy residentiel si on veut automatiser depuis VPS;
- archiver les signaux TC dans PostgreSQL pour mesurer TC au lieu d'ecraser les fichiers.

4. Profil micro-demo futur

- ne pas modifier maintenant l'EA attache en shadow;
- preparer un `.set` micro-demo separe avec:
  - `DiagnosticOnly=false`;
  - `AllowDemoOnly=true`;
  - `RiskPercentBase=1`;
  - `RiskPercentMax=8`;
  - `MaxTradesPerDay=3`;
  - `UseTCConfluence=true` seulement si TC refresh est fiable.

## Correctif garde marche et mesure shadow - 2026-07-04

### Probleme detecte

Anomalie confirmee: des scripts IA/news/macro tournaient alors que le Forex etait ferme.

Effet observe dans `/var/log/mt5-cron-events.log` avant patch:

- `ai_news_window.sh` tournait toutes les 10 minutes et reecrivait `AI_NEWS.txt`;
- `ai_pairs.sh` a tourne a `2026-07-04 09:00 UTC`;
- cela consommait des appels IA/API inutiles pour Forex pendant le week-end;
- les cryptos doivent rester autorisees 24/7, donc le blocage ne doit pas etre global.

### Patch applique

Ajout d'un garde commun:

- fichier: `tools/market_guard.sh`;
- deploiement VPS: `/opt/mt5-monitor/market_guard.sh`;
- horaires Forex utilises: dimanche 22:00 -> vendredi 22:00 en `MARKET_TZ=Africa/Lagos`;
- cryptos autorisees 24/7: BTC, ETH, SOL, BNB, XRP, ADA, DOGE, LTC, BCH, DOT, LINK, AVAX, TRX, MATIC/POL, USDT;
- override explicite: `AI_FORCE_RUN_WHEN_MARKET_CLOSED=1`.

Scripts modifies pour sortir avant tout appel reseau/DeepSeek quand Forex est ferme et qu'aucune crypto n'est ciblee:

- `tools/ai_pairs.sh`;
- `tools/ai_regime.sh`;
- `tools/ai_news_window.sh`;
- `tools/macro_live.sh`;
- `/opt/mt5-monitor/monitor.sh`;
- `/opt/mt5-monitor/monitor_multi.sh`.

Le monitor Telegram/Gmail est aussi protege:

- pour une paire Forex hors marche, l'avis post-signal devient `IA_REPORTEE`;
- aucun appel DeepSeek n'est lance;
- pour `BTCUSDm` et autres cryptos reconnues, l'appel reste autorise.

Variables ajoutees au VPS:

```text
AI_MARKET_GUARD=1
MARKET_TZ=Africa/Lagos
AI_FORCE_RUN_WHEN_MARKET_CLOSED=0
```

### Bug silencieux trouve pendant le test

Un premier test a revele un bug important dans la detection crypto: le motif `USDC` classait a tort `USDCAD` et `USDCHF` comme cryptos.

Correction appliquee:

- suppression du motif trop large `*USDC*`;
- verification apres correction:
  - `USDCADm` -> IA bloquee hors Forex;
  - `BTCUSDm` -> IA autorisee hors Forex;
  - liste Forex seule -> aucune paire autorisee;
  - liste avec `BTCUSD ETHUSD` -> seules ces cryptos passent.

### Verification VPS apres patch

Tests manuels executes sur le VPS, Forex ferme:

```text
[ai_pairs 2026-07-04] SKIP_MARKET_CLOSED forex_closed tz=Africa/Lagos open=sun22-fri22 crypto_allowed=1
[ai_regime 2026-07-04] SKIP_MARKET_CLOSED forex_closed tz=Africa/Lagos open=sun22-fri22 crypto_allowed=1
[ai_news 09:43] SKIP_MARKET_CLOSED forex_closed tz=Africa/Lagos open=sun22-fri22 crypto_allowed=1
[macro_live] SKIP_MARKET_CLOSED forex_closed tz=Africa/Lagos open=sun22-fri22 crypto_allowed=1
```

Conclusion: les prochains cron peuvent encore s'executer, mais ils sortent proprement sans appeler IA/news/macro pour Forex ferme.

### Mesure shadow: la semaine n'est pas perdue

La semaine shadow n'a pas servi a rien. Elle a donne:

- volume de signaux: `310 OBS_SIGNAL`;
- volume de non-signaux: `848 NO_SIGNAL`;
- whiplash mesure: `68 / 310`, soit `21.9%`;
- risque final borne: `0 depassement risk_final > risk_cap`;
- faiblesse TC: `TC_OK` insuffisant et beaucoup de `TC_STALE`;
- faiblesse de mesure: aucun suivi TP/SL theorique n'existait encore.

Ce qui manquait n'etait pas le shadow, mais le suivi apres signal.

### Table `shadow_outcomes`

Ajout d'une base de mesure PostgreSQL:

- fichier: `infra/vps/trading-pg/migrate_shadow_outcomes.sql`;
- script: `infra/vps/mt5-monitor/shadow_outcomes_seed.sh`;
- deploiement VPS:
  - `/opt/mt5-monitor/migrate_shadow_outcomes.sql`;
  - `/opt/mt5-monitor/shadow_outcomes_seed.sh`.

Resultat du seed:

```text
[shadow_outcomes] total=310 pending_ohlc=310 plan_incomplete=0 resolved=0 tp=0 sl=0
```

Interpretation:

- les 310 signaux shadow sont maintenant stockes comme objets mesurables;
- aucun plan n'est incomplet: entree, SL et TP existent;
- aucun TP/SL n'est encore resolu, car le resolveur OHLC n'est pas encore branche;
- statut actuel attendu: `PENDING_OHLC`.

### Difference importante: IA post-signal vs sources au moment du signal

Il y a deux mesures differentes:

- `forward_trades.ai_verdict`: avis DeepSeek du monitor apres le signal;
- `shadow_outcomes.ai_status/news_status/macro_status/tc_status`: etat des sources lu dans le contexte OMNI au moment de la decision.

Pour juger si OMNI a decide avec des donnees fraiches, il faut regarder les champs `*_status` extraits de `ea_context`, pas seulement l'avis IA post-signal.

Extraction actuelle dans `shadow_outcomes`:

```text
AI_PENDING,NEWS_PENDING,MACRO_PENDING,TC_STALE   161
AI_PENDING,NEWS_PENDING,MACRO_PENDING,TC_OK       82
AI_PENDING,NEWS_PENDING,MACRO_PENDING,TC_MISSING  59
AI_OK,NEWS_OK,MACRO_OK,TC_STALE                    4
AI_OK,NEWS_OK,MACRO_OK,TC_OK                       3
AI_OK,NEWS_MISSING,MACRO_OK,TC_OK                  1
```

Conclusion: une grande partie de la semaine a ete utile pour detecter que les sources externes etaient encore souvent `PENDING` dans le contexte EA. Ce n'est pas une preuve que la strategie est mauvaise; c'est une preuve que la mesure et la fraicheur des donnees doivent etre stabilisees avant micro-execution.

### TC dans les signaux shadow

Ventilation par paire dans `shadow_outcomes`:

```text
USDJPYm  35 signaux, TC_OK 11, TC_STALE 24, TC_MISSING 0
USDCHFm  34 signaux, TC_OK 10, TC_STALE 24, TC_MISSING 0
USDCADm  33 signaux, TC_OK 11, TC_STALE 22, TC_MISSING 0
AUDUSDm  32 signaux, TC_OK 16, TC_STALE 16, TC_MISSING 0
BTCUSDm  32 signaux, TC_OK 0,  TC_STALE 0,  TC_MISSING 32
GBPUSDm  30 signaux, TC_OK 11, TC_STALE 19, TC_MISSING 0
NZDUSDm  30 signaux, TC_OK 9,  TC_STALE 21, TC_MISSING 0
EURUSDm  29 signaux, TC_OK 8,  TC_STALE 21, TC_MISSING 0
XAUUSDm  28 signaux, TC_OK 10, TC_STALE 18, TC_MISSING 0
XAGUSDm  27 signaux, TC_OK 0,  TC_STALE 0,  TC_MISSING 27
```

Scores TC extraits:

```text
score vide   230
GOOD          52
WATCH_ONLY    24
STRONG         4
```

Conclusion: TC fonctionne pour plusieurs paires, mais la couverture/age/scoring n'est pas encore assez propre pour valider une micro-execution. BTCUSD et XAGUSD n'ont pas de vote TC, ce qui est acceptable si OMNI journalise `TC_MISSING` et n'amplifie pas via TC.

### Ce qu'il reste pour mesurer vraiment "ce qui marche"

Etape suivante indispensable: resolveur OHLC shadow.

Il devra, pour chaque ligne `shadow_outcomes`:

1. lire les bougies apres `signal_dt`;
2. verifier si le TP ou le SL theorique est touche en premier;
3. stocker:
   - `hit=TP/SL/BOTH/EXPIRED`;
   - `bars_to_hit`;
   - `result_R`;
   - `mfe_r`;
   - `mae_r`;
   - session, regime, TC_OK/STALE/MISSING, AI_OK/PENDING, news.

Ensuite seulement on pourra calculer proprement:

- Profit Factor shadow;
- drawdown theorique;
- paires utiles/inutiles;
- sessions rentables;
- effet reel de TC;
- effet reel de news/FRED/DeepSeek;
- whiplash couteux ou utile.

### Statut operationnel

- Pas de modification EA necessaire pour ce patch;
- pas de recompilation OMNI necessaire;
- pas de reattachement obligatoire pour ce correctif;
- scripts VPS deployes et valides par `bash -n`;
- garde marche actif;
- table `shadow_outcomes` creee et remplie;
- prochaine grosse modification EA utile: journaliser/exporter les OHLC ou fournir un flux OHLC propre au resolveur shadow.

## Resolution OHLC des signaux shadow - 2026-07-05

### Correction de la lacune shadow

Constat utilisateur accepte: le shadow devait mesurer la valeur des signaux, pas seulement stocker les decisions. La resolution TP/SL aurait du etre branchee plus tot.

Correctif applique:

- ajout de `/opt/mt5-monitor/shadow_resolve.sh`;
- ajout de `/opt/mt5-monitor/shadow_resolve_mt5.py`;
- source prix: API MetaTrader5 dans le conteneur `metatrader-5-umed-mt5-1`;
- compte/source: Exness demo `Exness-MT5Trial9`;
- timeframe de resolution: `M1` quand disponible;
- unite de mesure: `R`:
  - `+xR` si TP touche;
  - `-1R` si SL touche;
  - resultat au close de l'horizon si ni TP ni SL;
  - `PENDING_MORE_BARS` si le marche n'a pas encore imprime assez de bougies apres le signal.

Correction technique necessaire dans le conteneur MT5:

- le Python Windows du conteneur avait `numpy 2.0.2`;
- le module `MetaTrader5 5.0.36` ne chargeait pas (`numpy.core.multiarray failed to import`);
- correction appliquee: downgrade vers `numpy 1.26.4`;
- test API MT5 OK apres correction: terminal connecte, compte Exness visible, bougies `M1/H1` lisibles.

### Resultat de resolution

Execution:

```text
[shadow_resolve] USDJPYm: 7140 bars M1
[shadow_resolve] AUDUSDm: 7136 bars M1
[shadow_resolve] XAUUSDm: 6651 bars M1
[shadow_resolve] BTCUSDm: 9228 bars M1
[shadow_resolve] NZDUSDm: 7077 bars M1
[shadow_resolve] GBPUSDm: 7073 bars M1
[shadow_resolve] XAGUSDm: 6238 bars M1
[shadow_resolve] USDCADm: 6659 bars M1
[shadow_resolve] EURUSDm: 6662 bars M1
[shadow_resolve] USDCHFm: 6655 bars M1
[shadow_resolve] done EXPIRED=29 PENDING_MORE_BARS=27 SL_HIT=168 TP_HIT=86
COPY 310
UPDATE 310
```

Statuts:

| Statut | Count | Lecture |
|---|---:|---|
| `SL_HIT` | 168 | stop theorique touche |
| `TP_HIT` | 86 | objectif theorique touche |
| `EXPIRED` | 29 | ni TP ni SL dans l'horizon; resultat pris au dernier close de l'horizon |
| `PENDING_MORE_BARS` | 27 | signaux trop proches de la fermeture Forex / pas assez de bougies encore |

Signaux finalisables: `283 / 310`, soit `91.3%`.

### KPI global en R

Source: vue PostgreSQL `v_shadow_kpi`.

| Mesure | Resultat |
|---|---:|
| Signaux resolus | 283 |
| Signaux positifs | 108 |
| Signaux non positifs | 175 |
| Gain brut | `+136.0040R` |
| Perte brute | `-169.9117R` |
| Resultat net | `-33.9077R` |
| Expectancy moyenne | `-0.1198R / signal` |
| Profit Factor R | `0.8004` |
| Score brut en points de % risque | `-16.8858` |

Interpretation:

- en brut signal-par-signal, OMNI shadow semaine 1 est negatif;
- ce n'est pas un verdict "systeme impossible", mais c'est un refus clair de passer en micro-execution sans filtrage;
- le score `%` est un score theorique non executable tel quel, car il ne simule pas proprement les chevauchements de positions, la marge ni la sequence reelle d'ordres.

### Par paire

| Paire | Signaux resolus | Positifs | Avg R | Sum R | PF R |
|---|---:|---:|---:|---:|---:|
| BTCUSDm | 32 | 18 | 0.2768 | 8.8585 | 1.633 |
| XAUUSDm | 25 | 13 | 0.2706 | 6.7649 | 1.564 |
| USDJPYm | 34 | 15 | 0.0276 | 0.9388 | 1.051 |
| AUDUSDm | 29 | 12 | -0.0860 | -2.4935 | 0.844 |
| NZDUSDm | 25 | 11 | -0.1306 | -3.2639 | 0.767 |
| XAGUSDm | 23 | 7 | -0.2144 | -4.9322 | 0.680 |
| EURUSDm | 25 | 7 | -0.3434 | -8.5855 | 0.523 |
| GBPUSDm | 28 | 8 | -0.3220 | -9.0155 | 0.520 |
| USDCADm | 30 | 9 | -0.3610 | -10.8293 | 0.484 |
| USDCHFm | 32 | 8 | -0.3547 | -11.3500 | 0.489 |

Lecture:

- les seuls groupes clairement positifs sur cette semaine: `BTCUSDm`, `XAUUSDm`, `USDJPYm`;
- plusieurs majors detruisent la valeur en brut: surtout `USDCHFm`, `USDCADm`, `GBPUSDm`, `EURUSDm`;
- il ne faut pas charger toutes les paires de la meme maniere sans filtre.

### Par session

| Session | Signaux resolus | Positifs | Avg R | Sum R | PF R |
|---|---:|---:|---:|---:|---:|
| London | 72 | 31 | 0.0348 | 2.5064 | 1.061 |
| Asia_Sydney_Tokyo | 81 | 35 | 0.0163 | 1.3178 | 1.029 |
| Tokyo | 15 | 5 | -0.1663 | -2.4940 | 0.751 |
| Sydney | 11 | 4 | -0.2732 | -3.0049 | 0.516 |
| NewYork | 36 | 12 | -0.2618 | -9.4260 | 0.607 |
| Overlap_London_NewYork | 68 | 21 | -0.3354 | -22.8070 | 0.466 |

Lecture:

- Londres et Asia/Sydney/Tokyo sont legerement positifs;
- New York et surtout l'overlap Londres/New York sont mauvais sur cette semaine;
- cela contredit l'hypothese simpliste "overlap = meilleur". Pour OMNI semaine 1, l'overlap a surtout apporte whipsaw/SL.

### Par regime

| Regime | Signaux resolus | Positifs | Avg R | Sum R | PF R |
|---|---:|---:|---:|---:|---:|
| MEAN-REVERSION | 16 | 9 | 0.3273 | 5.2360 | 1.814 |
| TENDANCE | 212 | 81 | -0.0850 | -18.0157 | 0.861 |
| VOLATILITE | 55 | 18 | -0.3841 | -21.1280 | 0.376 |

Lecture:

- mean-reversion est prometteur, mais echantillon faible;
- volatilite est tres mauvais et doit etre reduit/bloque tant que non corrige;
- tendance produit beaucoup de signaux mais pas assez propres.

### Trading Central

Par statut brut:

| TC status | Signaux | Positifs | Avg R | Sum R | PF R |
|---|---:|---:|---:|---:|---:|
| TC_MISSING | 55 | 25 | 0.0714 | 3.9263 | 1.133 |
| TC_OK | 82 | 30 | -0.1478 | -12.1192 | 0.761 |
| TC_STALE | 146 | 53 | -0.1761 | -25.7148 | 0.714 |

Important: `TC_OK` seul ne suffit pas. La bonne lecture est l'alignement TC vs OMNI.

| Alignement TC | Signaux | Positifs | Avg R | Sum R | PF R |
|---|---:|---:|---:|---:|---:|
| TC_ALIGNED | 30 | 16 | 0.2472 | 7.4146 | 1.561 |
| TC_CONTRA | 23 | 4 | -0.5396 | -12.4103 | 0.326 |
| TC_NEUTRAL | 230 | 88 | -0.1257 | -28.9120 | 0.791 |

Lecture:

- TC est utile quand il est aligne avec OMNI;
- TC est dangereux si on ignore la contradiction;
- correction strategique logique: `TC_CONTRA` doit reduire fortement ou bloquer selon force/zone; `TC_ALIGNED` peut autoriser un renfort limite seulement si news/macro/IA ne sont pas defensifs.

### DeepSeek / avis IA post-signal

| Avis IA | Signaux | Positifs | Avg R | Sum R | PF R |
|---|---:|---:|---:|---:|---:|
| ACCEPTE | 27 | 14 | 0.0893 | 2.4118 | 1.186 |
| REFUSE | 86 | 32 | -0.0681 | -5.8527 | 0.890 |
| ATTENDRE | 169 | 62 | -0.1744 | -29.4668 | 0.714 |
| IA_INDISPONIBLE | 1 | 0 | -1.0000 | -1.0000 | n/a |

Lecture:

- l'avis IA a une valeur de tri;
- `ACCEPTE` est positif;
- `ATTENDRE` est franchement mauvais;
- `REFUSE` est moins mauvais que `ATTENDRE`, mais reste negatif;
- DeepSeek ne doit pas etre un decor: en shadow, son avis sert a classer les signaux.

### News

| News flag | Signaux | Positifs | Avg R | Sum R | PF R |
|---|---:|---:|---:|---:|---:|
| NEWS | 29 | 16 | 0.0490 | 1.4221 | 1.132 |
| CALME | 152 | 57 | -0.1091 | -16.5895 | 0.822 |
| ? | 102 | 35 | -0.1837 | -18.7403 | 0.715 |

Lecture:

- sample `NEWS` trop petit pour conclure qu'il faut amplifier les news;
- le vrai probleme est le `?`: trop de signaux n'avaient pas une qualification news propre.

### Sens BUY / SELL

| Sens | Signaux | Positifs | Avg R | Sum R | PF R |
|---|---:|---:|---:|---:|---:|
| BUY | 155 | 67 | -0.0208 | -3.2236 | 0.963 |
| SELL | 128 | 41 | -0.2397 | -30.6841 | 0.633 |

Lecture:

- BUY est presque neutre;
- SELL est mauvais sur cette semaine;
- il faut chercher si les shorts sont pris contre TC, contre session, ou dans des regimes de volatilite defavorables.

### Filtres candidats mesures

| Filtre | Signaux | Positifs | Avg R | Sum R | PF R |
|---|---:|---:|---:|---:|---:|
| Garder BTC/XAU/USDJPY | 91 | 46 | 0.1820 | 16.5622 | 1.373 |
| London + Asia/Sydney/Tokyo | 153 | 66 | 0.0250 | 3.8242 | 1.044 |
| IA `ACCEPTE` seulement | 27 | 14 | 0.0893 | 2.4118 | 1.186 |
| Exclure NewYork + Overlap | 179 | 75 | -0.0094 | -1.6747 | 0.984 |
| BUY seulement | 155 | 67 | -0.0208 | -3.2236 | 0.963 |
| Exclure VOLATILITE | 228 | 90 | -0.0561 | -12.7797 | 0.906 |

Lecture:

- le meilleur filtre simple observe: limiter a `BTCUSDm`, `XAUUSDm`, `USDJPYm`;
- TC aligne est aussi un filtre fort, mais seulement 30 signaux;
- les filtres doivent etre combines prudemment en shadow, pas transferes directement en execution.

### Verdict apres resolution

Pas de GO micro-execution.

Raisons:

1. PF global `0.8004`, negatif;
2. expectancy `-0.1198R/signal`;
3. trop de SL: `168 SL_HIT` vs `86 TP_HIT`;
4. overlap London/NewYork tres negatif;
5. regime `VOLATILITE` tres negatif;
6. TC seulement utile quand aligne, pas en statut brut;
7. encore `27` signaux pending faute de bougies apres fermeture.

Actions prioritaires:

1. ajouter un filtre anti-whiplash;
2. reduire ou bloquer le regime `VOLATILITE` tant qu'il reste sous PF 1;
3. traiter `TC_CONTRA` comme blocage/reduction forte;
4. autoriser renfort limite uniquement sur `TC_ALIGNED + IA ACCEPTE + sources fraiches + risque cap`;
5. etudier un profil shadow restreint `BTCUSDm/XAUUSDm/USDJPYm`;
6. relancer `shadow_resolve.sh` apres l'ouverture du Forex pour finaliser les 27 pending.

### Fichiers / hashes VPS

```text
/opt/mt5-monitor/shadow_resolve.sh       9725badbba908c55a2f403d8ca26fdaa87753e864b543043a42ebde33cf2a432
/opt/mt5-monitor/shadow_resolve_mt5.py   1bad6e60380344fecfef68ef6d49118782ac6fd26c6062e7e4ca83f156937802
/opt/mt5-monitor/migrate_shadow_outcomes.sql 4f5bd33ca2248f7c00e86eace092917e975d1f97895a07013a08838a65fa70d5
```

## Instrumentation shadow sans abandon - 2026-07-05 soir

Decision utilisateur: ne pas abandonner une strategie, une paire ou une brique externe parce qu'une semaine brute est negative. Le role du shadow est de comprendre les conditions de reussite/echec, puis de corriger.

### Principe applique

- Aucune paire n'est supprimee.
- Aucune strategie n'est supprimee.
- TC, DeepSeek, news, macro restent actifs comme briques mesurables.
- Une faiblesse detectee devient une hypothese a tester, pas une interdiction.
- Les filtres futurs doivent etre explicites, journalises, desactivables et mesurables.

### Ajouts de mesure appliques

1. Horizons multiples

Le resolveur shadow calcule maintenant:

- `r_1h`, `mfe_1h`, `mae_1h`, `hit_1h`;
- `r_3h`, `mfe_3h`, `mae_3h`, `hit_3h`;
- `r_6h`, `mfe_6h`, `mae_6h`, `hit_6h`;
- `r_12h`, `mfe_12h`, `mae_12h`, `hit_12h`;
- `r_24h`, `mfe_24h`, `mae_24h`, `hit_24h`.

Objectif: savoir si un signal etait bon vite, bon tard, mauvais immediatement, ou mal gere par le TP/SL.

2. Contexte normalise PostgreSQL

La vue `v_shadow_resolved` extrait maintenant depuis `ea_context`:

- regime;
- session;
- session_style;
- pair_fit;
- tendance;
- ADX;
- RSI;
- TCbias;
- TCtrend;
- TCrr;
- TCassess;
- TCscore;
- TCconf;
- tc_plan;
- tc_reason;
- tc_dist_atr;
- risk_raw;
- risk_pre;
- risk_def;
- risk_final;
- risk_cap;
- mult_ai;
- mult_news;
- mult_macro;
- mult_tc;
- mult_streak;
- strict_cap.

3. Strategie exacte pour les prochains signaux

Patch source `EA_OMNI.mq5`:

- ajout `g_setupCtx`;
- ajout `setup_family`;
- ajout `setup_reason`;
- ajout `strategy_mode`;
- ajout `auto_mode`;
- ajout `auto_fb`;
- ajout `meanrev`;
- ajout `mtf_mode`.

Limite: les 310 signaux historiques restent `UNKNOWN_LEGACY` pour la strategie exacte, car OMNI ne l'ecrivait pas encore dans le CSV au moment ou ils ont ete produits.

Compilation:

- compilation locale corrigee avec `C:\Program Files\MetaTrader 5\MetaEditor64.exe`;
- resultat: `0 errors, 0 warnings`;
- `.ex5` local copie dans `src\EA_OMNI.ex5`;
- `.ex5` deploye sur le VPS dans le dossier Experts du conteneur MT5;
- conclusion: les prochains signaux shadow, apres rechargement de l'EA compile sur les graphiques, doivent journaliser `setup_family/setup_reason`.

### Nouvelles vues PostgreSQL

Ajoutees:

- `v_shadow_kpi`;
- `v_shadow_kpi_by_symbol`;
- `v_shadow_kpi_by_session`;
- `v_shadow_kpi_by_regime`;
- `v_shadow_kpi_by_tc_alignment`;
- `v_shadow_kpi_by_ai_verdict`;
- `v_shadow_kpi_by_setup`;
- `v_shadow_kpi_by_external_status`;
- `v_shadow_kpi_by_risk_bucket`;
- `v_shadow_kpi_by_horizon`;
- `v_shadow_top_contexts`.

Ces vues permettent au futur dashboard, a Gmail, n8n ou une IA d'analyse de lire directement les performances par composant.

### Resultats multi-horizons apres recalcul

| Horizon | Signaux | Positifs | Avg R | Sum R | PF R | Avg MFE R | Avg MAE R |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1h | 310 | 149 | -0.0230 | -7.1261 | 0.871 | 0.3309 | 0.3773 |
| 3h | 310 | 140 | -0.0752 | -23.3245 | 0.728 | 0.5204 | 0.6150 |
| 6h | 310 | 151 | -0.0203 | -6.2945 | 0.941 | 0.8183 | 0.7817 |
| 12h | 310 | 127 | -0.0954 | -29.5807 | 0.805 | 1.0818 | 1.1038 |
| 24h | 310 | 124 | -0.1019 | -31.5757 | 0.818 | 1.4456 | 1.6058 |

Lecture:

- l'horizon 6h est le moins mauvais (`PF 0.941`);
- le signal a souvent du potentiel (`MFE` monte), mais subit aussi une forte excursion adverse (`MAE`);
- cela suggere un probleme de timing/filtrage/gestion de sortie, pas seulement "mauvaise paire" ou "mauvaise strategie".

### Risque par bucket

| Bucket risque | Signaux | Positifs | Avg R | Sum R | PF R |
|---|---:|---:|---:|---:|---:|
| risk_lt_0_75 | 81 | 28 | -0.2026 | -16.4117 | 0.671 |
| risk_0_75_1_25 | 133 | 48 | -0.1964 | -26.1274 | 0.688 |
| risk_1_25_1_75 | 66 | 29 | 0.0626 | 4.1314 | 1.113 |
| risk_ge_1_75 | 3 | 3 | 1.5000 | 4.5000 | n/a |

Lecture:

- risque faible ne veut pas dire signal meilleur;
- les meilleurs resultats etaient paradoxalement dans le bucket `1.25-1.75`, mais l'echantillon reste a verifier;
- il ne faut pas augmenter le risque global: il faut comprendre pourquoi les signaux que le moteur a deja mieux notes ont mieux marche.

### Checklist semaine 1 - reponses remplies

| # | Question | Resultat |
|---|---|---|
| 1 | Stabilite 7 jours | Partiel. Conteneurs visibles et cron actifs; pas de preuve parfaite de 7 jours sans crash, mais pas de restart critique observe sur la fenetre recente. |
| 2 | Whiplash | Echec. Environ 61-68 inversions rapides selon la methode; au-dessus du seuil <10%. |
| 3 | Donnees externes lues | Partiel. TC/IA/news/macro lus, mais beaucoup de `PENDING`, `STALE` ou `MISSING` dans le contexte historique. |
| 4 | Risque final | OK. `risk_final` max observe 2.00%, cap 8.00%, aucun depassement. |
| 5 | Drawdown theorique | Maintenant calculable via resultats R; a transformer en courbe d'equite shadow sequencee dans la prochaine passe. |
| 6 | PF theorique | Mesure disponible: PF global 24h finalisable `0.8004`, PF horizon 6h `0.941`. |
| 7 | Blocages / non-signaux | Mesure disponible: `848 NO_SIGNAL`, `310 OBS_SIGNAL`, `14 BLOCK_POSITION_OPEN`, `4 OBS_LOT_OR_MARGIN`. |
| 8 | Moment/session utile | London legerement positif; Asia/Sydney/Tokyo legerement positif; Overlap London/NewYork mauvais sur cette semaine. |
| 9 | SL/TP touches | `86 TP_HIT`, `168 SL_HIT`, `29 EXPIRED`, `27 PENDING_MORE_BARS`. |
| 10 | Performance sans TC | TC brut: `TC_MISSING` positif, `TC_OK` negatif, mais vraie lecture = alignement: `TC_ALIGNED` positif, `TC_CONTRA` tres negatif. |
| 11 | Performance par strategie | Impossible historiquement avec exactitude: anciens signaux `UNKNOWN_LEGACY`. Patch EA pret pour mesurer `setup_family/setup_reason` des prochains signaux. |
| 12 | Paires profit/perte | Positives: BTCUSDm, XAUUSDm, USDJPYm. Negatives: surtout USDCHFm, USDCADm, GBPUSDm, EURUSDm. A corriger par conditions, pas a supprimer. |

### Reponses TC ouvertes

| Point | Statut |
|---|---|
| VPN/proxy TC VPS | Non operationnel confirme. TC VPS reste fragile avec Cloudflare; refresh local reste le chemin fiable actuel. |
| Cron TC VPS | Desactive/commented precedemment; ne pas le reactiver sans session/proxy stable. |
| Multi-signaux TC | Non complet. Les fichiers `AI_TC_*` ecrasent le dernier signal; historique PostgreSQL `tc_signals` reste a creer. |
| Horizons TC Intraday/ST/MT | Pas encore separes proprement dans l'EA; le detail actuel capture un horizon mais OMNI ne differencie pas encore scalping vs trend selon horizon TC. |
| Commentaires/probabilites TC | Partiel. Le scoring extrait `score_reason`, `score_confidence`, RR, assessment; commentaires textuels riches et probabilites natives restent a enrichir. |
| Couverture dynamique TC | Non fait. Liste actuelle encore manuelle. |

### Reponses IA / regime

| Point | Statut |
|---|---|
| `ai_pairs.sh` | Ecrit des multiplicateurs par paire, pas un verdict binaire. |
| `ai_regime.sh` | Ecrit un multiplicateur global defensif, pas un trade. |
| Indicateurs OMNI | Set relativement minimal: ATR, EMA, ADX, RSI, Bollinger pour mean-reversion, swings/Donchian selon strategie; pas d'empilement TradingView inutile. |
| Regime | `RegimeName()` existe et journalise TENDANCE / MEAN-REVERSION / SCALP / RANGE / VOLATILITE selon mode. |
| TC niveaux shadow | `ApplyTCShadowPlan()` existe et peut utiliser pivot/niveaux TC pour recalculer entree/SL/TP shadow si confluence forte et proche du prix. |
| FRED/macro | `macro_live.sh` + `ai_regime.sh` utilisent deja FRED pour VIX/spread credit et macro; `finance-query` reste futur. |

### Nouvelle prochaine etape utile

Avant de modifier l'execution, faire une passe "analyse corrective" avec les nouvelles vues:

1. detecter les conditions qui transforment chaque paire negative en positive;
2. isoler les signaux ou `MFE` etait bon mais TP trop loin ou SL trop proche;
3. mesurer si l'horizon optimal est 1h, 3h, 6h, 12h ou 24h selon paire/session/regime;
4. corriger `TC_CONTRA` en reduction/blocage graduel;
5. ajouter anti-whiplash mesure, pas suppression;
6. compiler OMNI avec `setup_family/setup_reason` avant le prochain shadow.

## Acces PostgreSQL et compilation locale - 2026-07-05

### PostgreSQL: ecran noir explique

PostgreSQL n'est pas un bureau graphique. Se connecter au conteneur PostgreSQL comme si c'etait une machine avec interface donne un ecran noir ou un terminal vide: c'est normal. Le conteneur `trading-pg-db-1` est un service base de donnees headless.

Verification:

```text
trading-pg-db-1  postgres:16-alpine  5432/tcp  trading-pg_default
```

Connexion SQL directe OK:

```text
database=trading
user=trading
PostgreSQL 16.14
```

### Interface web ajoutee

Ajout d'Adminer pour consulter PostgreSQL sans bureau graphique:

```text
container: trading-pg-adminer
image: adminer:4
network: trading-pg_default
port: 127.0.0.1:18080 -> 8080
restart: unless-stopped
```

Acces recommande depuis le PC local:

```powershell
ssh -L 18080:127.0.0.1:18080 vps-mt5
```

Puis ouvrir:

```text
http://127.0.0.1:18080
```

Champs Adminer:

- Systeme: `PostgreSQL`;
- Serveur: `trading-pg-db-1`;
- Base: `trading`;
- Utilisateur: `trading`;
- mot de passe: utiliser la valeur du secret PostgreSQL existant, ne pas l'ecrire dans le rapport.

Decision de surete: Adminer n'est expose que sur `127.0.0.1` du VPS, pas publiquement via Internet.

### Chemin MT5 local corrige

Chemin donne par utilisateur:

```text
C:\Program Files\MetaTrader 5
```

Patch applique a `tools/compile.ps1`:

- MetaEditor: `C:\Program Files\MetaTrader 5\MetaEditor64.exe`;
- detection automatique du dossier `MQL5\Experts` sous `%APPDATA%\MetaQuotes\Terminal`.

Compilation locale OMNI:

```text
Result: 0 errors, 0 warnings, 3939 ms elapsed, cpu='X64 Regular'
EA compile -> C:\Users\hp\AppData\Roaming\MetaQuotes\Terminal\D0E8209F77C8CF37AD8BF550E51FF075\MQL5\Experts\EA_OMNI.ex5
Copie repo -> C:\Users\hp\Documents\PROJET_ULTME\src\EA_OMNI.ex5
COMPILATION OK
```

Conclusion:

- l'interface PostgreSQL est accessible via tunnel local;
- OMNI est compile localement avec le nouveau contexte shadow `setup_family/setup_reason`;
- pour que l'EA en cours l'utilise, il faut recharger l'EA compile sur les graphiques lors du prochain cycle d'attachement.

## Automatisation shadow installee - 2026-07-05

### Objectif corrige

Le shadow ne doit plus seulement dire "signal envoye". Il doit mesurer apres coup ce qui se serait passe:

- TP touche;
- SL touche;
- expiration;
- resultat en R;
- MFE/MAE;
- horizon 1h, 3h, 6h, 12h, 24h;
- performance par paire, session, regime, TC, IA, risque et strategie.

### Scripts ajoutes ou renforces

| Fichier | Role simple |
|---|---|
| `infra/vps/mt5-monitor/shadow_resolve_mt5.py` | Lit les bougies MT5 M1 et calcule le resultat theorique de chaque signal shadow. |
| `infra/vps/mt5-monitor/shadow_resolve.sh` | Exporte les signaux depuis PostgreSQL, lance le calcul MT5, puis importe les resultats. |
| `infra/vps/mt5-monitor/shadow_audit_report.sh` | Produit un rapport lisible depuis les vues PostgreSQL. |
| `infra/vps/mt5-monitor/shadow_audit_refresh.sh` | Lance resolution + rapport + archive datee. |
| `infra/vps/mt5-monitor/digest_shadow.sh` | Rapport Gmail HTML enrichi avec la valeur theorique des signaux shadow. |
| `infra/vps/cron.d/mt5-shadow-audit` | Cron horaire installe sur le VPS. |

### Cron installe sur le VPS

```text
7 * * * * root /opt/mt5-monitor/cron_notify.sh shadow_audit_refresh.sh /opt/mt5-monitor/shadow_audit_refresh.sh >> /var/log/mt5-shadow-audit.log 2>&1
```

Choix:

- lancement a `:07` pour laisser le temps aux bougies H1 d'etre ecrites;
- Telegram reste silencieux si tout va bien;
- Telegram alerte seulement en cas d'erreur via `cron_notify.sh`;
- les rapports complets sont conserves dans `/opt/mt5-monitor/shadow_eval/`.

Derniere execution manuelle verifiee:

```text
SL_HIT=168
TP_HIT=86
EXPIRED=29
PENDING_MORE_BARS=27
rapport latest=/opt/mt5-monitor/shadow_eval/OMNI_SHADOW_AUDIT_latest.md
```

Rapport Gmail shadow:

```text
/opt/mt5-monitor/digest_shadow.sh daily
resultat: exit=0
```

Sections ajoutees au Gmail shadow:

- valeur theorique des signaux;
- signaux resolus / positifs;
- somme en R;
- PF theorique;
- performance par paire;
- horizons 1h/3h/6h/12h/24h;
- meilleur passage moyen (`MFE`);
- pire passage moyen (`MAE`);
- conditions qui aident ou degradent: session, regime, TC, IA.

### Lecture importante

La semaine 1 n'est pas perdue: elle a servi a reveler que l'ancien shadow ne stockait pas encore assez d'information pour prouver proprement "pourquoi". Le systeme est maintenant corrige pour transformer chaque signal futur en objet mesurable.

Ce qu'on sait deja:

- `TC_ALIGNED` est globalement positif sur l'echantillon;
- `TC_CONTRA` est fortement negatif;
- l'horizon 6h est le moins mauvais;
- les regimes `VOLATILITE` et `Overlap_London_NewYork` ont ete mauvais sur cette semaine;
- BTCUSDm, XAUUSDm et USDJPYm ont ete positifs;
- il ne faut pas supprimer automatiquement les paires negatives: il faut isoler les conditions ou elles deviennent bonnes, puis corriger les filtres.

### Etat avant prochain attachement

OMNI peut etre rattache en shadow si:

- le `.ex5` compile deploye est bien celui charge par MetaTrader;
- les graphiques sont recharges apres compilation;
- TC est rafraichi localement quand necessaire;
- le rapport shadow horaire continue de se generer.

## Checklist OMNI Shadow semaine 1 - statut point par point - 2026-07-05

Cette section repond explicitement aux points ouverts de la checklist. Elle remplace les cases vides par un etat verifie.

### 1.1 Trading Central - session VPS, VPN/proxy, cron

| Point | Statut verifie | Decision / action |
|---|---|---|
| VPN/proxy operationnel sur VPS | NON. Aucun `HTTP_PROXY/HTTPS_PROXY`, aucun `TC_PROXY_*`, aucun processus OpenVPN/WireGuard/Tailscale detecte. IP publique VPS: `187.127.235.148`. | Le VPS n'a pas aujourd'hui d'IP residentielle. TC reste fiable via fetch local PC. |
| Support proxy dans le code | CORRIGE. Ajout de `TC_PROXY_SERVER`, `TC_PROXY_USERNAME`, `TC_PROXY_PASSWORD`, `TC_PROXY_BYPASS` dans `tc_login.py`, `tc_signals.py`, `tc_fetch_pw.py`, `tc_signals.sh`, `monitor.env.example`. | Des qu'un proxy residentiel est fourni, les scripts Playwright peuvent l'utiliser sans refonte. |
| `tc_signals.sh` cron VPS | DESACTIVE volontairement dans `/etc/cron.d/mt5-ai`. | Ne pas reactiver tant que proxy/session VPS non valide. |
| Test manuel `tc_signals.sh` VPS | ECHEC PROPRE. Resultat: `TC_SIGNALS_RC=2`, `aucun appel fibi capte`. | Corrige: avant, le script retournait `0` meme sans signal; maintenant il retourne erreur et peut alerter. |
| Tunnel SSH TC | Aucun tunnel TC persistant detecte. Le SSH sert au push local et aux tunnels manuels, pas a contourner Cloudflare en continu. | Option future: tunnel/proxy residentiel dedie, mais pas actif aujourd'hui. |
| Proxy type BrightData/residentiel | Pas configure, pas de credentials disponibles dans le projet. | Bloque par absence de serveur/identifiants. Une fois fourni: remplir `TC_PROXY_*`, relancer `tc_login.py`, puis tester `tc_signals.sh`. |

Conclusion TC VPS: non operationnel pour fetch automatique direct. Le systeme est maintenant proxy-ready et echoue proprement au lieu de produire un faux OK.

### 1.2 Trading Central - multi-signaux, stockage, horizons

| Point | Statut verifie | Decision / action |
|---|---|---|
| Capture de tous les signaux TC intraday | PARTIEL. `tc_fetch_pw.py` et `tc_signals.py` interrogent l'etat courant FIBI par paire; ils ne reconstruisent pas toute l'historique intraday publiee par TC. | Ne pas pretendre capter "tous les signaux TC". Pour cela il faudra soit endpoint historique TC, soit polling frequent + stockage. |
| Stockage historique PostgreSQL | CORRIGE PARTIELLEMENT. Ajout de `tc_signal_snapshots` et archive automatique des `AI_TC_DETAIL_*` lisibles par OMNI. | Chaque `shadow_audit_refresh.sh` archive l'etat TC courant dans PostgreSQL avant de mesurer shadow. |
| Dernier test archive TC | OK. `tc_archive_common.sh` a insere 8 snapshots TC. Exemples: `XAUUSD 0.750 fresh GOOD`, `USDCAD 0.950 fresh STRONG`, `GBPUSD -0.750 fresh GOOD`. | On conserve maintenant une trace scientifique de ce qu'OMNI pouvait lire. |
| Horizons Intraday / ST / MT | PARTIEL. Les scripts parsers lisent `journey`, `intraday`, `shortTerm`, mais le fichier pont final expose surtout un horizon courant et des niveaux principaux. | A faire: ecrire des fichiers ou champs separes `TC_INTRADAY`, `TC_ST`, `TC_MT` si les payloads contiennent des plans distincts exploitables. |
| Utilisation differenciee par OMNI | NON complet. OMNI utilise TC comme confluence/niveaux shadow, pas encore differencie par strategie: Intraday pour scalp, ST pour trend, MT pour contexte. | A faire apres stabilisation des snapshots: mapping horizon TC -> strategie OMNI. |

### 1.3 Trading Central - paires suivies

| Point | Statut verifie | Decision / action |
|---|---|---|
| Liste actuelle | 8 paires TC principales: XAUUSD, EURUSD, USDJPY, GBPUSD, USDCHF, AUDUSD, USDCAD, NZDUSD. | Fonctionnel mais incomplet pour "tous les symboles". |
| Symboles non couverts | OMNI doit neutraliser TC (`TC_MISSING/TC_STALE`) sans bloquer le shadow. | Comportement attendu conserve: pas d'amplification TC si donnees absentes. |
| Decouverte dynamique coverage TC | NON implementee. `technical_views_coverage.mason` n'est pas encore exploite. | A faire: recuperer coverage, filtrer instruments utiles, ecrire `TC_COVERAGE` puis surveiller la charge. |
| Filtre avant ecriture | Partiel via scoring: `WATCH_ONLY/STALE/NEUTRAL` peuvent produire biais 0. | Ne pas supprimer les faibles signaux; les archiver et mesurer leur valeur. |

### 1.4 Trading Central - commentaires, probabilite, scoring

| Point | Statut verifie | Decision / action |
|---|---|---|
| Commentaires TC | PARTIEL. `title` est capture; les commentaires riches complets ne sont pas encore tous extraits. | A faire: parser le texte complet si present dans payload TC, l'archiver, puis tester mots-cles. |
| Utilisation des commentaires | NON complet. OMNI n'utilise pas encore `caution/choppy` comme multiplicateur qualite dedie. | A faire: ajouter `mult_tc_quality` seulement apres mesure shadow. |
| Probabilite TC native | Non prouvee dans les payloads actuellement exploites. | Ne pas inventer une probabilite. Utiliser `score_confidence` interne tant que TC ne fournit pas un champ clair. |
| Scoring TC actuel | AMELIORE. `rules_v2` utilise fraicheur, tendance, RR, assessment, coherence pivot/entry/target. Option `TC_AI_SCORING=1` permet DeepSeek comme re-score, avec garde-fou: l'IA ne retourne pas une direction opposee, elle neutralise. | Scoring plus intelligent que le simple `-0.9/+0.9`, mais reste a valider par shadow. |

### 2.1 IA vs regime - pieges

| Point | Statut verifie | Decision / action |
|---|---|---|
| IA binaire interdite | OK pour les multiplicateurs moteur. `ai_regime.sh` ecrit `AI_RISK.txt` entre `0.3` et `1.0`; `ai_pairs.sh` ecrit `AI_RISK_<PAIR>.txt` entre `0.3` et `1.3`. | L'IA module le risque; elle ne cree pas de signal. |
| IA shadow verdict | OBSERVATION seulement. `monitor.sh`/`monitor_multi.sh` demandent `ACCEPTE/REFUSE/ATTENDRE` pour journaliser la qualite du signal, pas pour executer. | Conserver pour evaluation scientifique, ne pas le transformer en blocage direct sans mesure. |
| Indicateurs redondants | OK raisonnable. OMNI utilise ATR, EMA50, ADX, RSI, Bollinger mean-reversion, swings, Donchian selon strategie. | Pas d'ajout inutile TradingView pour indicateurs standards. |
| tradingview-mcp juste pour indicateurs | NON ajoute. | Bon choix pour l'instant. |

### 2.2 Regime, TC sizing, fondamentaux, MCP

| Point | Statut verifie | Decision / action |
|---|---|---|
| `ComputeContext()` calcule regime | OK. `RegimeName()` journalise TENDANCE / MEAN-REVERSION / SCALP / RANGE / VOLATILITE selon mode. |
| TC pour sizing / niveaux | PARTIEL. `ApplyTCShadowPlan()` existe et peut ajuster entree/SL/TP shadow avec pivot/niveaux TC si TC est frais et exploitable. | Continuer en shadow avant execution. |
| FRED/macro | OK partiel. `macro_live.py`, `macro_live.sh`, `ai_regime.sh`, `ai_pairs.sh` utilisent FRED/VIX/spread credit si cle disponible. | `finance-query` non ajoute pour le moment. |
| Serveur MCP | NON necessaire maintenant. L'architecture fichiers + PostgreSQL est suffisante pour le shadow actuel. | A garder futur pour dashboard/workflows, pas priorite moteur. |

### 3 Ajouts potentiels

| Ajout | Statut | Decision |
|---|---|---|
| tradingview-mcp sentiment | Non implemente. | Futur utile, mais pas avant que le shadow actuel mesure proprement TC/IA/news. |
| tradingview-mcp divergences | Non implemente. | Futur possible comme fichier `AI_DIVERGENCE_<PAIR>.txt`, pas comme signal direct. |
| figures chartistes | Non implemente. | Futur, a mesurer en shadow uniquement. |
| finance-query | Non implemente. | Futur pour actions/indices et surprises macro; FRED couvre deja une partie macro. |
| Alpha Vantage / Finnhub fallback TC | Non implemente. | Futur secours prix/indicateurs, mais ne remplace pas les niveaux TC sans equivalence claire. |

### 4 Verdict semaine 1 - questions fondamentales

| # | Question | Resultat verifie |
|---|---|---|
| 1 | Stabilite 7 jours | Conteneurs `metatrader-5-umed-mt5-1`, `trading-pg-db-1`, `tc-scraper` actifs, `RestartCount=0` sur la fenetre inspectee depuis `2026-07-03`. Pas une preuve parfaite 7 jours, mais pas de crash recent detecte. |
| 2 | Whiplash | Echec / a corriger. Les inversions rapides observees depassent le seuil souhaite. Ne pas supprimer les strategies: ajouter mesure et filtre anti-whiplash graduel. |
| 3 | Donnees externes lues | Partiel. TC/IA/news/macro apparaissent, mais semaine 1 contient beaucoup de `TC_STALE/TC_MISSING` et statuts `PENDING`. |
| 4 | Risque final | OK. Aucun depassement observe de `RiskPercentMax`; `risk_final` journalise et plafonne. |
| 5 | Drawdown theorique | Maintenant calcule. `v_shadow_drawdown`: max drawdown shadow `41.1737` points de pourcentage. Non valide pour micro-demo. |
| 6 | PF theorique | Global finalisable: `PF_R=0.8004`; horizon 6h: `PF=0.941`. Non valide pour micro-demo, mais exploitable pour correction. |
| 7 | Blocages / non-signaux | Mesure disponible: `NO_SIGNAL`, `OBS_SIGNAL`, `BLOCK_POSITION_OPEN`, `OBS_LOT_OR_MARGIN` sont separes. Telegram ne doit pas spammer tous les NO_SIGNAL. |
| 8 | Session la plus utile | London legerement positif, Asia/Sydney/Tokyo legerement positif, Overlap London/NewYork negatif sur cette semaine. |
| 9 | TP/SL touches | `TP_HIT=86`, `SL_HIT=168`, `EXPIRED=29`, `PENDING_MORE_BARS=27`. |
| 10 | Performance sans TC | Brut: `TC_MISSING` n'est pas mauvais sur l'echantillon, mais lecture utile = alignement: `TC_ALIGNED` positif, `TC_CONTRA` fortement negatif. |
| 11 | Performance par strategie | Pour les anciens signaux: impossible exact, `UNKNOWN_LEGACY`. Corrige pour futurs signaux via `setup_family/setup_reason`. |
| 12 | Paires profit/perte | Positives: BTCUSDm, XAUUSDm, USDJPYm. Negatives: surtout USDCHFm, USDCADm, GBPUSDm, EURUSDm. Action: isoler conditions gagnantes/perdantes, pas supprimer brutalement. |

### 5 Seuil micro-execution demo

| Critere | Condition | Statut |
|---|---|---|
| Stabilite technique | 0 crash critique | Partiel OK recent, a continuer. |
| Donnees externes | `TC_OK` et `AI_OK` > 80% | NON prouve. TC VPS non operationnel sans proxy; fetch local fonctionne. |
| Risque | `risk_final <= RiskPercentMax` | OK. |
| Drawdown | max DD < 20% | NON. Shadow DD mesure: `41.1737` points. |
| Performance | PF > 1.0 | NON. Global `0.8004`; horizon 6h `0.941`. |
| Coherence | whiplash < 10% | NON / a corriger. |

Verdict: pas de micro-execution demo encore. Continuer shadow avec instrumentation renforcee, surtout strategie exacte, snapshots TC, drawdown et horizons.

### Fichiers modifies dans cette passe checklist

- `tools/tc_scoring.py`
- `tools/tc_signals.py`
- `tools/tc_fetch_pw.py`
- `tools/tc_login.py`
- `tools/tc_signals.sh`
- `infra/vps/monitor.env.example`
- `infra/vps/mt5-monitor/tc_archive_common.py`
- `infra/vps/mt5-monitor/tc_archive_common.sh`
- `infra/vps/mt5-monitor/shadow_audit_refresh.sh`
- `infra/vps/mt5-monitor/shadow_audit_report.sh`
- `infra/vps/trading-pg/migrate_shadow_outcomes.sql`
- `PATCH_PLAN.md`

### Commandes de verification effectuees

```text
python -m py_compile tools\tc_scoring.py tools\tc_signals.py tools\tc_fetch_pw.py tools\tc_login.py
VPS python3 -m py_compile /opt/mt5-monitor/tc_scoring.py /opt/mt5-monitor/tc_signals.py /opt/mt5-monitor/tc_login.py
tc-scraper python -m py_compile /data/tc_scoring.py /data/tc_signals.py /data/tc_login.py
/opt/mt5-monitor/tc_signals.sh -> TC_SIGNALS_RC=2 sans proxy/session VPS
/opt/mt5-monitor/tc_archive_common.sh -> archived=8
/opt/mt5-monitor/shadow_audit_refresh.sh -> OK
```

## Gestion mathematique des pertes consecutives - 2026-07-05

### Correction d'interpretation

Correction apres clarification: les tableaux fournis ne doivent pas etre rejetes. Ils doivent etre ranges dans la bonne famille de mesure.

Deux mesures differentes existent:

- `loss_rate^X` donne la probabilite locale que les **X prochains trades** soient tous perdants;
- `P(au moins une serie de X pertes dans N trades)` donne la probabilite cumulative d'observer cette serie quelque part dans un echantillon.

Les valeurs numeriques du premier tableau de pertes correspondent a la premiere mesure (`loss_rate^X`), meme si son titre parle de `100 trades`. Il reste utile pour comprendre le danger immediat d'une serie qui commence maintenant. Pour calibrer le risque sur 100 trades, il faut ajouter la deuxieme mesure.

Point important: ce tableau ne prouve jamais qu'une strategie est rentable. Il sert a regler la taille du risque, la reduction apres pertes et les pauses. La rentabilite se mesure avec le couple `WinRate + Risk/Reward`, traite dans la section suivante.

Exemple cumulatif exact, calcule avec `tools/loss_streak_prob.py`:

| Pertes consecutives dans 100 trades | WR 30% | WR 40% | WR 50% | WR 60% | WR 70% |
|---:|---:|---:|---:|---:|---:|
| 3 | 100.00% | 100.00% | 99.97% | 98.80% | 86.39% |
| 4 | 100.00% | 99.91% | 97.27% | 80.08% | 43.26% |
| 5 | 99.94% | 97.58% | 81.01% | 45.91% | 15.26% |
| 6 | 99.04% | 87.26% | 54.61% | 21.25% | 4.77% |
| 7 | 94.92% | 68.91% | 31.75% | 8.95% | 1.44% |
| 8 | 85.75% | 48.97% | 17.02% | 3.63% | 0.43% |
| 9 | 72.57% | 32.39% | 8.76% | 1.45% | 0.13% |
| 10 | 58.01% | 20.49% | 4.41% | 0.58% | 0.04% |

Conclusion operationnelle:

- le tableau `q^X` sert a doser la reaction immediate apres pertes;
- la probabilite cumulative sert a dimensionner `RiskPercentBase`, `MaxConsecutiveLosses`, `MaxDailyLossPercent` et `MaxDrawdownPercent`;
- une serie de 5 pertes dans 100 trades n'est pas rare avec 50% de win rate: environ `81.01%`;
- donc OMNI ne doit pas paniquer apres une serie normale, mais il doit reduire puis pauser temporairement si le seuil dur est atteint.

### Outil ajoute

Fichier:

```text
tools/loss_streak_prob.py
```

Commande de verification:

```powershell
python tools\loss_streak_prob.py --trades 100 --runs 3,4,5,6,7,8,9,10 --win-rates 0.30,0.40,0.50,0.60,0.70 --mode both
```

### Correctif OMNI applique

Ajout dans `src/EA_OMNI.mq5`:

- `UseConsecutiveLossStop`;
- `MaxConsecutiveLosses`;
- `LossStreakPauseHours`;
- `CurrentClosedStreak()`;
- `DealNetProfit()`;
- `ConsecutiveLossPauseActive()`;
- blocage journalise `BLOCK_LOSS_STREAK`;
- contexte journalise: `loss_streak`, `loss_streak_limit`, `pause_until`, `pause_active`, `pause_new`, `pause_expired`;
- `StreakMult()` utilise maintenant la meme mesure de streak que le coupe-circuit, avec profit net incluant profit, swap et commission.

Comportement:

- `StreakMult` continue de reduire progressivement le risque;
- apres `MaxConsecutiveLosses` pertes consecutives reelles, OMNI bloque les nouvelles entrees pendant `LossStreakPauseHours`;
- apres expiration, OMNI peut reprendre un trade test;
- si ce nouveau trade perd, un nouveau ticket de cloture reactive la pause;
- si ce trade gagne, la serie est naturellement cassee.

Compilation:

```text
EA_OMNI.mq5 -> 0 errors, 0 warnings
EA_OMNI.ex5 SHA256 = 75ECAD24C2D466B67FF7A12C11090779D1D2A20A3F249FFA060387AA77A3D7DB
```

Deploiement:

```text
metatrader-5-umed-mt5-1:/config/.wine/drive_c/Program Files/MetaTrader 5/MQL5/Experts/EA_OMNI.ex5
hash conteneur = 75ecad24c2d466b67ff7a12c11090779d1d2a20a3f249ffa060387aa77a3d7db
```

### Profils .set mis a jour

Profils OMNI actifs exposes avec les nouveaux parametres:

- `sets/SAFE_DEMO/EA_OMNI_SAFE_DEMO.set` -> `MaxConsecutiveLosses=4`;
- `sets/RESEARCH_AGGRESSIVE/EA_OMNI_RESEARCH_AGGRESSIVE.set` -> `MaxConsecutiveLosses=5`;
- `sets/USER_ACCEPTED_ADVANCED/EA_OMNI_USER_ACCEPTED_ADVANCED.set` -> `MaxConsecutiveLosses=5`;
- `sets/USER_ACCEPTED_ADVANCED/EA_OMNI_VPS_FREQ_H1.set` -> `MaxConsecutiveLosses=5`;
- `sets/EA_OMNI_AUTO.set` -> `MaxConsecutiveLosses=5`;
- `sets/EA_OMNI_ALL.set` -> `MaxConsecutiveLosses=5`;
- `sets/EA_OMNI_XAU.set` -> `MaxConsecutiveLosses=5`.

Verification:

```text
Tous les profils OMNI principaux contiennent:
UseConsecutiveLossStop
MaxConsecutiveLosses
LossStreakPauseHours
```

Copies VPS:

```text
/opt/mt5-monitor/sets/SAFE_DEMO/EA_OMNI_SAFE_DEMO.set
/opt/mt5-monitor/sets/RESEARCH_AGGRESSIVE/EA_OMNI_RESEARCH_AGGRESSIVE.set
/opt/mt5-monitor/sets/USER_ACCEPTED_ADVANCED/EA_OMNI_USER_ACCEPTED_ADVANCED.set
/opt/mt5-monitor/sets/USER_ACCEPTED_ADVANCED/EA_OMNI_VPS_FREQ_H1.set
/opt/mt5-monitor/sets/EA_OMNI_AUTO.set
/opt/mt5-monitor/sets/EA_OMNI_ALL.set
/opt/mt5-monitor/sets/EA_OMNI_XAU.set
```

## Matrice Risk/Reward + Winrate - 2026-07-05

### Correction du dernier malentendu

La matrice `Risk/Reward + Winrate` est la brique de rentabilite mathematique. Elle ne remplace pas le tableau des pertes consecutives; elle repond a une autre question.

- pertes consecutives: combien OMNI peut perdre d'affilee et comment il doit reduire/pauser;
- RR/winrate: est-ce que les gains moyens compensent les pertes moyennes;
- shadow: mesurer ces deux axes par symbole, strategie, session, etat TC, etat IA/news/macro.

Donc OMNI ne doit pas conclure seulement "5 pertes est rare" ou "5 pertes est frequent". Il doit verifier:

```text
Esperance en R = WinRate * Gain_moyen_R - (1 - WinRate) * Perte_moyenne_R
```

Quand le gain moyen vaut exactement `RR` et la perte moyenne vaut `1R`, cela devient:

```text
Esperance en R = WinRate * RR - (1 - WinRate)
```

### Formule correcte

La matrice RR/Winrate doit devenir une brique de decision, mais uniquement avec la formule exacte:

```text
Esperance en R = WinRate * RR - (1 - WinRate)
RR minimum = (1 - WinRate) / WinRate
WinRate minimum = 1 / (1 + RR)
```

Donc:

| Win rate | RR minimum rentable | Lecture simple |
|---:|---:|---|
| 30% | 2.33 | viser au moins 1:3 |
| 40% | 1.50 | 1:2 est rentable avant frais |
| 50% | 1.00 | 1:1 est break-even avant frais |
| 60% | 0.67 | 1:1 est rentable |

Correction importante:

- `40% / 1:2` n'est pas break-even avant frais: c'est positif (`0.40*2 - 0.60 = +0.20R`);
- `50% / 1:1` est seulement break-even avant spread/slippage/commission, donc perdant en pratique si les couts ne sont pas couverts;
- `30% / 1:2` reste negatif (`0.30*2 - 0.70 = -0.10R`), donc il faut viser au moins `1:2.33`, en pratique plutot `1:3`;
- les probabilites de pertes consecutives du tableau precedent restent utiles, mais il faut distinguer `q^X` des series observees quelque part dans `N` trades.

### Matrice corrigee avant couts

| Risk/Reward | WR 40% | WR 50% | WR 60% |
|---:|---|---|---|
| 1:1 | LOSS | BREAK_EVEN | PROFIT |
| 1:2 | PROFIT | PROFIT | PROFIT |
| 1:3 | PROFIT | PROFIT | PROFIT |
| 1:4 | PROFIT | PROFIT | PROFIT |
| 1:5 | PROFIT | PROFIT | PROFIT |

### Mesure ajoutee dans PostgreSQL

Ajouts:

- `planned_rr` dans `v_shadow_resolved`;
- `planned_breakeven_wr` dans `v_shadow_resolved`;
- nouvelle vue `v_shadow_rr_expectancy`;
- nouvelle section `RR / Winrate Expectancy` dans `/opt/mt5-monitor/shadow_eval/OMNI_SHADOW_AUDIT_latest.md`;
- nouvelle section Gmail shadow `Winrate et ratio risque/recompense`.

La vue calcule:

- signaux resolus;
- gagnants / perdants;
- winrate;
- RR moyen planifie;
- winrate minimum pour ce RR;
- gain moyen en R;
- perte moyenne en R;
- RR realise;
- RR requis selon le winrate observe;
- edge RR;
- esperance moyenne en R;
- verdict `PROFIT / BREAK_EVEN / LOSS`.

### Resultat OMNI shadow actuel

Global:

```text
resolved=283
win_rate=38.16%
avg_planned_rr=1.483
planned_breakeven_wr=40.27%
realized_rr=1.297
required_rr=1.620
planned_rr_edge=-0.137
expectancy=-0.1198R
verdict=LOSS
```

Lecture:

- OMNI n'est pas tres loin mathematiquement, mais le couple actuel `winrate/RR` reste negatif;
- le RR moyen planifie (`1.483`) est sous le RR requis (`1.620`) pour le winrate observe;
- augmenter les TP partout serait trop simpliste: certains contextes sont deja rentables, d'autres exigent blocage/reduction ou RR plus eleve.

Exemples par contexte:

| Contexte | Winrate | RR moyen | RR requis | Esperance | Verdict |
|---|---:|---:|---:|---:|---|
| BTCUSDm | 56.25% | 1.500 | 0.778 | +0.2768R | PROFIT |
| XAUUSDm | 52.00% | 1.467 | 0.923 | +0.2706R | PROFIT |
| USDJPYm | 44.12% | 1.482 | 1.267 | +0.0276R | PROFIT faible |
| MEAN-REVERSION | 56.25% | 1.499 | 0.778 | +0.3273R | PROFIT |
| London | 43.06% | 1.493 | 1.323 | +0.0348R | PROFIT faible |
| TC_ALIGNED | 53.33% | 1.346 | 0.875 | +0.2472R | PROFIT |
| TC_CONTRA | 17.39% | 1.499 | 4.750 | -0.5396R | LOSS fort |
| VOLATILITE | 32.73% | 1.500 | 2.056 | -0.3841R | LOSS |
| Overlap London/NY | 30.88% | 1.490 | 2.238 | -0.3354R | LOSS |

### Decision d'ingenierie

Ne pas changer aveuglement toute la strategie vers `RR=3`.

Approche correcte:

1. mesurer `planned_rr` et `required_rr` par contexte;
2. quand `winrate` est faible mais `MFE` est bon, tester un TP plus loin ou trailing plus large;
3. quand `winrate` est faible et `MFE` mauvais, reduire ou bloquer le contexte;
4. utiliser TC pour ajuster le TP seulement si le niveau TC est frais, proche et coherent;
5. garder le tout en shadow avant micro-execution.

Regle pratique pour OMNI:

- `avg_planned_rr >= required_rr` et esperance positive: contexte exploitable, conserver et surveiller;
- `avg_planned_rr < required_rr` mais `MFE` suffisant: contexte a ameliorer par TP/trailing/TC levels;
- `avg_planned_rr < required_rr` et `MFE` insuffisant: contexte a reduire, bloquer temporairement, ou renvoyer en observation;
- aucune suppression definitive d'une strategie ou d'une paire sans preuve sur un echantillon suffisant.

## Reprise Claude Code - audit croise independant - 2026-07-06

Contexte: Claude Code reprend le travail en continuite de Codex CLI. Decision utilisateur: PATCH_PLAN.md est
le document pivot unique du projet; tout y est consigne en permanence, meme style (actions, hashes,
validations, etat, reste ouvert). Rapport d'audit complet: `reports/AUDIT_TOTAL_20260705.md` (detail);
l'essentiel est repris ici.

### Verification independante des chiffres semaine 1

Toutes les vues PostgreSQL ont ete re-interrogees independamment le 05/07 au soir. Resultat: chaque chiffre
de ce document est exact (PF_R 0.8004, net -33.9077R, expectancy -0.1198R, DD sequence 41.1737 pts,
TC_ALIGNED +7.4146R / TC_CONTRA -12.4103R, ventilations par paire/session/regime/horizon identiques).
Les maths de `tools/loss_streak_prob.py` ont ete recalculees par programmation dynamique independante:
valeurs identiques (ex. WR 50% serie >=5 sur 100 trades = 81.01%). Le verdict NO-GO micro-execution est
confirme par double lecture.

### Ecarts trouves par l'audit croise (non couverts precedemment)

| # | Ecart | Gravite | Statut |
|---|---|---|---|
| 1 | `sets/EA_OMNI_AUTO.set` local et `/opt/mt5-monitor/sets/EA_OMNI_AUTO.set` sont armes (`DiagnosticOnly=false`, base 3%, max 20%, RR 3). Les presets DANS le conteneur umed sont bien shadow (verifie: `DiagnosticOnly=true` + `AllowDemoOnly=true`). Piege: une copie staging -> Presets + attache = ordres demo immediats. | moyen | correctif en cours (desarmement du set local, voir passe instrumentation) |
| 2 | `NewsMultiplier()` sans stale-guard encore appele dans `ManageOpenPositions` (~l.235): la gestion intra-trade peut lire des news perimees, alors que l'entree utilise `NewsMultiplierSafe()`. | faible/moyen | correctif en cours (swap vers Safe) |
| 3 | `tc_signal_snapshots.freshness` est copie tel quel depuis le fichier (valeur figee au moment du fetch TC, pas recalculee a l'archivage). L'EA reste protege (age fichier + garde 36h), mais l'analyse SQL peut etre trompee. | faible | correctif en cours (`freshness_now` recalcule) |
| 4 | `monitor.env` referencait encore le conteneur mort `metatrader-5-8haa-mt5-1` dans `JOURNALS` (+ volume orphelin `metatrader-5-8haa_mt5-config`). | mineur | CORRIGE 06/07 (entree retiree de JOURNALS; volume conserve, suppression = decision utilisateur) |
| 5 | En-tete de `src/EA_OMNI.mq5` encore titre "EA_CHOCH_H4.mq5 v1.00". | cosmetique | correctif en cours |
| 6 | ~90 lignes de code mort (`*LegacyCodeUnused`, `TCBias()`, `TCConfMultiplier()` orphelines). Sans danger (wrappers rediriges). | cosmetique | conserve volontairement (purge = passe dediee future) |
| 7 | Secret: mot de passe du demo 436237293 en clair dans `C:\Users\hp\.claude.json` (config MCP metatrader-demo) et ses 5 backups `C:\Users\hp\.claude\backups\`. S'ajoute aux HAR et a `exness_cookies.txt` absent du `.gitignore`. | securite (demo) | a nettoyer/roter cote utilisateur |
| 8 | `_mt5_api_test.py` imprime `account_info()` en clair si lance connecte. | mineur | note d'usage |

### Correctif critique: seed absent de la boucle horaire - 2026-07-06

Probleme detecte a la reouverture du marche (05/07 22h GMT+1): l'EA (ancien build) a repris et produit
9 `OBS_SIGNAL`, mais `shadow_outcomes` restait fige a 310 lignes. Cause: `shadow_audit_refresh.sh`
enchainait archive TC -> resolve -> rapport, sans jamais appeler `shadow_outcomes_seed.sh`. Les nouveaux
signaux n'entraient donc jamais dans la mesure: la semaine 2 aurait ete invisible.

Correctif applique (VPS + copie locale `infra/vps/mt5-monitor/shadow_audit_refresh.sh`):

- ajout de l'etape seed avant resolution (le seed est idempotent: `ON CONFLICT (signal_id) DO UPDATE`);
- verification immediate: total `shadow_outcomes` passe de 310 a 319 (310 + 9 signaux semaine 2);
- 4 des 9 nouveaux signaux deja resolus au cycle suivant;
- hash deploye `/opt/mt5-monitor/shadow_audit_refresh.sh`: `5fa4fc757e668c6e5a72d43454be6a27450f70f945933fc1b7af85a4e65a86cd`.

### Etat reouverture marche + TC - 2026-07-06 ~01h UTC

- EA OMNI: toujours attache (ancien build), a repris seul a la reouverture: OBS_SIGNAL des 21h UTC,
  CSV et log MQL5 20260706 actifs. Le build 75ecad24 (coupe-circuit + setup_family) attend un
  rechargement des graphiques ou un redemarrage du terminal pour devenir actif.
- Resolution semaine 1: PENDING passes de 27 a 22 puis re-27 avec les 5 nouveaux pending semaine 2
  (SL_HIT 174, TP_HIT 89 au dernier pointage).
- TC: refresh local headless = ECHEC (session non captee, comportement connu); refresh headful
  (`TC_HEADLESS=0`) = OK a 00:55 UTC. 8 paires poussees, publications fraiches (age 1.1-1.4h,
  publiees ~23:46-00:20 UTC): AUDUSD -0.750 GOOD, USDCAD +0.750 GOOD, NZDUSD -0.750 GOOD,
  les 5 autres WATCH_ONLY (RR unfavorable). TC_OK redeviendra vrai sur les prochains signaux.

## Instrumentation semaine 2 (EA 2.10) + incident auto-update - 2026-07-06 nuit

Principe applique (decision utilisateur "instrumentation sans abandon"): tout ce qui suit est de la
MESURE PURE. Aucun changement de comportement de trading, aucun nouveau blocage. Une seule exception
voulue et neutralisante: le bugfix NewsMultiplierSafe (ecart n.2 de l'audit croise).

### EA_OMNI.mq5 -> version 2.10, instrumentation whiplash + SMC

Realisation par workflow multi-agents (2 implementeurs paralleles + 2 revues adversariales
independantes: lentille correctness MQL5 et lentille invariance de comportement). Compilation
0 erreur, 0 warning.

Changements:

| Zone | Changement |
|---|---|
| En-tete | `EA_CHOCH_H4.mq5 v1.00` -> `EA_OMNI.mq5`, `#property version "2.10"`, description "Cerveau unique multi-strategies (CHoCH/Trend/MeanRev/Scalp/AUTO) - shadow instrumente" |
| `ManageOpenPositions` (~l.240) | BUGFIX: `NewsMultiplier()` -> `NewsMultiplierSafe()`; la gestion intra-trade neutralise maintenant les news perimees a 1.0, comme le chemin d'entree |
| Nouveaux inputs | `WhiplashContextLog=true`, `SMCContextLog=true` (log-only, aucun effet decisionnel) |
| Whiplash | helper `UpdateWhiplashContext(dir)` appele en tete de `OpenTrade` et `LogSignalObservation`; ajoute `whiplash=Y|N flip_bars=<n>` au Context (inversion de sens en <= 3 bougies); idempotent par bougie; etat reset a chaque nouvelle bougie (pas de fuite sur les NO_SIGNAL) |
| SMC | nouvelle fonction `ComputeSMCContext()` appelee par `ComputeContext()` (1x par bougie cloturee, shift>=1 partout, handle ATR existant reutilise): `liq_up_atr/liq_dn_atr` (distance en ATR au swing confirme le plus proche, 99 si absent), `fvg/fvg_age/fvg_mit/fvg_near` (FVG 3 bougies sur 30 bougies, zone elargie 0.25*ATR), `ob_ctx` (reutilise `ComputeOBContext()` existant, pas de duplication), `ote/ote_dir` (retracement 61.8-78.6 de la derniere impulsion swing-a-swing), `amd/asia_break` (range Asie 00h-08h GMT+1, cassure post-08h; ACCUM=Sydney/Tokyo, MANIP=London<11h+cassure, DIST=Overlap/NY) |
| Interdits respectes | `CalculateLot`, `StrictAmplifyGreen`, detecteurs d'entree, exits, `DiagnosticOnly`/`AllowDemoOnly` intacts; code mort Legacy conserve |

Nouveaux champs Context journalises (13): `whiplash, flip_bars, liq_up_atr, liq_dn_atr, fvg,
fvg_age, fvg_mit, fvg_near, ob_ctx, ote, ote_dir, amd, asia_break`.

Note de traçabilite hash: l'agent d'implementation a annonce un `.ex5` intermediaire
(`1ea2546d...`) recompile ensuite une derniere fois; le binaire reellement livre et deploye est
`c70b8dea...` (verifie identique local = /tmp VPS = conteneur; la source `.mq5` correspond
exactement au hash annonce).

### Vues SQL SMC + archiveur TC

- `infra/vps/trading-pg/migrate_smc_views.sql` (nouveau, idempotent): `v_shadow_resolved` etendue
  (extraction regex des 13 nouveaux champs + setup_family), nouvelles vues `v_shadow_kpi_by_whiplash`,
  `_by_fvg`, `_by_ote`, `_by_amd`, `_by_ob`, `_by_liq_bucket` (buckets <0.5 / 0.5-1 / 1-2 / >=2 ATR);
  l'historique sans champs tombe proprement en `UNKNOWN_LEGACY`. Migration appliquee (`ON_ERROR_STOP`,
  MIGRATION_OK, 23 vues v_shadow* en base).
- `tc_archive_common.py`: nouvelle colonne `freshness_now` recalculee a l'archivage depuis `published`
  (fresh <= 36h / old / unknown), la colonne `freshness` d'origine (figee au fetch) est conservee.
  Deploye + teste: 8 snapshots, `fresh -> now=fresh`.

### Gouvernance sets

- `sets/EA_OMNI_AUTO.set` DESARME: `DiagnosticOnly=false -> true`, `AllowDemoOnly=true` ajoute
  (local + `/opt/mt5-monitor/sets/`). C'etait le seul set OMNI arme sans verrou explicite.
- Audit des 17 `.set`: `EA_OMNI_ALL.set` et `EA_OMNI_XAU.set` restent `DiagnosticOnly=false` avec
  `AllowDemoOnly` ABSENT (= true par defaut code, donc verrouilles demo). Decision utilisateur requise
  pour les desarmer ou non. `USER_ACCEPTED_ADVANCED` (false/false) volontairement NON touche.
- `EA_OMNI_VPS_FREQ_H1.set`: ajout `WhiplashContextLog=true` + `SMCContextLog=true` (local, staging,
  Presets conteneur, Common Files).

### Incident: fermeture des charts a 00:47 UTC (detecte et repare)

Constat: a 00:47 UTC, les 8 charts EA ont ete fermes (`DEINIT reason=4`, "expert removed", fichiers
deplaces vers `MQL5/Profiles/deleted/`); le terminal est ensuite reste eteint jusqu'au `docker restart`
de 01:09 (relance en build 5836, ex-5830). Sans intervention, le shadow serait mort silencieusement
(bougie 01:00 non journalisee, aucune alerte).

CORRECTION D'ATTRIBUTION (precisee par l'utilisateur le 06/07): la fermeture des charts etait une
action MANUELLE de l'utilisateur, pas le LiveUpdate MetaQuotes (la mise a jour 5830->5836 a seulement
coincide). La lecon technique est identique quelle que soit la cause: charts fermes = shadow mort sans
alerte. La garde `shadow_liveness` (voir addendum suivant) couvre les deux cas. Note: Claude a rattache
les 10 charts dans la foulee pour relancer la semaine 2; si la fermeture visait autre chose que la mise
a jour, le detachement peut etre refait proprement sur demande.

Recuperation appliquee (sans GUI):

1. `docker stop` du conteneur umed;
2. backup du profil: `/config/backup_default_20260706`;
3. copie des 10 `.chr` de `MQL5/Profiles/deleted/` vers `MQL5/Profiles/Charts/Default/chart01..10.chr`
   (les blocs expert avec tous les inputs etaient preserves dans les fichiers supprimes);
4. `docker start` -> 01:14:31 UTC: 8x `expert EA_OMNI loaded successfully` + `CHOCH|INIT_OK diag=Y`,
   `mode=DEMO`, compte 436506275;
5. les 2 charts restants (BTCUSDm, XAGUSDm) etaient SANS bloc expert: injection du bloc `<expert>`
   (copie depuis un chart sain, EA symbole-agnostique car `SymbolToTrade=` vide) par edition directe
   des `.chr` en UTF-16LE, terminal arrete, backups `/tmp/chart09.bak.chr`/`chart10.bak.chr`;
6. redemarrage final 01:17 UTC: **10/10 EA charges** (`BTCUSDm` et `XAGUSDm` inclus,
   `TF=PERIOD_H1 diag=Y` — l'input Timeframe prime sur le TF du chart).

Risque identifie pour la suite: les LiveUpdate MT5 peuvent fermer les charts et eteindre le shadow
sans alerte. TODO monitor: alerter si le CSV OMNI ne progresse plus alors que le marche est ouvert.

### Hashes deployes de cette passe

| Fichier | SHA-256 |
|---|---|
| `src/EA_OMNI.mq5` = VPS Experts | `147a86417a07e489f31f11eb3a8ecfb4ad27a737418c1558c1a4721413673461` |
| `src/EA_OMNI.ex5` = VPS Experts (build actif) | `c70b8dea2b68e5a79f8c8c4b1c825ad4d7573667b9abb730b1eb5b6a6fa91541` |
| `EA_OMNI_VPS_FREQ_H1.set` (local = staging = Presets = Common) | `d099cdfcc4df3c1f7435def6804737b6f04db67b231c496ec1310daeb6bb0088` |
| `/opt/mt5-monitor/sets/EA_OMNI_AUTO.set` (desarme) | `9ef538d4b62c14910d5b91206d604748deaf9211ebb216b1d0ee91d1e45bd43e` |
| `/opt/mt5-monitor/shadow_audit_refresh.sh` (avec seed) | `5fa4fc757e668c6e5a72d43454be6a27450f70f945933fc1b7af85a4e65a86cd` |
| `/opt/mt5-monitor/tc_archive_common.py` (freshness_now) | `9670b166b01ae971c699261090dd9a9c3caa9f3454a3d2bb0fdbb03f8877bc5d` |
| `/opt/mt5-monitor/migrate_smc_views.sql` | `5216adab89787c8a7c94f06cb743c8ae27eac35930b091bf9a24c739386db547` |

### Validations de cette passe

- Compilation EA: 0 erreur, 0 warning (double revue adversariale passee).
- `py_compile` tc_archive_common.py: OK. Migration SQL `ON_ERROR_STOP`: OK (23 vues v_shadow*).
- Seed verifie en conditions reelles: `shadow_outcomes` 310 -> 319 (9 signaux semaine 2), 4 resolus
  au cycle suivant; cron horaire :07 inchange (utilise le script patche).
- `v_shadow_kpi_by_whiplash` operationnelle: 297 resolus `UNKNOWN_LEGACY` (l'historique n'a pas le
  champ, attendu).
- TC frais sur VPS (00:55 UTC), archive `tc_signal_snapshots` avec `freshness_now`.
- 10/10 EA charges en shadow, `diag=Y`, `mode=DEMO`, aucune position, aucun ordre.

### Etat operationnel apres la passe

- Shadow semaine 2 actif sur 10 paires H1 avec EA 2.10 instrumente; a partir de la bougie
  02:00 UTC du 06/07, chaque ligne CSV/PostgreSQL contient whiplash + 13 champs SMC + setup_family;
  le cron horaire seed/resout/archive automatiquement.
- Verification attendue au prochain controle: presence des nouveaux champs dans les lignes
  de la bougie 02:00 (`grep 'whiplash=' EA_OMNI_VPS_FREQ_H1.csv`), puis montee en volume des vues
  `v_shadow_kpi_by_*` au fil de la semaine.
- Micro-execution demo: toujours NO-GO (criteres inchanges). La semaine 2 sert a confirmer/infirmer
  les contextes candidats de la semaine 1 (BTC/XAU/JPY, TC_ALIGNED, MEAN-REVERSION, London/Asia,
  IA ACCEPTE) et a mesurer les nouveaux flags SMC AVANT toute modulation.

### Reste ouvert (mis a jour 06/07)

1. Verifier la bougie 02:00 UTC (champs whiplash/SMC presents dans le Context).
2. Alerte monitor "CSV OMNI fige marche ouvert" (protection contre le prochain LiveUpdate).
3. Proxy TC residentiel: options documentees dans `reports/AUDIT_TOTAL_20260705.md` section 11
   (recommandation: Tailscale exit-node maison, sinon proxy ISP statique; scripts deja proxy-ready
   via `TC_PROXY_*`); en attendant, refresh local headful a planifier (Task Scheduler).
4. Multi-horizons TC (Intraday/ST/MT separes), couverture dynamique, commentaires riches:
   apres stabilisation des snapshots.
5. Purge du code mort EA (~90 lignes Legacy) : passe dediee future.
6. Desarmement eventuel de `EA_OMNI_ALL.set` / `EA_OMNI_XAU.set` (decision utilisateur).
7. Rotation secrets cote utilisateur: mot de passe demo dans `C:\Users\hp\.claude.json` (+5 backups),
   HAR Exness, `exness_cookies.txt` a ajouter au `.gitignore`.
8. Filtres correctifs (anti-whiplash actif, traitement TC_CONTRA, restriction VOLATILITE): a concevoir
   APRES 3-5 jours de mesure semaine 2, en s'appuyant sur les nouvelles vues.

## Complements: garde de vie, calibration risque, preparation micro-demo - 2026-07-06 (suite)

Reponse au "rapport expert" consolide fourni par l'utilisateur le 06/07: chaque point encore ouvert
est traite ci-dessous ou route explicitement.

### Preuve: l'instrumentation est vivante

Les champs de l'EA 2.10 sortent en production depuis 01:17 UTC (traitement de la bougie courante a
l'init): 18 des 20 dernieres lignes CSV contiennent `fvg=`, `liq_up_atr=`, `amd=`, `setup_family=`;
exemple XAGUSDm 01:17 `regime=TENDANCE ... setup_family=NONE`, GBPUSDm 01:17 avec bloc TC complet
(`TCscore=WATCH_ONLY TCconf=0 TCreason=assessment_defavorable,rr_limite,...`).

### Garde de vie du shadow (nouveau)

- `/opt/mt5-monitor/shadow_liveness.sh` + cron `/etc/cron.d/mt5-shadow-liveness` (*/20 min via
  `cron_notify.sh` -> Telegram immediat en cas d'echec).
- Logique: marche ouvert (reutilise `market_guard.sh`) + conteneur umed up + mtime du CSV shadow
  <= `SHADOW_LIVENESS_MAX_AGE_S` (defaut 4500s = 75 min, ajustable via `monitor.env`).
- Tests: nominal OK (`age=1619s`); declenchement force (seuil 1s) -> `CRIT ... exit=1` OK.
- Hashes: script `c8cc6f03c1e7251b90580bbaaadc702115b22a431076a12913b6f7602f28f217`,
  cron `8b2907a4725a7f9ad8338658230e137e93d46e22bb00daa8d758682edeca1035`.
- C'est la protection directe contre la classe d'incident de cette nuit (charts fermes / terminal mort /
  EA detache), quelle qu'en soit la cause.

### Hygiene secrets (suite audit)

- Les 4 copies en clair de `monitor.env` (3 `.bak` + celle du dossier backup Codex) ont ete deplacees
  hors de `/opt/mt5-monitor` vers `/root/env_baks_20260706/` (chmod 700). Zero copie `.bak` restante
  dans `/opt/mt5-monitor`. Le `monitor.env` actif est intact.
- `.gitignore` complete: `exness_cookies.txt`, `logs/tc_fetch_task.log`, `logs/tc_raw.jsonl*`,
  `logs/tc_coverage_latest.json`.
- Reste cote utilisateur: mot de passe demo en clair dans `C:\Users\hp\.claude.json` + 5 backups
  (config MCP metatrader-demo) - a nettoyer/roter quand il decide (ca cassera le MCP jusqu'a reconfig).

### Refresh TC planifie en local (nouveau)

- `tools/tc_fetch_task.cmd` + tache Windows `MT5_TC_Refresh` (toutes les 4h, prochaine execution
  06:49; log `logs/tc_fetch_task.log`).
- Limites assumees: s'execute seulement session Windows ouverte ("Interactive only"); le mode headless
  echoue quand la session TC est froide -> dans ce cas le log le montre et le VPS bascule proprement en
  `TC_STALE` (aucun faux frais). Le refresh fiable reste `TC_HEADLESS=0` manuel; le vrai fix permanent
  reste le proxy residentiel (options: Tailscale exit-node maison / proxy ISP statique - details
  `reports/AUDIT_TOTAL_20260705.md` section 11).

### Calibration RiskPercentBase par simulation (reponse au point "calibrer avec le graphique")

Monte-Carlo 20 000 chemins x 100 trades, capitalisation composee, perte=1R gain=RR (verifiable,
graine fixe). Probabilite d'atteindre un drawdown maximal >= 10% / >= 20%:

| WR | RR | risque/trade | P(DD>=10%) | P(DD>=20%) |
|---:|---:|---:|---:|---:|
| 35% | 1.5 | 2.0% | 99.9% | 90.5% |
| 40% | 1.5 | 2.0% | 99.1% | 67.6% |
| 40% | 1.5 | 1.0% | 70.4% | 11.7% |
| 40% | 1.5 | 0.5% | 14.6% | 0.0% |
| 45% | 1.5 | 1.0% | 40.8% | 1.9% |
| 50% | 1.5 | 2.0% | 82.6% | 14.3% |
| 50% | 1.5 | 1.0% | 17.6% | 0.2% |
| 50% | 2.0 | 1.0% | 6.7% | 0.0% |
| 55% | 2.0 | 1.0% | 2.4% | 0.0% |

Lectures directes:

1. La semaine 1 shadow (WR 38%, RR 1.5, base 2%) etait dans la zone `P(DD>=20%) ~ 70-90%`: le DD
   theorique de 41 pts observe n'est pas un accident, c'est la consequence mathematique du triplet.
2. Le profil micro-demo prevu (`RiskPercentBase=1`) n'est raisonnable QUE si le systeme filtre
   atteint reellement WR >= 45-50% (alors P(DD>=20%) < 2%). Si le WR reste < 45%, base 0.5%.
3. Regle de calibration continue: `v_shadow_rr_expectancy` fournit WR et RR realises par contexte;
   croiser avec cette table avant tout changement de `RiskPercentBase`.

Rappel de correction (le rapport consolide reprend encore l'ancienne lecture): "5 pertes consecutives
= 3.13% a WR 50%" est la probabilite que les 5 PROCHAINS trades perdent (q^5). La probabilite d'au
moins une serie de 5 pertes quelque part dans 100 trades a WR 50% est ~81% (DP exacte, confirmee par
`tools/loss_streak_prob.py`). C'est cette seconde valeur qui dimensionne `MaxConsecutiveLosses` et
`MaxDrawdownPercent`.

### Set micro-demo prepare (PAS charge)

`sets/MICRO_DEMO/EA_OMNI_MICRO_DEMO_H1.set` cree, conforme au plan micro-execution et volontairement
plus defensif que le profil shadow pour les premiers jours d'execution:

- `DiagnosticOnly=false` (execution demo), `AllowDemoOnly=true` (reel interdit);
- `RiskPercentBase=1.0`, `RiskPercentMax=8.0`, `MaxTradesPerDay=3`, `MaxAggregateRiskPct=6`;
- deltas defensifs assumes vs VPS_FREQ_H1: `AICanIncrease=false`, `AIDefensiveOnly=true`,
  `BoostRiskToMinLot=false` (l'IA ne peut que reduire pendant la phase de rodage);
- coupe-circuit herite: `MaxConsecutiveLosses=5`, pause 24h; journal separe `EA_OMNI_MICRO_DEMO.csv`.

Ce set n'est deploye NI dans les Presets NI dans le staging VPS. Il ne doit etre charge que sur GO
explicite de l'utilisateur, apres que les criteres 5.1 passent au vert sur un echantillon suffisant.

### Statut des cases du memo "rapport expert" (06/07)

| Point memo | Statut |
|---|---|
| VPN/Proxy renouvellement TC VPS | Scripts proxy-ready (`TC_PROXY_*`); AUCUN proxy fourni -> decision/achat utilisateur; en attendant: tache locale 4h + refresh manuel headful. |
| Multi-signaux TC en PostgreSQL | FAIT (table `tc_signal_snapshots`, archive horaire + `freshness_now`); capture de CHAQUE publication intra-jour = limite par la frequence de fetch (locale). |
| Etendue TC / couverture dynamique | En cours: capture passive de `technical_views_coverage` ajoutee au fetch local (voir addendum pipeline TC v2); ajout automatique de paires = decision ulterieure. |
| Commentaires TC (caution/choppy) | En cours: capture du texte complet + cle `comment=` (pipeline TC v2); exploitation en `mult_tc_quality` = APRES mesure. |
| Probabilite TC dans TCconf | En cours: scan systematique des payloads (cles prob/confidence/strength) + dump brut `logs/tc_raw.jsonl` pour trancher sur DONNEES; rien d'invente d'ici la. |
| tradingview-mcp (sentiment/divergences/figures) | NON commence - volontaire: aucune nouvelle source tant que TC/IA/news ne sont pas prouves utiles par le shadow (principe mesure-first). |
| finance-query (ecarts previsions) | NON commence - meme regle; FRED couvre deja VIX/credit. |
| Alpha Vantage/Finnhub en fallback TC | REFUS MOTIVE: ecrire des fichiers `AI_TC_*` depuis une autre source maquillerait la provenance et polluerait la mesure de la valeur TC. Si fallback un jour: fichiers `AI_AV_*` distincts. |

### Lecture des 2 articles MQL5 (references du document SMC utilisateur)

Articles lus et dissques le 06/07 (agent dedie, double passe).

Verdict de preuve: les deux articles n'apportent AUCUNE validation exploitable (backtests ~2 mois
chacun, chiffres absents ou en images illisibles, aucun out-of-sample, aucune baseline comparative).
Ils valent pour leurs definitions et idees de mesure, rien de plus.

- Article 22526 (AI + OB/BOS/FVG, XAUUSD H1): OB = derniere bougie opposee (lookback 100) MAIS
  entree conditionnee a un retracement >= 61.8% (de facto OB x OTE obligatoire - idee a mesurer chez
  nous); FVG 3 bougies avec seuil en points fixes (defaut de conception: devrait etre en % d'ATR);
  swings fractals 5/5 (nous 2/2); SL/TP fixes ou ATRx1.5/ATRx3. Le filtre IA (XGBoost->ONNX embarque
  via #resource, gate proba 0.60) est presente SANS AUC publie, SANS comparatif avec/sans, et labelise
  avec des TP/SL differents de l'execution (anti-pattern). Cohere avec notre mesure AUC~0.50: ne pas
  rouvrir le dossier filtre-IA. Seule miette: la technique #resource si un modele sizing passait un
  jour l'OOS.
- Article 20414 (ASMA, switching dynamique): le "sentiment" du titre est 100% derive du prix (aucune
  source externe): biais HTF = |prix - EMA200 H4| / EMA200 > 0.2% + structure H1/M30 + breakout ->
  5 etats -> mapping fixe tendance->BOS, breakout->FVG, neutre->OB. Aucune hysterese, aucun chiffre,
  symbole du backtest jamais nomme. La these centrale (switching > mono-strategie) n'est jamais testee.

Deltas actionnables retenus (MESURE uniquement, aucun n'active de modulation):

| # | Delta | Cout | Voie |
|---|---|---|---|
| 1 | Vue SQL jointe OB x OTE (espérance OB seul / OTE seul / OB∩OTE) | petit | SQL sur flags deja logges (a ajouter au prochain lot de vues) |
| 2 | Flag biais HTF: prix vs EMA200 H4, 3 etats (+0.2%/-0.2%/neutre) | petit | EA 2.11 (backlog) |
| 3 | Test de l'hypothese ASMA (OB en neutre / structure en tendance / FVG en breakout) | petit | SQL croisant amd/regime/flags existants |
| 4 | Taille du FVG en % d'ATR (`fvg_size_atr`) et espérance par bucket | petit | EA 2.11 (les bornes de zone ne sont pas loggees aujourd'hui) |
| 5 | Mitigation raffinee: retouche par meche vs cassure en cloture (`fvg_mit=0/1/2`) | petit-moyen | EA 2.11 |
| 6 | Profondeur de penetration de zone + MFE/MAE intra-trade | moyen | chantier "log intra-trade" (plus haute valeur deja identifiee) |
| 7 | Age des zones au toucher (fvg_age deja logge; ajouter ob_age) | petit | EA 2.11 |
| 8 | Regle pipeline ML: labeliser avec les MEMES TP/SL que l'execution | nul | regle de methode, consignee |

Rejetes: gate XGBoost a l'entree (art.1) et switching ASMA tel quel (art.2) - zero preuve, et
contraire a nos mesures.

Backlog EA 2.11 (prochaine passe de compilation, PAS cette nuit - le build 2.10 vient d'etre
deploye/revu et tourne): deltas 2, 4, 5, 7 ci-dessus + rien d'autre; toujours mesure pure.

## Pipeline TC v2 - multi-horizons, commentaires, sonde probabilite, couverture - 2026-07-06

Realisation: agent d'implementation (interrompu par l'utilisateur a ~90%), termine et valide par
Claude (test synthetique + fetch reel), puis contre-verifie par un agent de verification independant
(lecture seule, verdict OK).

### Changements (strictement ADDITIFS, compat EA/ai_pairs/tc_archive garantie)

- `tools/tc_scoring.py`: nouveau bloc partage `enrich_detail_fields()` (l.465-500) + `detail_safe()`
  (assainit `| ; =` et retours ligne), constantes DETAIL_HORIZONS (ih=intraday, st=shortTerm,
  jr=journey), DETAIL_COMMENT_KEYS, DETAIL_PROB_PARTS; hook `mt_` dormant si TC publie un jour du
  mediumTerm (rien d'invente).
- `tools/tc_fetch_pw.py`: dump brut `logs/tc_raw.jsonl` (rotation 20 Mo), capture PASSIVE de la
  couverture -> `logs/tc_coverage_latest.json`, append additif des cles v2 avec garde anti-collision
  `if k not in rec`.
- `tools/tc_signals.py`: memes cles v2 via le module partage (`_extra_detail`), apres scoring (aucune
  influence sur le score).
- Cles ajoutees a `AI_TC_DETAIL_<SYM>.txt` (fin de ligne): `ih_*`, `st_*`, `jr_*` (trend, published,
  age_h, rr, assessment, pivot, targets, title par horizon), `comment` (textes longs concatenes,
  cap 500), `tc_*` (sonde probabilite, cap 8), `payload_keys` (diagnostic).
- Surete verifiee par revue independante: (1) `detail_safe` neutralise `;` `|` `=` et retours ligne;
  (2) aucune cle legacy ne peut etre ecrasee (garde + prefixes); (3) dump/coverage sous try/except,
  ne peuvent pas faire echouer le fetch principal.

### 2 bugs latents PRE-EXISTANTS trouves par le test synthetique et corriges

1. `fmt_nums()` plantait sur `None` (support/resistance absent d'un payload TC) -> crash du fetch de
   la paire. Corrige dans les 2 fetchers en passant par `numbers()` (absorbe None), comme entry/targets.
2. `clean_text()` neutralisait `|` mais PAS `;` -> un titre TC contenant `;` remontait jusqu'au
   Context de l'EA et cassait la colonne CSV. Corrige (`;` -> `,`) dans les 2 fetchers.

### Validation et mise en production

- `py_compile` OK (4 fichiers, local + /opt + tc-scraper); test synthetique offline: ligne DETAIL
  generee avec cles legacy INCHANGEES et dans le meme ordre + cles v2, zero `;` -> PASS.
- Fetch reel: headless = echec session (limite connue); headful 03:04 = OK, 8 paires poussees
  (XAUUSD RR 2.85 attractive GOOD conf 77, publications 0.0-2.5h).
- Verification prod VPS: `AI_TC_DETAIL_XAUUSD.txt` = 26 cles legacy intactes + 25 cles v2, zero `;`.
  Premiere valeur metier immediate: divergence d'horizon exposee (`st_trend=bearish` vs
  `ih_trend/jr_trend=bullish`, st_pivot=4380 vs ih_pivot=4155).
- Deploiement: `/opt/mt5-monitor/tc_signals.py` `4782f3ce80f32c60087d824c7573749321161b630d8d6ef151710489d9c5d82e`,
  `/opt/mt5-monitor/tc_scoring.py` `0d26ddabe0a07bbea1180f162e276e919ddcd9aee43c4c7db7232e47d988d9fd`
  (+ memes fichiers dans tc-scraper:/data, py_compile OK).

### Reponses DEFINITIVES aux questions TC ouvertes (72 payloads reels analyses)

| Question checklist | Reponse mesuree |
|---|---|
| Horizons Intraday/ST/MT distincts ? | Le flux fibi publie `intraday`, `shortTerm`, `journey` (strategie derivee de l'intraday, meme dateTime). **`mediumTerm` N'EXISTE PAS** dans ce flux (0/72 payloads). La checklist supposait un trio Intraday/ST/MT: le troisieme horizon n'est pas fourni par TC ici. |
| shortTerm = signal distinct ? | OUI: dateTime toujours different de l'intraday, parfois de PLUSIEURS JOURS (5 paires sur 8 cette nuit avaient un shortTerm du 29/06). Consequence: toujours lire `st_age_h` avant d'exploiter `st_trend`. |
| Niveaux de probabilite TC natifs ? | **N'EXISTENT PAS** dans les payloads (aucun champ prob/confidence/strength). Le plus proche: `riskRewardRatio{value, assessment}`. `score_confidence` interne reste la seule mesure de confiance - c'etait la bonne decision de ne rien inventer. |
| Commentaires TC ? | OUI, 7 sources textuelles (summary 228-287c, multiTimeFrameAnalysis 191-312c, priceAnalysis, strategy, alternativeStrategy, insights, title) -> desormais concatenees dans `comment=` (cap 500). L'exploitation mots-cles (`mult_tc_quality`) reste a mesurer AVANT cablage. |
| Couverture dynamique ? | Capturee: **210 instruments** {code,name,symbol,ric} = 92 FX + 84 actions + 18 crypto + 10 indices + 4 futures + 2 metaux. Or=169 (XAU=), Argent=170. Toutes nos paires presentes + les candidats breadth de la recherche: **EUR/JPY(79), GBP/JPY(90), EUR/GBP(80)** et ~108 instruments exploitables en suffixe Exness "m" (dont BTCUSDm 22905, ETHUSDm 28851). L'ajout AUTOMATIQUE de paires reste une decision (charge EA/base). |

Observations mineures assumees: `ih_rr/st_rr` resteront vides (TC ne publie le riskRewardRatio que
dans journey); `payload_keys` tronque a 300 chars; le fichier `logs/tc_raw.jsonl` documente le schema
reel en continu pour les evolutions futures.

## EA 2.11, digest SMC, incident vues, chantier ordres pending - 2026-07-06 (fin de nuit)

### EA 2.11 deploye (les 4 mesures issues des articles MQL5)

Realisation par workflow multi-agents + double revue adversariale. La revue MQL5 a trouve UN defaut
mineur reel: sans garde `EMPTY_VALUE`, l'EMA200 H4 avec moins de 200 bougies d'historique aurait
produit un `htf_bias=DOWN` fallacieux (pollution des ~7 premieres semaines de tout backtest).
Corrige avant deploiement (1 ligne), recompile 0 erreur 0 warning.

Nouveaux champs de mesure (log-only):

- `htf_bias=UP|DOWN|FLAT|NA` (input `HTFBiasContextLog=true`): close H4 cloture vs EMA200 H4,
  bande neutre 0.2% — l'axe central d'ASMA, transforme en mesure;
- `fvg_size_atr` (taille de la zone FVG en ATR), `fvg_pen` (profondeur de penetration 0-1);
- `fvg_mit` passe de 0|1 a 0|1|2 (1 = retouche par meche, 2 = cassure en CLOTURE du bord oppose);
- `ob_age` (bougies depuis la bougie Order Block; surcharge `ComputeOBContext` avec parametre de
  sortie — la semantique du chemin de decision `RequireOBContext` est STRICTEMENT inchangee,
  verifie par la revue invariance).

Hashes: `src/EA_OMNI.mq5` = VPS `a0dae72ff8776ba618cead6cb92d20854ce1ec2066d889cb4e47bf0f97a0286a`;
`src/EA_OMNI.ex5` = VPS `8fdb78325dc2a3beba2876ebcb46a173337cfa4da18aa0d330594825a36a56f4`.
Redemarrage 02:19 UTC: 10/10 EA charges, `INIT_OK diag=Y`. Chaque signal de la semaine 2 porte
desormais 19 champs de mesure (setup_family, whiplash/flip_bars, 13 SMC v1, htf_bias, fvg_size_atr,
fvg_pen, ob_age).

### Digest Gmail enrichi (section Mesure SMC / whiplash)

`digest_shadow.sh` ajoute 5 sous-tableaux (Whiplash, OB/OTE, FVG, Phase AMD, Regime x Setup) avec
explication des lignes UNKNOWN_LEGACY. `bash -n` OK, test reel daily `exit=0` (mail envoye).
Hash deploye: `3ad9ee87ae8971013b85740109d060806cbf2349cdfe3c9047b4e955e4da889c`.

### Incident migration v3 + REGLE DE REJEU (a connaitre)

L'application de `migrate_smc_views3.sql` (hash `084d25165a0c520a926cc749bfabb37e5e2092fdc070c6d4203b5cdc6300a148`)
a fait tomber les vues de 26 a 19: le remplacement de `v_shadow_resolved` a entraine un DROP CASCADE
indirect des vues dependantes non recreees par v3. Detecte immediatement, repare: etat final
**28 vues v_shadow**, toutes verifiees une par une (kpi, by_whiplash/fvg/ote/amd/ob/liq_bucket/
ob_ote/htf_bias/fvg_size/regime_setup/amd_dir, rr_expectancy, drawdown, equity_curve...).

REGLE DE REJEU CANONIQUE: `v_shadow_resolved` appartient desormais a `migrate_smc_views3.sql`
(definition la plus riche). Rejouer `migrate_smc_views.sql` provoquera `cannot drop columns from
view` — c'est NORMAL: ne rejouer que ses vues KPI (extraction depuis `CREATE OR REPLACE VIEW
v_shadow_kpi_by_whiplash` jusqu'a la fin). Ordre complet apres un rebuild total:
`migrate_shadow_outcomes.sql` -> vues KPI de `migrate_smc_views.sql` -> `views2` -> `views3`.

### Chantier CONCU (reponse a la question utilisateur): signaux multi-ordres pending + memoire

Question posee: un signal horaire peut-il etre constitue de PLUSIEURS ordres stop et limit, chaque
signal etant au courant des precedents ?

Reponse et design retenu (mesure d'abord, execution ensuite):

- PHASE 1 - shadow (EA 2.12 + resolveur v2): pour CHAQUE signal, journaliser 3 plans d'entree
  theoriques concurrents: A = entree marche au close (l'actuel), B = ordre LIMIT au bord de la zone
  FVG/OB, C = ordre LIMIT au 50% de la zone (l'"equilibrium" des articles, jamais prouve par leurs
  auteurs). Chaque plan a son SL/TP et une regle d'expiration (N bougies sans fill = CANCELLED).
  Le resolveur simule d'abord le FILL (le prix a-t-il atteint le niveau limite ?) puis TP/SL.
  Nouvelles vues: esperance comparee A vs B vs C sur les MEMES signaux. Cela repond du meme coup
  au delta n.6 des articles (entree directe vs mi-zone) par la mesure.
- PHASE 2 - micro-demo (apres preuve): implementation reelle en ordres pending (LIMIT retracement
  + STOP breakout en OCO logiciel: l'un rempli annule l'autre), expiration automatique, et
  journalisation du style d'entree reellement servi.
- MEMOIRE DES SIGNAUX: deja partielle (etat whiplash par instance: dernier sens + bougie). Extension
  prevue avec la phase 1: registre des N dernieres zones signalees par symbole -> interdiction de
  re-signaler une zone deja mitigee, comptage des retests, distance au dernier signal. Log-only
  d'abord, comme tout le reste.
- STATUT: concu, PAS implemente. Prerequis: quelques jours de donnees 2.11 propres, puis passe
  dediee EA 2.12 + resolveur v2.

### Verdict article ASMA (20414) + mise en garde sur les resumes externes

L'analyse detaillee des 2 articles est dans la section "Lecture des 2 articles MQL5" plus haut.
Complements apres lecture du texte integral colle par l'utilisateur:

- Les RESUMES externes fournis avec les articles pretendent que les backtests "montrent" une
  amelioration du profit factor grace a l'IA (art.1) ou vs une approche fixe (art.2). C'est FAUX
  dans les deux cas: aucun des deux articles ne publie de comparaison avec/sans, ni AUC, ni chiffres
  lisibles; fenetres de test ~2 mois sans out-of-sample. Ne pas utiliser ces resumes comme preuve.
- Dans les commentaires d'ASMA, un lecteur rapporte avec les MEMES reglages: "it's blowing the
  account"; reponse de l'auteur: "results will differ, sometimes it's because of your broker".
  A verser au dossier "pourquoi on mesure nous-memes".
- Position inchangee et deja actee: prendre leurs IDEES de mesure (fait dans 2.11), jamais leurs
  conclusions; gate XGBoost d'entree et switching ASMA tel quel restent rejetes (notre propre
  mesure AUC~0.50 sur 2208 signaux fait foi).

## Experience "Option B" relais telephone : resultat mesure et retrait - 2026-07-06

Tentative d'autonomiser le fetch TC via un relais residentiel gratuit (Tailscale + Every Proxy sur
le telephone Android quotidien de l'utilisateur). DEMONTEE a la demande de l'utilisateur apres test.
Tout a ete retire : cookies de session purges du conteneur, TC_PROXY_SERVER retire de monitor.env,
tailscaled deconnecte/desactive sur le VPS (reactivable : `systemctl enable --now tailscaled &&
tailscale up`), export de session local supprime. Cote telephone : desinstaller Tailscale + Every Proxy.

CE QUE L'EXPERIENCE A PROUVE (a garder pour la suite) :

1. **L'IP residentielle regle bien la moitie Cloudflare** : via le relais (154.72.112.207), la page
   de login Exness S'EST CHARGEE — la ou l'IP datacenter du VPS n'a jamais depasse le challenge
   (mesure de juin). Le tunnel Tailscale lui-meme etait excellent (pong 182 ms, direct).
2. **Le blocage restant est l'EMPREINTE du navigateur du conteneur** : Chromium root/--no-sandbox
   -> l'API de login Exness repond "Some error happened. Try later." On ne combat pas ca (outils
   d'evasion anti-bot refuses depuis le 26/06).
3. **La voie session-import existe mais n'a pas pu etre testee en bonnes conditions** :
   export du storage_state du profil local (107 cookies) -> import dans le profil du conteneur
   reussi ; le test headful est tombe sur un relais mort (voir 4). Outil conserve :
   `tools/tc_export_session.py` (le JSON de session ne doit JAMAIS trainer : purge apres usage).
4. **Un telephone d'usage quotidien n'est pas un relais fiable** : HiOS (Tecno) tue Every Proxy
   ecran eteint — relais mort en ~20 min malgre "batterie non restreinte". Un relais viable
   exige un appareil DEDIE branche en permanence.

CONSEQUENCES OPERATIONNELLES :

- Le fetch TC reste LOCAL : le refresh fiable est le mode HEADFUL (`TC_HEADLESS=0`) ;
  le mode headless echoue meme session chaude (verifie 4x : 00:48, 06:33, 06:49, tests conteneur).
- Voies 24/7 restantes si souhaite un jour : appareil dedie a la maison (option B robuste,
  Tailscale reactivable en 2 commandes) OU proxy ISP statique paye (option C) + session-import
  (point 3) pour eviter le login dans le conteneur.
- L'EA reste protege quoi qu'il arrive : TC perime = neutralise (TC_STALE), jamais de faux frais.

### DECISION APPLIQUEE : tache TC headful a heures strategiques (GMT+1) - 2026-07-06

Choix utilisateur : "headful a heures fixes strategiques, debut et fin de sessions".
Tache Windows `MT5_TC_Refresh` recreee (tools/tc_fetch_task.cmd passe en TC_HEADLESS=0) :

- Lun-Ven : **02:50** (Tokyo), **07:50** (pre-Londres), **12:50** (pre-Overlap), **16:50**
  (fin Londres / NY), **21:50** (fin NY / Sydney) — heures LOCALES = GMT+1 (verifie vs UTC) ;
- Dimanche : **21:50** (pre-ouverture du marche) ; rien le samedi ;
- Reglages : AllowStartOnBatteries + StartWhenAvailable (rattrapage) + limite 10 min ;
- Chaque run : fenetre Chromium visible ~40-60 s sur le bureau.

PREUVE : run headful execute a 07:22-07:24 -> 8 paires poussees sur le VPS, publications fraiches
0.8-1.6 h (AUDUSD -0.950 STRONG conf 100, NZDUSD -0.750 GOOD), exit=0. Le pipeline TC local est
dans sa forme finale : fetch strategique 6x/semaine-type, archive horaire en base, gardes de
fraicheur EA. Limites assumees : PC allume et session Windows ouverte aux creneaux ; un creneau
manque = TC_STALE jusqu'au suivant (fail-soft) ; relance manuelle toujours possible.

### Premiers fills des plans B/C + vue amelioree - 2026-07-06 ~06:45 UTC

Verification des fills apres ~4h de marche (17 signaux a plans) + amelioration de la vue
`v_shadow_kpi_by_entry_plan` : nouvelle colonne `touched` (limite atteinte par le prix, fill
simule, meme si pas encore resolue) pour ne plus confondre "touche" et "resolu" — modifiee dans
`migrate_entry_plans.sql` (source de verite, survivra au rejeu horaire du seed) et deployee.

Premiere photo (n minuscule, mecanique prouvee — PAS des conclusions) :

| Plan | signals | touched | filled (resolus) | Lecture |
|---|---:|---:|---:|---|
| A (marche) | 349 | 349 | 317 | reference |
| B (limit -0.35 ATR) | 17 | **17 (100%)** | 3 (2 SL, 1 TP) | le retracement 0.35 ATR arrive quasi TOUJOURS en H1 -> B ne rate presque aucun trade et entre mieux |
| C (limit -0.70 ATR) | 17 | 9 (53%) | 2 (2 SL) | le pullback profond manque ~1 trade sur 2 -> cout d'opportunite reel |

Observations qualitatives des 17 premiers duels : USDJPY BUY 02:51 -> A et B finissent TP +1.5R
(B avec entree 4 pips meilleure), C jamais rempli (trade rate) ; les 2 USDJPY SELL perdants ->
A, B ET C tous SL (le pullback ameliore l'entree mais ne sauve pas un mauvais signal).
Rendez-vous a n>100 par plan pour des comparaisons d'esperance honnetes.

## Chantier A/B/C LIVRE : EA 2.12 + resolveur v2 deployes - 2026-07-06 matin

Le chantier concu plus haut ("signaux multi-ordres pending + memoire des signaux") est implemente
et deploye. Realisation : workflow multi-agents (3 implementeurs paralleles EA / SQL-seed /
resolveur Python + 2 revues adversariales dont une dediee ANTI-LOOKAHEAD en effort maximal),
verification croisee des 3 composants sur le contrat de donnees (cles Context = regex seed =
colonnes migration = export/import resolveur = vue), compilation 0/0.

### Contenu

- **EA 2.12** (mq5 `3562d4f9...`, ex5 `0425f42b...`, actif sur les 10 charts depuis 02:51 UTC) :
  pour chaque OBS_SIGNAL, 3 plans d'entree theoriques journalises dans le Context —
  A = marche au close (existant), B = LIMIT a entreeA -/+ 0.35*ATR, C = LIMIT a -/+ 0.70*ATR,
  chacun avec SL/TP recalcules (SL_ATR_Multiplier / RiskReward) et expiration `plan_exp=6` bougies.
  Nouveaux inputs log-only : EntryPlansContextLog, PullbackATR_B/C, PlanExpiryBars, ZoneRegistryLog.
  MEMOIRE DES ZONES : registre circulaire (10 zones/instance, zone = FVG compatible sinon bougie
  signal) -> `zone_retest=Y|N` + `sig_gap_bars=` (datetime dedie, whiplash non touche).
  Aucun ordre pending REEL : plans = mesure pure resolue offline.
- **Migration** `migrate_entry_plans.sql` (hash VPS `475f63cb...`) : 19 colonnes b_*/c_*/plan_exp
  + 2 index + vue `v_shadow_kpi_by_entry_plan` (3 lignes garanties PLAN_A/B/C : signals, filled,
  fill_rate_pct, positive, avg_r_per_fill, sum_r, pf_r, avg_r_per_signal ou CANCELLED=0).
  ZERO DROP ; v_shadow_resolved non touchee (regle de rejeu respectee).
- **Seed** (hash `82ad8a28...`) : extrait planB_/planC_/plan_exp de ea_context, initialise
  b_status/c_status='PENDING_FILL' si plan present ; ON CONFLICT preserve les statuts terminaux ;
  applique lui-meme migrate_entry_plans.sql si present ; anciens signaux -> NULL partout.
- **Resolveur v2** (`shadow_resolve.sh` `3a4c7791...`, `shadow_resolve_mt5.py` `e356c932...`) :
  simulation de FILL anti-lookahead (aucune bougie <= signal_dt ; fenetre = plan_exp*60 bougies M1
  OBSERVEES ; pas de fill -> CANCELLED result NULL), bougie de fill ambigue -> AMBIGUOUS_FILL_BAR,
  SL conservateur, result_r = ratio REEL (tp-entry)/(entry-sl), logique du plan A byte-inchangee,
  compat descendante (export sans colonnes b_* -> comportement identique a v1). Fonction pure
  testee offline sur 5 cas (fill->TP, fill->SL, jamais fill, ambigu, pas de bougies).

### Verification de deploiement

- Vue operationnelle : PLAN_A 327 signaux / PF 0.779 ; PLAN_B/C a 0 (attendu : aucun signal 2.12
  encore). Migration OK, bash -n + py_compile OK, hash EA conteneur = local.
- Run de preuve du refresh complet : seed + resolution A inchangee (332 signaux traites, 5 nouveaux
  de la bougie 02:00 seedes sans plans — produits par 2.11, correct).
- PREUVE FINALE ATTENDUE : premiers `planB_entry=` au prochain OBS_SIGNAL (bougie 03:00+ UTC),
  passage en PENDING_FILL au cron :07 suivant, puis fill/CANCELLED au fil des bougies. La vue
  v_shadow_kpi_by_entry_plan comparera A/B/C sur les memes signaux (fill_rate = cout d'opportunite
  des limits, avg_r_per_signal = verite portefeuille).

## Mesure de masse debloquee : backtest 5 ans des flags SMC - 2026-07-06 matin

### Decouverte : le terminal "MetaTrader 5 EXNESS" n'existe plus

En preparant le pilote backtest local, constat : `C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe`
et son data-dir `53785E09...` n'existent plus (remplaces par le terminal generique
`C:\Program Files\MetaTrader 5`, data `D0E8209F...` — coherent avec le patch compile.ps1 du 05/07).
Consequence : TOUTE la chaine backtest historique (`run_suite.ps1`, `auto_backtest.ps1`) pointait
dans le vide. De plus le terminal generique a PLUSIEURS comptes (Deriv-Demo, MetaQuotes, InstaForex,
Exness-MT5Trial4/9) -> le testeur echouait avec `symbol EURUSDm not exist` tant que le compte actif
n'etait pas Exness.

Correctifs appliques :

- `tools/run_suite.ps1` repare : TerminalExe/DataDir repointes + section `[Common]` avec
  `Login=436237293 / Server=Exness-MT5Trial9` (mot de passe memorise dans le terminal, PAS dans
  l'ini) — technique validee : le /config force le compte au lancement.
- `tools/run_smc_suite.ps1` (NOUVEAU) : suite dediee a la mesure de masse EA_OMNI instrumente —
  binaire dedie `EA_OMNI_BT.ex5` (copie de l'EA courant, n'interfere pas avec les deploiements),
  parametres injectes via `[TesterInputs]` (Strategy=5 AUTO, risque 1%, briques externes OFF pour
  isoler la price action, MaxDD=90 pour laisser tourner la mesure), journal isole par run dans
  `logs/runs/SMC_<sym>_H1_<periode>.csv`.

### Pilote valide (EURUSDm, 11 mois, H1)

- Test execute en 60 s ; **journal 2.35 Mo, 1635 lignes** : 119 trades REELS testeur
  (57 ENTER_BUY / 62 ENTER_SELL / 123 CLOSE) + 1083 NO_SIGNAL contextualises.
- **Les 19 flags 2.11 presents sur 1635/1635 lignes** (htf_bias, fvg, fvg_size_atr, ob_age, amd,
  setup_family, ote, liq_up_atr ; whiplash sur les lignes a signal).
- Balance finale 956.16 (-4.4%) : sans signification (parametres d'isolation, pas un verdict).

### Suite 5 ans lancee

`run_smc_suite.ps1` en cours sur 10 paires (EURUSD/GBPUSD/USDJPY/USDCHF/USDCAD/AUDUSD/NZDUSD/
XAU/XAG/BTC), 2021.07 -> 2026.06, H1. Attendu : des MILLIERS de trades testeur annotes SMC ->
mesure statistique massive des conditions (fvg/ob/ote/amd/htf_bias/whiplash) en complement du
shadow (~300 signaux/semaine). Resultats dans `logs/runs/SMC_*.csv` + `_smc_suite_summary.csv`.
Limites honnetes : profondeur historique broker variable selon la paire ; `Timeframe` EA non
injectable (reste H4 par defaut dans le detecteur, chart H1) ; briques IA/news/TC OFF par
construction — c'est un banc PRICE ACTION pur, exactement ce qu'il faut pour les flags SMC.
Premier resultat : EURUSDm 5 ans -> journal 12.3 Mo.

### Analyseur livre : tools/analyze_smc_bt.py (stdlib pur)

Apparie chaque ENTER a ses CLOSE (partiels inclus), calcule le R reel par trade
(R = somme[(exit-entry)/dist_risque * signe * fraction_lot]), produit `reports/SMC_BT_ANALYSIS.md`
(tables par dimension : setup_family, regime, session, htf_bias, fvg x fvg_near, fvg_mit, buckets
fvg_size_atr, ob_ctx, buckets ob_age, ote, amd, whiplash, buckets liq) + `reports/smc_bt_trades.csv`
(1 trade/ligne, 86 colonnes). Controles de rigueur passes sur le pilote : 119 trades apparies,
somme profits -43.70 vs -43.84 attendu (ecart = 1 position flottante fin de log), 0 incoherence
signe R vs profit, SL plein = R -1.0000 exact, 5 partiels recomposes exactement.
Usage multi-fichiers : `python tools/analyze_smc_bt.py "logs/runs/SMC_*.csv"`.

Premieres lectures du pilote (118 trades fermes, 11 mois, EURUSD seul — indicatif, PAS une preuve) :

| Dimension | Lecture |
|---|---|
| setup_family | CHOCH PF 1.38 (n=21) > TREND 1.08 (n=58) > SCALP 0.75 (n=37) — coherent avec la verite mesuree du projet (CHoCH porte l'edge, scalp detruit) |
| htf_bias | FLAT = poison (PF 0.73, n=21) ; UP/DOWN corrects (1.02/1.16) — 1er indice pro-flag ASMA |
| fvg_size_atr | bucket 0.5-1 ATR -> PF 1.73 (n=20) vs <0.5 -> 0.94 (n=90) — les petits FVG sont du bruit |
| global | edge brut ~nul (PF 1.00, WR 52%), les couts mangent tout — honnete, c'est le banc d'isolation |

Anomalies de format a traiter (TODO EA 2.13, avec le chantier A/B/C) :

1. Les lignes CLOSE loggent `Lot=0.00` (fraction fermee absente -> l'analyseur l'infere du profit;
   exact mais fragile) -> logger le lot ferme dans le journal.
2. Le champ TF logge `PERIOD_H4` (l'input Timeframe=H4 par defaut n'est pas injectable) alors que
   les noms de fichiers de la suite disent H1 : le banc mesure le detecteur H4 (le TF de l'edge
   prouve — assumee, mais renommer les tags de la suite en H4 pour honnetete).
3. Reasons non documentes rencontres : BREAKEVEN, PARTIAL_TP, BLOCK_LOSS_STREAK (geres).

### RESULTATS de la mesure de masse : 3656 trades, 5 ans, 10 paires - 2026-07-06

Suite terminee (10/10 journaux, ~124 Mo), analyseur passe avec controles (3650 trades fermes,
2 incoherences de signe / 3650, 378 anomalies mineures = quasi toutes "lot residuel 0.01" lie a
l'inference des partiels, sans effet materiel). Rapport complet : `reports/SMC_BT_ANALYSIS.md`
+ dataset trade-par-trade `reports/smc_bt_trades.csv` (3656 lignes x 86 colonnes).

GLOBAL : le moteur AUTO brut est legerement perdant sur 5 ans (somme -70.85R, PF ~0.96, WR 50%,
R net couts inclus -0.027/trade). C'est le banc d'isolation (IA/news/TC OFF) : verdict attendu,
la valeur est dans les VENTILATIONS.

CE QUI EST CONFIRME (grande taille d'echantillon, coherent avec l'histoire du projet) :

| Verdict | Preuve 5 ans |
|---|---|
| CHOCH = seule famille robuste | PF 1.08, +16.85R, n=470 (et MEANREV 1.10, n=125) |
| SCALP = destructeur | PF 0.88, **-83.22R, n=1372** — plus de la moitie des pertes du banc |
| Paires : JPY/BTC/CAD/XAU > CHF/NZD/EUR | USDJPY +17.6R (1.06), BTC +12.8R (1.11), USDCHF -35.7R (0.79), NZD -33.5R (0.88) — MEME CLASSEMENT que le shadow semaine 1 (CHF pire des deux cotes) |
| fvg_mit=1 (zone deja retouchee par meche) = poison | PF 0.83, -84.43R, n=1011 vs mit=0 -> 1.01 et mit=2 -> 1.02 — LE discriminateur SMC le plus net du banc |
| fvg_near=Y sur FVG BULL = mauvais | PF 0.71, n=198 (entrer quand le prix est DANS un FVG haussier) |

CE QUE LE 5 ANS TUE (lectures petit-n qui ne generalisent PAS — lecon anti-surajustement) :

| Illusion recente | Petit echantillon | 5 ans |
|---|---|---|
| "fvg_size 0.5-1 ATR = pepite" (pilote, n=20, PF 1.73) | 1.73 | **0.90** (n=797) — MORT |
| "htf_bias FLAT = poison" (pilote, n=21, PF 0.73) | 0.73 | **1.03** (n=417) — MORT ; DOWN 0.91/UP 0.99 : pouvoir discriminant faible du flag ASMA tel quel |
| "Overlap London/NY = mauvais" (shadow S1, n=68, PF 0.47) | 0.47 | **1.10** (n=557, +23.3R) — la lecture session de la semaine 1 etait du bruit de periode |
| "OTE golden zone = favoriser les entrees" (doctrine SMC) | — | ote=Y -> **0.84** (n=207) : PIRE, pas meilleur, tel qu'implemente |
| "whiplash = a bloquer" (seuil <10% de la checklist) | — | whiplash=Y -> **1.05** (n=167) vs N 0.95 : le filtre anti-whiplash aurait COUPE des trades legerement positifs — PRUDENCE avant de l'activer |

Limites du banc : ob_ctx=Y sur 99.5% des trades (OB 6 bougies trop permissif -> aucun pouvoir,
resserrer la definition pour mesurer) ; XAU/XAG sous-echantillonnes (43/34 trades : depot 1000$ +
risque 1% bloquent le lot minimum metaux -> refaire un run metaux avec depot 5000$) ; amd/liq sans
spread notable ; 6 trades non fermes en fin de fichiers.

MISE A JOUR metaux (re-run depot 5000$) : XAUUSDm 484 trades PF 0.96 (-9.5R), XAGUSDm 228 trades
PF 0.91 — le moteur AUTO brut y est legerement perdant comme sur les majors. AUCUNE contradiction
avec le portefeuille B verrouille : l'edge or prouve est AlphaGo+sweep, pas ce moteur AUTO.
Dataset consolide : **4291 trades** (rapport et smc_bt_trades.csv rafraichis ; version pre-metaux
conservee en *_H4.md/.csv).

IMPLICATIONS PROPOSEES (decisions utilisateur, rien d'active) :

1. Le 1er filtre ACTIF candidat n'est PAS SMC : c'est **desactiver SCALP dans l'AUTO**
   (l'action "PF<1 -> desactiver la plus mauvaise strategie" de la checklist 5.2, desormais
   fondee sur 1372 trades). A trancher apres confirmation croisee shadow (setup_family accumule).
2. 2e candidat : penaliser/bloquer les entrees quand `fvg_mit=1` (mesurable en shadow des
   maintenant, n deja consequent en backtest).
3. Suspendre l'idee d'anti-whiplash DUR tant que le shadow n'a pas confirme le signal backtest
   (le critere <10% de la checklist vient d'etre mis en doute par les donnees).
4. Le flag htf_bias/ASMA et l'OTE tels qu'implementes n'ont pas montre de valeur — les garder en
   mesure, ne rien cabler dessus.

### CADRAGE UTILISATEUR (06/07, a lire avant les implications ci-dessus)

Position reaffirmee par l'utilisateur, qui gouverne la lecture de tout ce banc :

- **Le backtest ne fait pas foi. Le juge, c'est le live/shadow.** Le banc 5 ans est un GENERATEUR
  D'HYPOTHESES (et un tueur d'illusions petit-n) ; aucune decision d'activation/desactivation ne se
  prend sur lui seul. Chaque implication ci-dessus devient donc une hypothese soumise au shadow
  (setup_family, fvg_mit, whiplash s'accumulent en live depuis le 06/07).
- **SCALP n'est pas abandonne.** "Il y a toujours de l'espoir, tout est possible" : conforme au
  principe "instrumentation sans abandon" du 05/07. Chantier lance : **SCALP RESCUE** — fouille
  conditionnelle des 1372 trades SCALP avec protocole anti-surajustement (decouverte sur
  2021-2024, validation sur 2024-2026, dimensions predefinies, seuils n/PF fixes a l'avance,
  comptage des hypotheses testees vs survivantes) -> les conditions survivantes deviennent des
  hypotheses A JUGER EN SHADOW, pas des regles. Rapport attendu : `reports/SCALP_RESCUE.md`.
- Re-run metaux lance en parallele (XAU/XAG, depot 5000$) pour corriger le sous-echantillonnage.

### RESULTATS SCALP RESCUE (protocole train 2021-24 / validation 2024-26) - 2026-07-06

137 hypotheses testees (42 SCALP + 95 TREND). Attendu par pur hasard avec ces seuils : 6-14
survivantes. Observe : 2 (imbriquees = 1 seule condition). Rapport : `reports/SCALP_RESCUE.md`,
script reutilisable `tools/scalp_rescue_analysis.py`.

- **SCALP : AUCUN signal conditionnel, des le train.** Baseline PF 0.84 ; meilleure cellule sur
  42 : USDJPY PF 1.02. Rien a valider — ce n'est pas un echec de validation, c'est une absence
  de niche dans les 16 dimensions predefinies. La ou le surajustement aurait pu fabriquer de faux
  espoirs, il n'y a rien.
- **TREND : 1 vraie decouverte** (2 survivantes imbriquees) : `TREND en session
  Overlap_London_NewYork` — PF train 1.23-1.33 / validation 1.19-1.32 / net couts 1.22-1.30,
  coherent partout. ~0.9 trade/semaine attendu. STATUT : hypothese shadow, PAS un edge (2/137
  compatible avec le hasard ; a ~0.9 trade/sem il faudra 12-18 mois de shadow pour trancher
  PF 1.2 vs 1.0 — fixer le n de jugement A L'AVANCE).
- Lecon anti-surajustement en direct : le bloc USDJPY-TREND (5 candidates, train PF 1.25-1.43,
  le plus seduisant) s'effondre uniformement en validation — mort apres mi-2024.
- Robustesse : **CHOCH tient des deux cotes** (1.04 -> 1.20, force recente — coherent avec les
  findings historiques) ; **MEANREV ne tient pas** (0.96 -> 1.49 = bruit/regime recent, son PF
  global 1.10 reposait sur la moitie recente).

NUANCE CAPITALE (equite du proces SCALP) : ce banc tourne sur le detecteur **H4** (input
Timeframe non injectable). Un "scalp" (bougie momentum ScalpBodyFrac) sur H4 n'est PAS du
scalping — le banc a juge SCALP hors de son habitat naturel. Deux voies d'espoir legitimes
restent ouvertes : (1) le SHADOW VPS tourne en H1 et accumule setup_family en live — son verdict
SCALP-H1 arrive tout seul ; (2) proces equitable en backtest : build dedie `EA_OMNI_BT_M15`
(default Timeframe=M15) a lancer sur le meme banc — prevu comme prochaine action.

## CONTRE-VERIFICATION ADVERSARIALE DE COMPLETUDE - 2026-07-06 matin

4 verificateurs independants (workflow) ont repris le "rapport expert" utilisateur ligne par ligne
avec mission de REFUTER chaque item declare fait, preuves a l'appui (fichiers, VPS, base, live).
Bilan : 28 items verifies — 24 FAIT avec preuve, 3 PARTIEL, 1 REFUTE (repare dans l'heure).

### Le REFUTE (et sa reparation definitive) : recidive du massacre des vues

CONSTAT verificateur : la base live ne comptait plus que 19 vues (au lieu de 28-29) — les 11 vues
SMC avaient RE-disparu apres ma reparation d'hier, et la section "Mesure SMC" du digest etait en
erreur silencieuse. CAUSE RACINE enfin identifiee : `shadow_outcomes_seed.sh` rejouait
`migrate_shadow_outcomes.sql` (et son DROP VIEW ... CASCADE l.136) A CHAQUE cycle horaire depuis
que le seed est entre dans la boucle (06/07 01:44). Chaque heure detruisait les vues dependantes.

CORRECTIF DEFINITIF (deploye et PROUVE) :

1. Le seed n'applique la migration de base QUE si la table `shadow_outcomes` n'existe pas
   (garde d'existence) — hash seed `6f493c57436519781a1d6981dd606a8d01ec5fff70d0ab93379ef85632e44d00`.
2. NOUVEAU `migrate_views_all.sql` (hash `2f362585f2a6f3e178767386cbc531da7e6c968f1f9830960a5bc22ecc56604e`) :
   fichier de CONVERGENCE (resolved v3 + les 12 vues KPI, ordre views3 -> KPI -> views2, zero DROP
   CASCADE), applique par le seed A CHAQUE cycle -> auto-cicatrisation permanente.
3. PREUVE anti-recidive : 29 vues AVANT un cycle refresh complet ET 29 vues APRES ; les 5 vues du
   digest + entry_plan + rr_expectancy + htf_bias repondent toutes.

### Matrice de completude (synthese des 28 items)

| Domaine | FAIT (preuves fortes) | PARTIEL / nuances |
|---|---|---|
| TC (8 items) | fetch local v2 en prod (DETAIL avec ih_/st_/jr_+comment+payload_keys sur le VPS), historique `tc_signal_snapshots` (archivage horaire actif, freshness_now), mediumTerm inexistant (0/32 events du payload reel), probabilite native inexistante (0 occurrence), couverture 210 instruments, proxy-ready + cron VPS desactive | Tache MT5_TC_Refresh : n'avait JAMAIS tourne (Interactive only + No Batteries + occurrence manquee) -> reglages corriges (StartWhenAvailable + batteries) et RUN DE PREUVE execute (log cree, exit=0, echec-doux headless conforme). Paires dynamiques = decision utilisateur (8 poussees / 210 couvertes). |
| EA/SMC (6 items) | v2.12 ligne-par-ligne (19 champs), hash ex5 conteneur = local, preuve LIVE (OBS_SIGNAL 05:00 AUDUSD : 6/6 cles + planB_entry=0.69321, en base 7 min apres), Q1-12 toutes remplies, vue entry_plan 3 lignes (13 plans B/C en cours de resolution) | AUCUN param UseSMC/mult_smc n'existe = "ouvert volontaire" CONFIRME reel (grep 0 occurrence, chaine de sizing sans multiplicateur SMC). Nuance : RequireOBContext existe dans le code mais false dans le set deploye -> dire "aucun filtre SMC ACTIF". |
| Infra/mesure (8 items) | 4 crons actifs (monitor, ai, shadow-audit :07, liveness */20), boucle horaire sans erreur, digest 07:05 exit=0 (05/07), micro-set conforme ET absent des Presets (contre-verifie par find), sets conteneur shadow-locked, NO-GO documente, 3 outils + 5 livrables banc presents, accumulation live (+35 signaux/24h) | Table des 6 criteres : DD/PF marques "non mesurable" a la redaction alors que mesures ensuite (0.8004/41 pts) -> complete ci-dessous. |
| Maths/docs (8 items) | loss_streak_prob REEXECUTE par le verificateur (81.01% confirme), coupe-circuit EA+set+VPS verifie, matrice RR corrigee, v_shadow_rr_expectancy VIVANTE (307 resolus, required_rr 1.647, verdict LOSS), 0 depassement risk (max 2.00%), erreur "3.13%" explicitement corrigee | Script Monte-Carlo n'etait pas committe -> CORRIGE : `tools/mc_dd_calibration.py` (seed fixe). Nuance honnete : le plafond 8% n'a jamais ete SOLLICITE en live (max observe = 2.00% = la base) — protection declarative non exercee. |

### Corrections documentaires issues de l'audit

- Table des 6 criteres micro-execution (section 04/07), valeurs completees a posteriori :
  Drawdown < 20% -> ECHEC (41.17 pts mesures le 05/07) ; PF > 1.0 -> ECHEC (0.8004). Verdict NO-GO
  inchange et desormais integralement chiffre.
- Precision proxy : `TC_PROXY_*` est implemente dans le helper `playwright_proxy()` de
  `tools/tc_scoring.py` (l.69-75), importe par tc_login/tc_fetch_pw/tc_signals — un grep litteral
  dans ces fichiers ne montre que l'import, c'est normal.
- Nuances de lecture a connaitre : (a) dans `v_shadow_kpi_by_entry_plan`, `filled` = plans RESOLUS
  (TP/SL/EXPIRED) — les PENDING_MORE_BARS avec `b_fill_dt` renseigne sont deja touches mais pas
  comptes ; (b) `b_bars_to_fill` est en bougies M1 alors que `plan_exp` est en bougies H1 ;
  (c) le CSV shadow est en UTF-16LE (tout grep brut lit des lignes vides) ; (d) les chiffres GLOBAL
  evoluent en continu (307 resolus au 06/07 06h vs 283 au 05/07) — dater toute citation.
- Compte des vues : la valeur verifiee et desormais STABLE est **29 vues v_shadow** (les mentions
  23/28/29 anterieures etaient des instantanes pris entre deux massacres — obsolete depuis le
  correctif de convergence).

### PROCES EQUITABLE SCALP-M15 : verdict - 2026-07-06

Execute : build dedie `EA_OMNI_BT_M15` (source `src/EA_OMNI_BT_M15.mq5`, seule difference =
default Timeframe=M15), Strategy=3 (SCALP pur), 6 paires x 5 ans, M15 natif, depot 5000$,
MaxTradesPerDay=24. Journaux ~1.1 Go, **18 963 trades** analyses (rapport
`reports/SCALP_M15_ANALYSIS.md`, dataset `reports/scalp_m15_trades.csv`).

VERDICT SANS APPEL — et la question decisive est tranchee :

| Symbole | n | WR | avgR | PF |
|---|---:|---:|---:|---:|
| AUDUSDm | 3319 | 46% | -0.13 | 0.76 |
| EURUSDm | 2971 | 46% | -0.14 | 0.75 |
| GBPUSDm | 3011 | 46% | -0.13 | 0.75 |
| USDJPYm | 3478 | 47% | -0.12 | 0.78 |
| BTCUSDm | 3266 | 48% | -0.09 | 0.83 |
| XAUUSDm | 2905 | 49% | -0.07 | 0.85 |

- **Ce ne sont PAS les couts** : somme R BASE PRIX (hors spread/commission) = **-2150.88R**,
  soit -0.113R/trade AVANT tout cout. Le detecteur momentum-bougie est intrinsequement
  anti-predictif en M15 : il achete la fin des impulsions que le marche retrace.
- Uniformite totale (6 paires sur 6, PF 0.75-0.85, 5 ans, ~19k trades) = defaut STRUCTUREL du
  couple detecteur ScalpBodyFrac + sortie FIX 1R, pas un probleme de conditions.
- Combine au verdict H4 (0 niche sur 42 conditions) : **le detecteur SCALP actuel, tel que code,
  n'a d'habitat ni en H4 ni en M15.** Toute enquete conditionnelle supplementaire sur CE detecteur
  serait du forage de bruit.

OU VIT ENCORE L'ESPOIR (honnetement) :

1. **Redessiner le scalp, pas le conditionner** : la seule famille scalp-compatible deja PROUVEE
   dans ce projet est le **sweep de liquidite** (c'est lui qui a rendu AlphaGo rentable sur l'or).
   Un detecteur "sweep M15" (chasse de stops sur un swing puis reintegration) est le candidat
   naturel de remplacement — chantier futur si l'utilisateur le veut, a instrumenter pareil.

### CHANTIER SWEEP M15 LANCE (le successeur du scalp) - 2026-07-06 matin

GO utilisateur ("il y a toujours de l'espoir"). Implemente par workflow + revue adversariale
anti-repaint (verdict OK, 0 bloquant) :

- Build de banc `src/EA_OMNI_BT_SWEEP.mq5` (+.ex5 `d9979a69...`) = copie du build M15 avec le
  detecteur de la strategie 3 REMPLACE : plus recent swing low/high CONFIRME (fenetre droite
  entierement cloturee AVANT la bougie de signal — anti-repaint strict, demarre a shift
  Swing_Right_Bars+2), signal si la meche chasse le niveau (profondeur >= SweepMinATR=0.10 ATR)
  et que le CORPS recloture de l'autre cote ; one-shot par swing (datetime, par direction) ;
  famille journalisee `setup_family=SWEEP` + contexte `sweep_atr= sweep_age=`. Nouveaux inputs :
  SweepSwingMaxAge=30, SweepMinATR=0.10. RIEN d'autre touche (verifie par diff complet).
- Nuances de revue (mineures, documentees) : le one-shot est consomme A LA DETECTION (un signal
  ensuite veto par les filtres consomme le niveau -> les comptages dependent des reglages de
  filtres) ; bougie outside sweepant les DEUX cotes -> priorite BUY (cas de coin rare).
- Compile 0 erreur (1 warning cosmetique inherant a la version "2.12-SWEEP" non numerique).
- BANC EN COURS : 6 paires x 5 ans, M15, Strategy=3 pur, memes parametres que le proces SCALP-M15
  (depot 5000, MaxTradesPerDay=24) -> tags `SWEEPM15_*`. Ensuite : analyzer + verdict train
  (2021-2024) / validation (2024-2026) — LES MEMES REGLES IMPITOYABLES que pour le scalp ;
  s'il survit, il devient une hypothese SHADOW (le juge final), pas un edge.

### VERDICT SWEEP M15 STANDALONE : negatif, pas de survivante au split - 2026-07-06

Banc execute (6 paires x 5 ans, ~1 Go de journaux, **10 677 trades**, rapport
`reports/SWEEP_M15_ANALYSIS.md`, dataset `reports/sweep_m15_trades.csv`) :

| Mesure | Resultat |
|---|---|
| Somme R BASE PRIX (hors couts) | **-1276.64R** (avg -0.12R/trade) — le signal lui-meme est negatif |
| PF par paire | 0.71 (JPY) a 0.90 (XAU) — negatif sur 6/6 |
| Split GLOBAL | train 0.736 / valid 0.843 — negatif des deux cotes |
| Split XAUUSD (meilleur cas) | train 0.848 / **valid 1.057** — la moitie recente frole l'equilibre MAIS le train echoue largement la porte d'entree (>=1.15) : profil "bruit recent" identique a celui qui a disqualifie MEANREV |

CONCLUSION HONNETE : le sweep-reintegration STANDALONE en M15 (swings fractals 2/2, profondeur
0.10 ATR, sorties ATR RR~1) n'a pas d'edge — negatif avant couts, uniforme, aucune poche.
Ne PAS iterer les parametres sur cette base morte (ce serait du minage de bruit).

MAIS le concept n'est pas refute — c'est son USAGE qui est tranche par les donnees :
la forme PROUVEE du sweep dans ce projet a toujours ete un **filtre de confluence sur des signaux
de TF superieur** (AlphaGo+sweep sur l'or, H1/H4), jamais une entree autonome M15. Redirection
de l'espoir, alignee sur les preuves :

1. EA 2.13 (backlog) : ajouter un flag de MESURE `sweep_recent=Y|N` (+ profondeur/age) au contexte
   SMC — un sweep confirme dans les N dernieres bougies au moment d'un signal CHoCH/Trend —
   puis mesurer sa valeur de confluence dans le shadow H1 et le banc H4 (vues by_*).
2. Le shadow H1 accumule deja setup_family : le verdict live de SCALP-H1 (detecteur momentum)
   tombera de lui-meme ; celui du sweep-confluence suivra une fois le flag 2.13 en place.
3. Bilan des espoirs scalp a ce stade : momentum H4 = mort (0 niche/42), momentum M15 = mort
   (-2151R/19k trades), sweep standalone M15 = mort (-1277R/10.7k trades) ; vivants :
   sweep-CONFLUENCE (pedigree prouve, a mesurer), TREND-Overlap (1 survivante du protocole,
   en jugement shadow), CHoCH (tient des deux cotes du split : 1.04 -> 1.20).
2. **Le juge live** : le shadow H1 accumule setup_family — le verdict SCALP-H1 en conditions
   reelles tombera de lui-meme (l'utilisateur accorde sa confiance au live, pas au banc).
3. Curiosite notee sans y croire : un anti-edge aussi regulier (-0.11R systematique) inviterait
   a tester l'INVERSION du signal — mais l'inversion paie les memes couts et ce genre de miroir
   survit rarement ; si teste un jour, meme protocole train/validation, pas d'exception.

### Etat operationnel - fin de nuit du 06/07

- Shadow semaine 2: EA 2.11 actif sur 10 paires H1, diag=Y, 19 champs de mesure par signal.
- Boucle horaire complete: archive TC (v2 multi-horizons, fresh) -> seed -> resolution multi-horizons
  -> rapport -> digest quotidien enrichi SMC.
- Gardes actives: shadow_liveness */20min, market_guard, coupe-circuit pertes consecutives,
  plafonds de risque, AUTO.set desarme.
- 28 vues d'analyse; TC v2 en production (couverture 210 instruments capturee); tache Windows
  MT5_TC_Refresh /4h; set micro-demo prepare NON charge; micro-execution toujours NO-GO.

## CLOTURE OPERATIONNELLE DU 19/07/2026

### Verdict immediat

- **OMNI fonctionne en double mode sur le compte DEMO**:
  1. son moteur natif execute des trades (`DiagnosticOnly=N`, journal MT5:
     `ORDRES AUTORISES`);
  2. le nouveau moteur Orderflow/Zone reste en observation Shadow.
- Le verrou
  `/mt5data/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/ZONE_LIVE.txt=0`
  bloque uniquement les ordres du moteur Orderflow/Zone. Il ne bloque pas les ordres natifs
  de `EA_OMNI`.
- Conteneurs `orderflow` et `omni-strategy`: **running/healthy**.
- Bot Telegram: **running**, polling actif, compilation Python du conteneur sans erreur.
- Le plafond final de risque est applique apres tous les multiplicateurs. L'IA, TC, news, macro
  et les series de resultats ne peuvent pas le depasser.
- Le drawdown utilise le pic reel d'equity. Il n'est plus reconstruit a partir de la balance
  courante et de l'historique des deals.
- L'execution native est deja active en DEMO. En revanche, **pas de GO pour activer l'execution
  du moteur Orderflow/Zone**: sa collecte Shadow recente n'a pas encore assez de resultats
  finalises.
- Controle du 19/07: l'export de compte indique `positions=16`, balance `10005.00`, equity
  `10000.19`. Ce compteur est global au compte; les journaux disponibles ne permettent pas encore
  d'attribuer proprement chacune des 16 positions a OMNI ou a un autre EA. Cette attribution doit
  etre ajoutee au journal scientifique via magic number, commentaire, ticket et strategie.

### Mesure Shadow disponible

Instantane historique live, melangeant plusieurs generations de code, a ne pas confondre avec un
backtest:

| Mesure | Resultat |
|---|---:|
| Scenarios historiques | 921 |
| Finalises | 915 |
| En attente | 6 |
| Profit Factor global | 0.882 |
| Somme | -61.77R |
| TC aligne | 146, PF 1.433, moyenne +0.197R |
| TC contradictoire | 128, PF 0.735, moyenne -0.160R |
| TC neutre/absent | 641, PF 0.816, moyenne -0.109R |
| MEANREV | 60, PF 1.401 |
| SCALP | 258, PF 0.938 |
| TREND | 210, PF 0.821 |
| CHOCH | 62, PF 0.908 |

Ces chiffres ne servent pas a supprimer automatiquement une paire ou une strategie. Ils servent a
identifier ce qui doit etre corrige, puis a mesurer la correction sur une cohorte propre. Le nouveau
moteur enregistre plusieurs hypotheses de sortie (1R, 2R, 3R, entree de zone et marche), les sources,
leurs ages, la strategie, le regime, la session, le risque theorique, MFE/MAE et l'issue finale.

### Sources externes

- Trading Central: les niveaux, horizon, pivot, objectifs, RR, confiance, commentaire et age de
  publication sont conserves. L'age est recalcule depuis l'heure publiee; un ancien instantane ne
  peut plus se declarer frais. Une source absente ou perimee reste neutre et ne peut pas amplifier.
- La collecte locale Playwright reste le chemin fiable. Le VPS n'a actuellement ni VPN ni proxy
  residentiel configure et Cloudflare bloque souvent son IP de datacenter. Le cron TC VPS est donc
  volontairement desactive plutot que de produire de fausses donnees. Un proxy ne doit etre ajoute
  qu'avec une configuration autorisee et testee, sans contournement de securite.
- DeepSeek: analyse structuree conservee en Shadow, avec contexte, sentiment, recommandations
  eventuelles et justification. Elle ne transmet aucun ordre.
- FairEconomy/news, FRED/macro et donnees par paire: age et validite journalises; source absente ou
  perimee = aucune amplification.
- Le garde marche evite les appels Forex inutiles le week-end. BTCUSD et ETHUSD restent autorises
  quand leur marche est ouvert.

### Telegram, vocal et rapports

- Commandes publiees: `/start`, `/menu`, `/status`, `/shadow`, `/sources`, `/signaux`,
  `/positions`, `/historique`, `/trading`, `/vocal`, `/chat`, `/reset`, `/settings`, `/help`.
- `/vocal` produit a la demande un resume audio utile du Shadow, avec repli texte si la synthese
  vocale echoue. Aucun flot vocal automatique n'est impose.
- `/trading` est reserve aux administrateurs mais reste **verrouille**. Ouvrir, fermer ou modifier
  un trade n'est pas encore relie a MT5. Le futur pont devra etre signe, limite a la demo, audite et
  exiger une double confirmation.
- Administrateurs confirmes dans la base du bot: `8641117832` et `6828069082`.
  Lecture seule: `7514084927`.
- Les alertes immediates restent destinees aux evenements importants. Les activites cron et scripts
  sont consolidees dans les rapports matin/soir. Les rapports Gmail utilisent le digest HTML; leur
  envoi depend toujours de la validite des identifiants SMTP.

### Verification technique

| Verification | Resultat |
|---|---|
| Tests `services/orderflow` | **198 passes** |
| Tests du bot dans l'image de validation | **13 passes, 1 ignore** |
| Tests du bot dans le Python Windows courant | Non executes: dependance `aiogram` absente localement |
| Compilation Python du bot deploye | OK |
| Demarrage/polling Telegram | OK |
| Commandes Telegram publiees | 14, dont `/trading` et `/vocal` |
| Compilation `EA_OMNI.mq5` | **0 erreur, 0 avertissement** |
| Audit des profils `.set` | 8 profils, 155 entrees, 0 echec |
| Vue PostgreSQL Shadow | 156 colonnes, 915 lignes finalisees lors du controle |

### Fichiers modifies ou ajoutes dans le perimetre de cette intervention

EA et profils:

`src/EA_OMNI.mq5`, `src/EA_OMNI.ex5`, `src/OmniZoneExec.mqh`,
`sets/EA_OMNI_ALL.set`, `sets/EA_OMNI_AUTO.set`, `sets/EA_OMNI_XAU.set`,
`sets/MICRO_DEMO/EA_OMNI_MICRO_DEMO_H1.set`,
`sets/SAFE_DEMO/EA_OMNI_SAFE_DEMO.set`,
`sets/RESEARCH_AGGRESSIVE/EA_OMNI_RESEARCH_AGGRESSIVE.set`,
`sets/USER_ACCEPTED_ADVANCED/EA_OMNI_USER_ACCEPTED_ADVANCED.set`,
`sets/USER_ACCEPTED_ADVANCED/EA_OMNI_VPS_FREQ_H1.set`.

Moteur et tests:

`services/orderflow/.env.example`, `services/orderflow/orderflow/config.py`,
`services/orderflow/orderflow/storage.py`, `services/orderflow/orderflow/telegram.py`,
`services/orderflow/orderflow/strategy/ai.py`,
`services/orderflow/orderflow/strategy/backtest.py`,
`services/orderflow/orderflow/strategy/bars.py`,
`services/orderflow/orderflow/strategy/confirm/orderflow.py`,
`services/orderflow/orderflow/strategy/feeds.py`,
`services/orderflow/orderflow/strategy/lifecycle.py`,
`services/orderflow/orderflow/strategy/notify.py`,
`services/orderflow/orderflow/strategy/runner.py`,
`services/orderflow/orderflow/strategy/shadow.py`,
`services/orderflow/orderflow/strategy/synergy.py`,
`services/orderflow/orderflow/strategy/zone_registry.py`,
`services/orderflow/tests/test_ai_shadow.py`,
`services/orderflow/tests/test_bars_freshness.py`,
`services/orderflow/tests/test_confirm.py`, `services/orderflow/tests/test_exec_notify.py`,
`services/orderflow/tests/test_fidelity.py`, `services/orderflow/tests/test_macro.py`,
`services/orderflow/tests/test_runner_persist.py`, `services/orderflow/tests/test_shadow.py`.

Infrastructure et mesure:

`infra/vps/monitor.env.example`, `infra/vps/cron.d/mt5-omni-reports`,
`infra/vps/mt5-monitor/digest_shadow.sh`,
`infra/vps/mt5-monitor/omni_setups_resolve.py`,
`infra/vps/mt5-monitor/omni_setups_resolve.sh`,
`infra/vps/mt5-monitor/shadow_audit_report.sh`,
`infra/vps/mt5-monitor/shadow_outcomes_seed.sh`,
`infra/vps/mt5-monitor/shadow_resolve_mt5.py`,
`infra/vps/mt5-monitor/test_omni_setups_resolve.py`,
`infra/vps/trading-pg/migrate_views_all.sql`, `tools/ai_pairs.sh`,
`tools/audit_omni_sets.py`.

Bot Telegram:

`services/omni-telegram-bot/.env.example`,
`services/omni-telegram-bot/requirements.txt`,
`services/omni-telegram-bot/bot/config.py`,
`services/omni-telegram-bot/bot/keyboards.py`,
`services/omni-telegram-bot/bot/main.py`,
`services/omni-telegram-bot/bot/texts.py`,
`services/omni-telegram-bot/bot/trading.py`,
`services/omni-telegram-bot/bot/voice.py`,
`services/omni-telegram-bot/bot/handlers/__init__.py`,
`services/omni-telegram-bot/bot/handlers/commands.py`,
`services/omni-telegram-bot/bot/handlers/voice.py`,
`services/omni-telegram-bot/tests/test_menus.py`,
`services/omni-telegram-bot/tests/test_voice.py`.

### Risques restants

1. Les performances historiques restent negatives globalement et les donnees recentes du nouveau
   moteur sont encore insuffisantes. Rentabilite non demontree.
2. La session TC VPS n'est pas autonome. Une actualisation locale valide doit continuer tant
   qu'aucun proxy autorise et stable n'est configure.
3. Gmail, DeepSeek, FRED, news et Telegram dependent de secrets externes qui peuvent expirer.
   Surveiller les statuts et effectuer une rotation sans inscrire les secrets dans Git.
4. `/trading` n'est qu'un point de menu securise; aucune commande distante MT5 n'est implementee.
5. Les 915 anciens resultats melangent plusieurs versions. Les decisions futures doivent s'appuyer
   sur des cohortes versionnees du nouveau Shadow, pas sur le seul total historique.

## ADDENDUM EXECUTION REELLE EN DEMO - 19/07/2026

La mention precedente "OMNI reste en Shadow" etait trop large. Etat verifie directement dans les
journaux MT5 du conteneur `metatrader-5-umed-mt5-1`:

| Element | Etat verifie |
|---|---|
| Compte | Exness Trial, mode **DEMO** |
| Execution native `EA_OMNI` | **Active**: `DiagnosticOnly=N`, `ORDRES AUTORISES` |
| Mesure Shadow | Active en parallele |
| Execution Orderflow/Zone | Bloquee: `ZONE_LIVE.txt=0` |
| Positions du compte | 16 |
| Positions Zone | 0 |
| Ordres Zone en attente | 0 |
| Balance / equity | 10005.00 / 10000.19 au controle |

Onze instances `EA_OMNI` sont visibles: sept paires Forex, XAUUSD, XAGUSD, BTCUSD et ETHUSD selon
les journaux disponibles. Les graphiques sont H1/H4, mais les instances initialisees indiquent
`TF=PERIOD_D1`; OMNI calcule donc actuellement ses signaux natifs sur D1. Ce point doit rester
explicite lors de toute comparaison de frequence ou de performance.

### Separation correcte des deux chemins

1. **Chemin natif OMNI**: CHOCH/multi-strategies, gestion de position et ordres autorises sur le
   compte demo.
2. **Chemin scientifique Shadow**: enregistre et evalue les scenarios sans ordre.
3. **Chemin Orderflow/Zone**: calcule ses scenarios mais ne peut pas envoyer d'ordre tant que son
   verrou reste a `0`.

Ainsi, Shadow ne remplace pas l'execution demo native. Les deux fonctionnent en parallele.

### Anomalies importantes constatees

1. La table PostgreSQL `omni_trades` contient actuellement **0 ligne**, alors que MT5 a des
   positions et que les journaux prouvent des operations. Le carnet scientifique ne capture donc
   pas encore les executions natives de `EA_OMNI`. Tant que ce pont manque, `/positions`,
   l'attribution du P&L et la comparaison "decision Shadow contre trade execute" sont incompletes.
2. Le 18/07, le journal terminal montre des ordres limites BTCUSD et ETHUSD plusieurs fois annules
   puis recrees. Ils ne sont plus presents au controle (`zpending=0`, `ZONE_LIVE=0`), mais cette
   boucle doit etre corrigee avant toute reactivation du moteur Zone.
3. Le 17/07, OMNI a envoye de nombreuses demandes identiques de modification d'une position
   GBPUSD, retour serveur `no changes`. Ce n'est pas une nouvelle decision de trading, mais cela
   surcharge le serveur et les journaux. La prochaine version compilee doit comparer le SL au pas
   de cotation avant tout `PositionModify`.
4. Le compteur de 16 positions est global au compte. Le prochain export scientifique doit inclure
   ticket, symbole, magic number, commentaire, strategie, heure d'ouverture, risque initial et
   version de l'EA pour attribuer chaque trade sans ambiguite.

### Chantier differe

La liaison exhaustive des transactions natives a PostgreSQL reste documentee mais est differee sur
instruction utilisateur. Aucun changement de l'EA ou des positions en cours n'a ete effectue pendant
ce controle.

## CONTROLE SOURCES, ALERTES ET RAPPORTS - 19/07/2026

### Etat operationnel

| Composant | Resultat |
|---|---|
| `orderflow` | running / healthy |
| `omni-strategy` | running / healthy |
| Bot Telegram | running, aucune erreur recente |
| PostgreSQL | running |
| Adminer | running |
| MT5 UMEd | running |
| Scripts critiques | 6/6 syntaxiquement valides |
| Dernier resume cron consulte | 262 executions, 262 succes, 0 echec |

Les scripts verifies par `bash -n` sont `monitor.sh`, `tv_ratings.sh`, `ai_pairs.sh`,
`ai_news_window.sh`, `macro_live.sh` et `digest_shadow.sh`. L'erreur de syntaxe ancienne encore
visible dans `/var/log/mt5-monitor.log` ne correspond plus au fichier actif: la version actuelle
est valide.

### TradingView

- Collecteur `tv_ratings.sh`: actif chaque heure a `:58`, syntaxe valide.
- Couverture observee: **11 fichiers** `AI_TV_*.txt`, soit tous les symboles actuellement attaches
  a OMNI.
- Age au controle: environ **17 minutes** pour les 11 fichiers.
- Exemples lus: BTCUSD `0.4455`, ETHUSD `0.6030`, EURUSD `0.2242`.
- Ces notes restent des donnees de confluence. Leur presence ne contourne ni le plafond de risque,
  ni les gardes du compte, ni les controles de fraicheur.

### Fraicheur des autres sources

| Source | Etat au controle |
|---|---|
| Trading Central | 32 fichiers score/detail; ages d'environ 2 h 28 a 17 h 12 |
| IA par paire | 10 fichiers; BTC/ETH rafraichis le week-end, Forex volontairement plus ancien |
| News | frais, environ 5 minutes |
| Macro | ancien, environ 31 heures, collecte Forex suspendue marche ferme |

TC reste partiellement ancien: chaque symbole doit continuer a etre juge individuellement selon
l'heure de publication. Une paire sans signal frais reste neutre et ne doit pas etre amplifiee.
Le cron TC du VPS reste desactive; la collecte Playwright locale demeure la source fiable.

### Telegram, Gmail et cles externes

La presence de la configuration a ete verifiee sans afficher les secrets:

- Telegram token et destinataires: configures;
- SMTP, compte et destinataire Gmail: configures;
- DeepSeek: configure;
- FRED: configure.

Les rapports HTML quotidiens, hebdomadaires, mensuels et annuels sont programmes. Les resumes
Telegram des crons restent limites au matin et au soir, avec alertes immediates en cas d'echec.

### Correction appliquee au rapport Gmail

Fichier: `infra/vps/mt5-monitor/digest_shadow.sh`.

1. Suppression du faux controle `AI_RISK.txt`, obsolete depuis le passage aux fichiers
   `AI_RISK_<PAIRE>.txt`.
2. Ajout de tous les fichiers `AI_TV_<PAIRE>.txt` dans le tableau de sante.
3. Un fichier TradingView de plus de deux heures est maintenant marque `ANCIEN`.
4. Script deploye sur le VPS et valide par `bash -n`.
5. Sauvegarde VPS:
   `/opt/mt5-monitor/backups/digest_shadow.sh.20260719Ttvhealth`.

## NOTIFICATIONS CLAIRES ET PLAFOND 10% - 19/07/2026

### Nouveau message "Signal a etudier"

Le format concis est deploye sur `omni-strategy`. Il affiche maintenant en premier:

- actif, direction et timeframe;
- entree et type d'ordre;
- stop;
- TP1, TP2 et TP3 disponibles;
- ratio risque/rendement;
- biais D1 et H4;
- prix actuel et distance de l'entree;
- news ou avertissement seulement lorsqu'ils sont utiles;
- etat d'execution: bloque, demo demandee ou Shadow.

Un score de **qualite de confluence**, et non une probabilite garantie de gain, est calcule sur 100:

| Score | Affichage |
|---:|---|
| 90-100 | Signal A+ - etude prioritaire |
| 75-89 | Bon scenario a etudier |
| 60-74 | Prudence |
| moins de 60 | Pas de trade propose - observation seulement |

Le score combine confirmation technique, alignement TC/TradingView, sweep, emplacement
premium/discount et presence d'un FVG. Le contexte scientifique complet reste en base; il n'encombre
plus la notification principale.

Clarification utilisateur: ce sont simplement des **idees de trade envoyees par Telegram pour etre
etudiees**. Ce ne sont pas des trades executes par `EA_OMNI`; elles ne les bloquent pas et ne
modifient pas leurs decisions. Le message indique maintenant:
`IDEE DE TRADE TELEGRAM A ETUDIER - Ce message n'est pas un trade execute par EA_OMNI`.

Fichiers deployes:

- `services/orderflow/orderflow/strategy/notify.py`;
- `services/orderflow/orderflow/strategy/zone_registry.py`.

Services `orderflow` et `omni-strategy`: `running/healthy` apres reconstruction.
Verification locale apres modification: **213 tests passes**.

### Plafond final demande a 10%

Le plafond natif `RiskPercentMax` est prepare a **10%** dans la source et les profils actifs
avances. Le calcul conserve l'ordre obligatoire:

`risque brut -> multiplicateurs -> reductions defensives -> min(risque obtenu, 10%)`.

Fichiers ajustes:

- `src/EA_OMNI.mq5`;
- `sets/EA_OMNI_ALL.set`;
- `sets/EA_OMNI_AUTO.set`;
- `sets/EA_OMNI_XAU.set`;
- `sets/USER_ACCEPTED_ADVANCED/EA_OMNI_USER_ACCEPTED_ADVANCED.set`;
- `sets/USER_ACCEPTED_ADVANCED/EA_OMNI_VPS_FREQ_H1.set`.

Compilation MetaEditor: **0 erreur, 0 avertissement**. Les instances deja attachees conservent
toutefois leur ancienne valeur `8%` jusqu'a leur prochaine reinitialisation. Elles ne sont pas
reinitialisees pendant que des positions sont ouvertes.

Point important: les journaux montrent que le plafond 8% ne bloquait pas les derniers signaux
(`max_cap=N`, risque final observe entre environ 0.24% et 1.36%). Le blocage crypto vu le 19/07 est
`BLOCK_ACCOUNT_EXPOSURE`: il vient de l'exposition des positions deja ouvertes. Monter le plafond
par trade ne contourne pas cette garde de compte.

### Pourquoi les cryptos ne tradent pas automatiquement

Le marche ouvert rend BTCUSD et ETHUSD **eligibles**, mais ne force jamais un ordre. Il faut encore
un setup valide, des donnees fraiches, une marge suffisante et toutes les gardes au vert.

- Le moteur natif OMNI est actuellement initialise sur `PERIOD_D1`: frequence naturellement faible.
- Le moteur Orderflow/Zone reste en Shadow avec `ZONE_LIVE=0`.
- BTCUSD disposait de donnees H4 exploitables au controle.
- ETHUSD etait temporairement bloque par `H4=STALE`; ses donnees M15 continuaient a arriver.
- L'exposition du compte bloquait egalement toute nouvelle entree Zone.

Apres la cloture des positions actuelles, il faudra verifier `acct_risk`, la fraicheur H4 et
`BLOCK_ACCOUNT_EXPOSURE` avant de reinitialiser OMNI avec le plafond 10%. Le plafond pourra ensuite
etre reduit progressivement a partir de mesures demo, comme demande.

## REGLE D'ARCHITECTURE CONSERVEE

Decision utilisateur definitive:

1. **OMNI trade automatiquement**: il ouvre, gere et ferme ses propres trades sans attendre une
   validation humaine.
2. **Telegram reste separe**: il envoie des idees de trade a etudier ou ignorer.
3. Le score d'une idee Telegram ne bloque, ne modifie et ne declenche jamais un trade natif OMNI.
4. L'ancien moteur obsolete sera archive apres la cloture de ses positions.
5. Le nouvel OMNI autonome ne doit pas etre archive ni transforme en simple bot de notifications.

Toute evolution future doit respecter cette separation.

## INCIDENT DE PERTES ET CORRECTION STRUCTURELLE - 23/07/2026

### Verdict executif

La serie de pertes n'est pas une preuve que toutes les regles de marche etaient mauvaises. Elle
revele surtout que le moteur Zone pouvait respecter chaque limite locale tout en accumulant un
risque global non mesure:

1. les ordres en attente n'entraient pas dans le calcul d'exposition;
2. un meme scenario pouvait etre annule puis repose de nombreuses fois;
3. chaque graphique pouvait annuler les ordres des autres graphiques;
4. des familles encore experimentales avaient ete autorisees en execution;
5. le suivi Shadow associait parfois plusieurs occurrences au meme identifiant stable;
6. le moniteur de compte lisait une ancienne valeur de perte journaliere.

Les protections limitaient donc certaines pertes individuelles, mais elles ne bornaient pas
correctement l'ensemble des engagements en attente. Les regles ont aussi une autre limite
fondamentale: elles peuvent reduire une perte, mais elles ne peuvent pas garantir qu'un signal a
plus de chances de gagner que de perdre. Cette probabilite doit etre demontree separement pour
chaque moteur, strategie, horizon et contexte.

Il n'est pas possible de garantir le retour d'une serie de gains. En revanche, les causes
techniques qui amplifiaient la serie de pertes ont ete corrigees et les variantes non prouvees ont
ete remises en Shadow.

### Chiffres verifies de l'incident

Jour analyse: 23/07/2026.

| Mesure | Resultat |
|---|---:|
| Trades clotures | 11 |
| Trades gagnants | 3 |
| Resultat normalise | -5.00 R |
| Resultat financier | -231.19 |
| Moteur principal | 7 trades, -3.00 R |
| Branche H4 autorisee trop tot | 4 trades, -2.00 R |
| Placements d'ordres en attente | 186 |
| Idees distinctes concernees | 41 |
| Repetitions maximales d'une meme idee | 15 |
| Risque recycle cumule par les placements | 77.10% |

Le chiffre de 77.10% ne signifie pas que 77.10% du compte etait expose simultanement. Il mesure
le risque repasse successivement dans les ordres annules et reposes. Il prouve une activite
anormale de recyclage et explique pourquoi les controles ponctuels donnaient une fausse impression
de securite.

Les pertes du jour ont touche plusieurs familles et actifs. Les gains EURUSD, EURJPY et USDCHF
n'ont pas compense les pertes FR40, BTC, AUS200, JP225, UK100, US500 et HK50. Il ne s'agit donc pas
d'une seule paire defectueuse.

### Pourquoi les regles semblaient respectees

Chaque ordre pouvait respecter son stop, sa taille et son plafond individuel. Toutefois:

- un ordre en attente ne comptait pas dans l'exposition;
- la perte journaliere ne reservait pas le risque des ordres armes;
- plusieurs ordres pouvaient donc devenir executables avant que la limite globale ne les voie;
- les annulations globales lancees par plusieurs graphiques recreaient ensuite les ordres;
- le plafond final par trade ne pouvait pas corriger cette omission de portefeuille.

Le probleme n'etait donc pas seulement le niveau du plafond. Monter ou baisser
`RiskPercentMax` sans compter les engagements aurait laisse la faille ouverte.

### Reponse exacte apportee par Shadow

L'ancien rapprochement Shadow/reel n'etait pas fiable: `setup_id` identifie une zone stable et
peut etre reutilise plusieurs jours. Une jointure sur ce seul identifiant attribuait parfois un
resultat a plusieurs occurrences. La base utilise maintenant l'identifiant exact de la ligne et
son horodatage.

Apres correction, Shadow montre bien des familles qui ont mieux fonctionne que l'execution, mais
aucune n'a encore assez d'observations pour justifier une promesse de rentabilite:

| Famille exacte | Shadow | Execution | Interpretation |
|---|---:|---:|---|
| Principal, OB B, intraday | 15 cas, +5.00 R, PF 2.00 | 3 cas, +1.00 R, PF 2.00 | Positif mais echantillon insuffisant |
| Principal, OB A, day | 4 cas, +1.08 R, PF 2.08 | 3 cas, +1.00 R, PF 2.00 | Positif mais beaucoup trop petit |
| Principal, OB A, intraday | 21 cas, +1.00 R, PF 1.10 | 2 cas, 0.00 R, PF 1.00 | Avantage trop faible pour conclure |
| H4 Shadow, FVG A, intraday | 13 cas, +3.00 R, PF 1.60 | Aucun cas equivalent | A conserver et mesurer en Shadow |
| Principal, FVG B, intraday | 55 cas, +1.90 R, PF 1.07 | 8 cas, -0.05 R, PF 0.99 | Avantage quasi nul |
| Principal, FVG A, day | 21 cas, +1.88 R, PF 1.21 | 13 cas, -2.66 R, PF 0.67 | Divergence importante a etudier |
| Principal, FVG A, intraday | 80 cas, 0.00 R, PF 1.00 | 15 cas, -3.60 R, PF 0.63 | Aucun avantage Shadow demontre |
| Principal, FVG A, swing | 10 cas, -3.00 R, PF 0.50 | 6 cas, -2.00 R, PF 0.50 | Defavorable dans les deux modes |
| Range cours, A, swing | 8 cas, -8.00 R | Non retenu | Branche clairement non prete |

Sur 52 occurrences exactement comparables, le resultat Shadow moyen est `-0.019 R` et le resultat
execute moyen `-0.076 R`. L'execution a donc ete plus mauvaise, mais Shadow n'etait pas lui-meme
globalement positif sur cet echantillon.

Conclusion Shadow:

- oui, certaines variantes OB auraient mieux resiste;
- non, les donnees ne permettent pas encore de dire qu'une strategie est durablement rentable;
- les variantes perdantes ne sont pas supprimees: elles restent mesurees sans execution;
- aucune paire ou strategie n'est abandonnee sur une seule semaine;
- le passage en execution exige une preuve propre a la famille, au moteur et a l'horizon.

### Correctifs appliques au moteur

Fichier principal: `src/OmniZoneExec.mqh`.

1. Un seul graphique maitre, BTC, gere les ordres Zone et les evenements d'execution. Les autres
   graphiques continuent d'alimenter leurs donnees, sans concurrence sur les ordres.
2. Les positions et les ordres en attente sont tous inclus dans le risque engage.
3. Un stop absent ou invalide rend le risque non borne et bloque le nouvel engagement.
4. La telemetrie separe maintenant risque rempli, risque en attente, risque engage et budget
   journalier engage.
5. Avant chaque nouvel ordre:
   `pertes realisees + risque positions + risque ordres en attente + candidat`
   doit rester inferieur ou egal a la limite journaliere Zone.
6. Une zone dont l'entree a deja ete depassee est memorisee afin de ne pas etre reposee en boucle.
7. Le plafond d'exposition bloque le nouveau candidat sans annuler globalement les ordres deja
   presents.
8. `ZONE_LIVE.txt` est lu de maniere atomique: absent ou `0` arrete les nouvelles executions;
   une lecture temporairement incomplete ne declenche aucun changement.

### Correctifs appliques a la preuve Shadow

Fichiers:

- `services/orderflow/orderflow/config.py`;
- `services/orderflow/orderflow/storage.py`;
- `services/orderflow/orderflow/strategy/gate_state.py`;
- `services/orderflow/orderflow/strategy/runner.py`.

Regles deployees:

- le moteur principal, H4 seul et Range ont des statistiques et verdicts distincts;
- une famille sans preuve ou avec trop peu de cas reste mesurable mais n'est pas autorisee en live;
- H4 seul et Range continuent en Shadow;
- H4 seul et Range ne peuvent plus armer d'ordre;
- la capacite utilisee inclut les ordres en attente;
- les trades et evenements sont relies a l'occurrence exacte du setup;
- le recalcul du gate a desactive les familles suffisamment mesurees sans avantage demontre:
  `FVG A intraday`, `FVG B intraday` et `RANGE_SHADOW`;
- les familles prometteuses mais inferieures au minimum de 30 observations restent en Shadow.

Migration PostgreSQL appliquee sans suppression:

| Controle | Resultat |
|---|---:|
| Setups presents | 975 |
| Trades presents | 63 |
| Evenements presents | 1612 |
| Evenements en attente relies a une occurrence | 634 |
| Trades relies a une occurrence | 63 |
| Evenements en attente non relies | 0 |
| Trades non relies | 0 |
| Identifiants incoherents | 0 |

### Surveillance corrigee

`infra/vps/mt5-monitor/account_guard.sh` lit maintenant:

- la vraie perte journaliere Zone `zday_loss`;
- le budget journalier engage `zday_committed`;
- le risque de compte engage, positions et ordres en attente;
- le nombre d'ordres en attente.

Le script est execute toutes les cinq minutes. Le dernier controle manuel a correctement detecte
une perte journaliere d'environ 1.9%, un budget engage de 2.64%, une position et aucun ordre en
attente. L'ancienne valeur erronee restait a zero et n'est plus prioritaire.

### Validation technique

| Verification | Resultat |
|---|---|
| Tests automatises Orderflow | 533 passes |
| Compilation `EA_OMNI.mq5` | 0 erreur, 0 avertissement |
| Verification de format Git | Propre |
| Syntaxe du moniteur VPS | Valide |
| Schema PostgreSQL | Migre et coherent |
| Services `orderflow` et `omni-strategy` | Demarres et sains |
| Source et EX5 du VPS | Identiques aux fichiers locaux |
| Ordres en attente apres confinement | 0 |

Le redemarrage du conteneur MT5 a charge le nouvel EX5. La position ouverte a ete conservee par le
serveur du courtier et reste protegee par son stop et son objectif.

### Etat de confinement au moment de l'audit

- `ZONE_LIVE.txt=0`: nouvelles executions Zone desactivees;
- aucun ordre en attente;
- une position FR40 Zone encore ouverte et protegee;
- H4 seul et Range: Shadow uniquement;
- les moteurs continuent de produire les observations necessaires;
- meme si le fichier live etait active par erreur, le budget journalier engage actuel bloquerait
  un nouveau candidat;
- l'EA natif et les idees Telegram restent des circuits separes.

### Decision technique recommandee au moment de l'audit

**NO-GO recommande a ce stade pour reactiver l'execution Zone.**

Le code corrige est operationnel, mais la preuve statistique n'est pas encore suffisante. La
reprise ne devra pas etre decidee sur une nouvelle petite serie de gains. Conditions minimales:

1. laisser Shadow accumuler au moins 30 resultats resolus par famille exacte;
2. exiger un PF net superieur a 1 et une esperance positive apres couts;
3. verifier que les conclusions tiennent sur plusieurs sessions et regimes;
4. n'autoriser qu'une famille prouvee a la fois en micro-execution demo;
5. conserver la limite journaliere engagee et le comptage des ordres en attente;
6. ne jamais confondre score de confluence, probabilite de gain et rentabilite observee.

Les garde-fous empechent maintenant la repetition de l'accumulation cachee observee le 23/07. Ils
ne creent pas une strategie gagnante a eux seuls. L'avantage de chaque branche devra etre demontre
par les nouvelles mesures Shadow exactes.

### Risques restants

1. Aucun modele, IA, TC ou ensemble de cours ne garantit une serie de gains.
2. Les variantes OB positives ont encore moins de 30 observations resolues.
3. Le graphique BTC est le point de commande unique du moteur Zone. C'est necessaire pour eviter
   les courses entre graphiques, mais son activite doit rester surveillee par les controles de
   fraicheur et le watchdog existants.
4. Certaines notifications Telegram en HTML peuvent etre refusees par Telegram; le repli en texte
   fonctionne et a livre les alertes.
5. La position FR40 existante conserve son risque jusqu'a sa fermeture par stop, objectif ou
   decision explicite de l'administrateur.

### Liste exacte des fichiers modifies pour cet incident

- `PATCH_PLAN.md`;
- `infra/vps/mt5-monitor/account_guard.sh`;
- `services/orderflow/orderflow/config.py`;
- `services/orderflow/orderflow/storage.py`;
- `services/orderflow/orderflow/strategy/gate_state.py`;
- `services/orderflow/orderflow/strategy/runner.py`;
- `services/orderflow/tests/test_carte_fraiche.py`;
- `services/orderflow/tests/test_gate_state.py`;
- `services/orderflow/tests/test_h4_only_shadow.py`;
- `services/orderflow/tests/test_loss_pause.py`;
- `services/orderflow/tests/test_range_cours.py`;
- `src/EA_OMNI.ex5`;
- `src/OmniZoneExec.mqh`.

Sauvegardes creees sur le VPS avant deploiement:

- `/opt/orderflow/pre-incident-fix-20260723.tgz`;
- `/opt/orderflow/pre-incident-mql-20260723.tgz`;
- `/opt/mt5-monitor/account_guard.sh.pre-incident-20260723`.

## REPRISE ZONE DEMO ET VERDICTS TELEGRAM - 23/07/2026

### Decision utilisateur appliquee

Apres lecture du diagnostic, l'utilisateur a demande une reprise `ZONE_LIVE=1` en mode normal afin
d'observer aussi les defauts qui n'apparaissent que pendant une vraie execution demo.

Cette decision remplace le NO-GO recommande plus haut, sans supprimer les protections obligatoires.
Le sens exact de "normal sans restriction" applique ici est:

- les familles principales encore en mesure peuvent piloter un ordre demo sans attendre 30 cas;
- une famille deja mesuree perdante et retrogradee reste bloquee;
- H4 seul, Range et le scenario B restent en Shadow pour fournir un groupe de comparaison;
- le verrou compte demo, les stops, le plafond par trade, le risque engage, le budget journalier,
  la fraicheur des donnees, les news et les gardes de drawdown restent actifs;
- aucune option ne peut rendre le risque non borne.

Le reglage de deploiement explicite est:

`STRATEGY_GATE_REQUIRE_PROOF_FOR_LIVE=false`

La valeur par defaut du code reste `true`. Le mode plus permissif est donc un choix visible du
deploiement demo, pas une degradation silencieuse de la valeur sure par defaut.

### Ce que signifie reellement ZONE_LIVE

`ZONE_LIVE` n'active pas directement toutes les strategies. Il autorise l'EA MetaTrader a
synchroniser les ordres presents dans les feeds `POI_<SYMBOLE>.txt`.

La chaine exacte est:

`prix MT5 -> zones et scenarios -> filtres et gardes -> juge -> feed POI -> ZONE_LIVE -> ordre MT5`

Ainsi:

- `ZONE_LIVE=0`: les plans sont calcules, affiches et mesures, mais l'EA ne pose aucun nouvel ordre
  Zone;
- `ZONE_LIVE=1`: l'EA peut poser les seuls plans encore presents dans le feed apres tous les
  controles;
- le switch ne contourne jamais les plafonds de risque ni le verrou demo;
- une branche Shadow n'entre pas dans le feed executable.

La formule precedente "un interrupteur ouvrant toutes les strategies" etait donc imprecise. Il
s'agit d'une autorisation finale d'executer les plans deja selectionnes.

### Telegram: bilan Shadow et verdicts exacts

Deux vues distinctes sont maintenant deployees:

- `/shadow`: bilan global des idees suivies, resultats termines, gains/pertes en R, cas en attente,
  annules ou ambigus;
- `/verdicts`: une ligne par famille et horizon avec nombre de cas resolus, facteur de profit,
  esperance, distance au verdict et droit actuel de piloter ou non un ordre.

Le menu Shadow contient aussi:

- `Verdicts Shadow detailles`;
- `Toutes les mesures`;
- `Explique-moi ce rapport`.

Le rapport `/verdicts` affiche en tete l'etat reel publie toutes les 30 secondes:

- execution Zone active ou arretee;
- preuve obligatoire ou execution demo permise pendant la mesure;
- statut H4, Range et scenario B;
- famille validee, encore en mesure ou retrogradee.

Une famille encore en mesure est decrite sans ambiguite:

- en mode preuve obligatoire: aucun ordre avant verdict;
- dans le mode demo actuel: elle peut piloter un ordre demo;
- une branche Shadow: observation uniquement;
- une famille retrogradee: aucun ordre, mesure continue.

### Etat verifie apres activation

Etat observe apres redemarrage et propagation:

| Element | Etat |
|---|---|
| `ZONE_LIVE` | `1` |
| Politique de preuve avant execution | desactivee explicitement pour le test demo |
| Moteur principal | execution demo autorisee |
| H4 seul | Shadow |
| Range | Shadow |
| Scenario B | Shadow |
| Familles retrogradees | toujours bloquees |
| `orderflow` | running, healthy |
| `omni-strategy` | running, healthy |
| Bot Telegram | running, 0 redemarrage en erreur |
| Position Zone existante | 1 |
| Ordres Zone en attente | 0 |
| Risque engage courant | environ 0.70% |
| Risque non borne | 0 |
| Budget journalier engage | environ 2.64% |

Le budget journalier engage depasse actuellement le plafond de 2%. Par consequent, l'activation
est bien reconnue mais aucun nouveau candidat ne peut etre pose tant que cette garde n'est pas
revenue sous sa limite. Il ne faut pas contourner ce blocage: il prouve que la correction du risque
engage fonctionne.

### Validation

- tests Orderflow: **533 passes**;
- tests Telegram ciblant Shadow, verdicts, menus et voix: **74 passes**;
- compilation Python des fichiers Telegram modifies: valide;
- suite Telegram complete sur le VPS: **243 passes, 2 echecs preexistants** dans
  `tests/test_remarks.py`, sans rapport avec Shadow ni les ordres;
- services reconstruits et redemarres;
- aucun `Traceback` ni erreur de demarrage dans les journaux apres activation.

### Fichiers modifies pour cette reprise

- `PATCH_PLAN.md`;
- `services/orderflow/.env.example`;
- `services/orderflow/orderflow/strategy/runner.py`;
- `services/omni-telegram-bot/bot/gate_view.py`;
- `services/omni-telegram-bot/bot/handlers/commands.py`;
- `services/omni-telegram-bot/bot/handlers/dashboard.py`;
- `services/omni-telegram-bot/bot/keyboards.py`;
- `services/omni-telegram-bot/bot/main.py`;
- `services/omni-telegram-bot/bot/texts.py`;
- `services/omni-telegram-bot/tests/test_gate_view.py`;
- `services/omni-telegram-bot/tests/test_menus.py`.

Etat de deploiement modifie sans exposer les secrets:

- `/opt/orderflow/.env`: ajout de
  `STRATEGY_GATE_REQUIRE_PROOF_FOR_LIVE=false`;
- `ZONE_LIVE.txt`: passage atomique de `0` a `1`.

Sauvegardes ajoutees:

- `/opt/orderflow/.env.pre-zone-normal-20260723`;
- `/opt/omni-telegram-bot/pre-verdicts-20260723.tgz`.

## ENERGIES, TC ET IA CONTEXTUELLE MESURABLE - 23/07/2026

### Verdict immediat sur l'absence de nouvel ordre

OMNI n'etait pas en panne. Les controles live ont trouve:

| Controle | Valeur verifiee |
|---|---:|
| `ZONE_LIVE` | `1` |
| Marches suivis par le cerveau | 27 |
| Position ouverte | 1 |
| Ordre en attente | 0 |
| Risque de la position ouverte | 0,7003% |
| Position sans stop mesurable | 0 |
| Risque journalier deja engage | 2,6445% |
| Plafond journalier engage | 2,00% |

Des candidats valides existaient, mais la garde `BLOCK_DAILY_COMMITTED` les a refuses. Le plafond
ne doit pas etre contourne: il empeche d'empiler de nouveaux risques alors que le budget de la
journee est deja depasse. La position existante reste geree normalement.

### Brent et gaz naturel: chaine complete

Les noms broker ont ete verifies depuis l'interpreteur Python connecte au terminal MT5:

| Marche | Symbole broker | Digits | Point | Historique H1 |
|---|---|---:|---:|---|
| Brent | `UKOILm` | 3 | 0,001 | disponible |
| Gaz naturel | `XNGUSDm` | 4 | 0,0001 | disponible |

Les cinq exports `D1`, `H4`, `H1`, `M15` et `M1` existent maintenant pour les deux marches. Le
cerveau a deja produit des hypotheses Shadow. Les horizons intraday ont ete correctement declares
perimes pendant la pause quotidienne des contrats au lieu de fabriquer un ordre depuis un prix
arrete.

Le branchement est complet dans:

- le registre des instruments et la gestion des news USD;
- l'export multi-marche de l'EA;
- TradingView (`FX:UKOIL` et `OANDA:NATGASUSD`);
- Trading Central (`0#LCO:` et `0#NG:`);
- les appels IA par paire;
- la persistance et la resolution Shadow.

La verification TradingView live a produit `UKOIL=+0,4000` et `XNGUSD=-0,0879`.

### Trading Central: erreur platine corrigee

Le code `.XPT` etait une mauvaise interpretation. Le fichier passif de couverture TC contient le
Brent et le gaz naturel, mais aucun instrument platine. Le platine est donc publie comme:

`score_action=NO_COVERAGE|tc_coverage=none|bias=0.000`

Ce statut est distinct de `TC_STALE`, `TC_MISSING` et d'une contradiction. Il ne peut ni bloquer ni
amplifier un signal. Il reste visible dans les mesures.

La session Playwright locale est actuellement expiree: profil present, mais aucun jeton ni flux TC
connecte. `TC_FETCH_STATUS` indique donc `complete=0`, `auth=missing`, tous les instruments
recuperables en echec, et seulement `XPTUSD` en `NO_COVERAGE`. Aucun ancien fichier n'est presente
comme un rafraichissement reussi.

Aucun VPN/proxy residentiel operationnel n'a ete prouve sur le VPS. La collecte fraiche reste
dependante de la reconnexion locale Playwright. Le code sait utiliser un proxy configure, mais
aucun contournement non verifie de Cloudflare n'a ete active.

### IA rendue plus utile sans pouvoir aveugle

Deux niveaux IA sont maintenant separes:

1. l'IA de contexte par paire peut encore reduire ou moduler la taille via `AI_RISK_<PAIR>.txt`,
   toujours sous les plafonds durs;
2. l'IA de chaque setup reste Shadow et produit des variables a mesurer, sans ouvrir un ordre.

L'IA par paire ne retourne plus seulement un chiffre et une phrase. Elle ecrit aussi
`AI_CONTEXT_<PAIR>.json` avec:

- regime de marche;
- biais directionnel Shadow de -1 a +1;
- priorite de la paire de 0 a 100;
- confiance dans l'analyse, distincte d'une probabilite de gain;
- qualite des donnees;
- action Shadow (`FAVOR`, `NEUTRAL`, `REDUCE`, `AVOID`, `WAIT`);
- these, cas contraire, invalidation et prochaine variable a surveiller;
- lecture prudente de l'historique mesure;
- facteur propose, facteur reellement applique et raison du plafonnement.

Les donnees fournies a DeepSeek comprennent maintenant TC et son age, TradingView H1 et son age,
FairEconomy, FRED, l'etat live du compte, les trades OMNI reels et les resultats Shadow de la paire.
Une source absente ou perimee n'empeche pas une analyse ni une reduction, mais interdit toute
amplification au-dessus de 1.

Exemple live verifie pour le Brent:

| Champ | Resultat |
|---|---|
| Regime | `RANGE` |
| Biais Shadow | `+0,20` |
| Priorite | `30/100` |
| Confiance d'analyse | `40/100` |
| Qualite | `PARTIAL` |
| Action | `NEUTRAL` |
| Facteur propose / applique | `0,70 / 0,70` |
| Garde | TC ancien et source externe incomplete |

L'avis explique le leger biais TradingView, l'anciennete de TC, l'absence d'historique Brent
resolu et la performance recente negative. Il n'invente donc ni probabilite de gain ni avantage
statistique.

Pour chaque setup, l'IA recoit en plus trois preuves separees sur 90 jours:

- meme setup exact (paire, famille, timeframe et direction);
- ensemble des resultats de la paire;
- famille et timeframe sur toutes les paires.

Elle doit produire `KEEP`, `REDUCE`, `SKIP`, `WAIT` ou `INSUFFICIENT_DATA`, le regime, le cas
contraire et les prochaines observations. Les rapports journalier et d'audit compareront ensuite
les resultats resolus par verdict et par action IA: nombre, taux de gain, R moyen, R total et PF.

Les premiers historiques IA sont encore trop petits et parfois contre-intuitifs. Les champs
directionnels et les actions restent donc Shadow. Leur utilite devra etre prouvee avant de leur
donner un effet d'execution.

### Familles perdantes

Les familles deja retrogradees restent exclues des ordres mais continuent a etre calculees,
persistees et resolues en Shadow:

| Famille | Cas resolus | PF | Esperance R | Ordre |
|---|---:|---:|---:|---|
| `FVG|A@intraday` | 84 | 0,986 | -0,007 | bloque |
| `RANGE_SHADOW:RANGE|A@swing` | 31 | 0,348 | -0,484 | bloque |
| `FVG|B@intraday` | 57 | 0,995 | -0,003 | bloque |

Une famille n'est donc ni supprimee ni oubliee. Elle peut etre reparee et mesuree sous une nouvelle
version, mais sa version perdante ne pilote plus un ordre.

### Compilation, tests et deploiement

| Verification | Resultat |
|---|---|
| Compilation `EA_OMNI.mq5` | 0 erreur, 0 avertissement |
| Tests Orderflow apres enrichissement IA | 540 passes |
| Compilation Python TC/probe | valide |
| Syntaxe Bash des scripts deployes | valide |
| `git diff --check` | valide |
| `orderflow` | healthy |
| `omni-strategy` | healthy |
| MT5 apres redemarrage | actif, exports frais |
| `STRATEGY_HEALTH` | 27 symboles, `zone_live=1` |

Le source, le binaire EX5 et l'include deployes dans le conteneur MT5 correspondaient exactement
aux fichiers locaux au moment du deploiement.

### Risques restants et prochaine observation

1. La session TC doit etre reconnectee localement avant d'obtenir de nouveaux niveaux TC.
2. La couverture TC d'un instrument ne garantit pas qu'une analyse soit publiee a chaque instant.
3. Brent et gaz naturel ont encore zero resultat Shadow resolu; aucune rentabilite ne peut etre
   affirmee.
4. Les avis IA riches commencent seulement a etre calibres. Ils ne doivent pas declencher seuls
   un ordre.
5. Le cron IA toutes les trois heures utilisera le nouveau format uniquement pour les marches
   ouverts; la garde de marche evite les appels Forex inutiles pendant la fermeture.
6. Le budget journalier engage reste au-dessus de 2%; aucun nouvel ordre ne doit etre attendu avant
   retour sous la limite ou remise a zero de la nouvelle journee.

### Fichiers modifies pour ce lot

- `PATCH_PLAN.md`;
- `infra/vps/monitor.env.example`;
- `infra/vps/mt5-monitor/digest_shadow.sh`;
- `infra/vps/mt5-monitor/shadow_audit_report.sh`;
- `infra/vps/mt5-monitor/tv_ratings.sh`;
- `services/orderflow/orderflow/storage.py`;
- `services/orderflow/orderflow/strategy/ai.py`;
- `services/orderflow/orderflow/strategy/instruments.py`;
- `services/orderflow/orderflow/strategy/news.py`;
- `services/orderflow/orderflow/strategy/runner.py`;
- `services/orderflow/orderflow/strategy/synergy.py`;
- `services/orderflow/orderflow/strategy/zone_registry.py`;
- `services/orderflow/tests/test_ai_shadow.py`;
- `services/orderflow/tests/test_macro.py`;
- `services/orderflow/tests/test_news.py`;
- `services/orderflow/tests/test_registry.py`;
- `src/EA_OMNI.ex5`;
- `src/OmniZoneExec.mqh`;
- `tools/ai_pairs.sh`;
- `tools/mt5_symbol_probe.py`;
- `tools/mt5_symbol_probe.sh`;
- `tools/tc_fetch_pw.py`.

## CORRECTION DE `/sources` - 23/07/2026

Le tableau confondait une panne avec deux situations normales:

- `NO_COVERAGE` TC etait affiche comme source absente;
- une bougie sans nouvelle cotation etait affichee comme donnee cassee.

Le contrat et le bot distinguent maintenant:

- `OK`: flux frais;
- `STALE`: information externe reellement ancienne;
- `MISSING`: source reellement absente;
- `N/A`: source ne couvrant pas cet instrument;
- `WAITING`: attente de la prochaine cotation/bougie.

Etat live apres deploiement:

- flux centraux operationnels: **6/6**;
- TC: 16 analyses fraiches, 9 anciennes, 2 instruments non couverts;
- TradingView: 27/27 frais;
- macro, calendrier, DXY et IA: operationnels;
- Brent H1/M15: attente de cotation, pas une panne.

Une actualisation TC reussie signifie que la collecte fonctionne. Elle ne peut pas rendre recente
une analyse que Trading Central n'a pas republiee. Les neuf marques TC orange restent donc
volontairement visibles et ne sont pas des faux negatifs.

Validation:

- Orderflow: **541 tests passes**;
- `/sources`: **18 tests cibles passes**;
- rendu live: 2 183 caracteres, sous la limite Telegram;
- `orderflow`, `omni-strategy` et `omni-telegram-bot`: actifs apres deploiement.

Fichiers modifies pour ce correctif:

- `PATCH_PLAN.md`;
- `services/orderflow/orderflow/strategy/sources_index.py`;
- `services/orderflow/tests/test_sources_index.py`;
- `services/omni-telegram-bot/bot/sources_index.py`;
- `services/omni-telegram-bot/tests/test_sources_index.py`.

## TC, ORDRES EN ATTENTE ET MESURE LIVE PAR SESSION - 24/07/2026

### Rafraichissement Trading Central depuis Telegram

Le bouton Telegram fonctionnait jusqu'au drapeau, mais une garde locale pouvait ensuite annoncer
un succes sans lancer de collecte si le dernier fetch datait de moins de 50 minutes. Cette
incoherence est corrigee:

- une demande explicite Telegram lance maintenant `tc_fetch_task.cmd force`;
- le mode `force` contourne uniquement l'anti-doublon de collecte, jamais une garde de trading;
- le veilleur local controle le drapeau toutes les 2 minutes au lieu de 10;
- le message Telegram annonce correctement cette cadence.

Test de bout en bout: demande prise a `01:20` heure locale, collecte terminee a `01:24`,
`27/27` instruments traites, aucun echec. Le statut VPS est `complete=1`; `USOIL` et `XPTUSD`
restent marques `NO_COVERAGE`, ce qui est normal et neutre.

### Pourquoi exactement trois ordres LIMIT

Etat verifie:

| Ordre | Type | Entree | Stop Loss | Take Profit |
|---|---|---:|---:|---:|
| USDCHFm | BUY LIMIT | 0.81168 | 0.81020 | 0.81315 |
| BTCUSDm | BUY LIMIT | 63409.97 | 63114.24 | 63705.71 |
| XNGUSDm | SELL LIMIT | 2.9207 | 2.9448 | 2.8966 |

Il ne faut pas confondre `ordre STOP` et `Stop Loss`: les trois ordres ont bien un Stop Loss.
Ils sont de type LIMIT parce que le scenario A attend un retour du prix dans la zone. Le scenario B
de cassure produit des BUY STOP/SELL STOP, mais il est actuellement construit, persiste et mesure
en Shadow seulement (`strategy_scenario_b_enforce=false`).

Le nombre trois vient du plafond journalier engage:

- position FR40 ouverte: environ `0.70%`;
- trois ordres en attente: environ `1.28%`;
- total courant: environ `1.983%`;
- plafond: `2.00%`.

Un nouvel ordre ne dispose donc plus que d'environ `0.017%`, insuffisant pour un lot broker valide.
Le candidat USTEC avait une qualite `60/100`, mais demandait `0.70%` et a ete journalise
`BLOCK_DAILY_COMMITTED`. XNG demandait seulement `0.21%` avant arrondi broker et a pu tenir dans
le reliquat.

Limite restante identifiee: l'EA parcourt les symboles dans une liste fixe et remplit le budget
avec les candidats admissibles; il ne resout pas encore une optimisation globale qualite/risque
avant la pose. Ces trois ordres ne doivent donc pas etre presentes comme les trois meilleurs
scores absolus. Aucun ordre existant n'a ete annule ou remplace pendant ce diagnostic.

### Resultats reels mesures par session

La session du remplissage est maintenant derivee de `opened_at` pour chaque trade reel Zone.
L'historique existant est donc retroactivement exploitable. Deux vues PostgreSQL separent:

- resultat global par session;
- resultat par session + paire + moteur + famille + timeframe + scenario.

Premiers chiffres sur les 62 trades reels termines:

| Session de remplissage | Trades | Reussite | Somme R | PF | P&L |
|---|---:|---:|---:|---:|---:|
| Londres + New York | 12 | 58.3% | +2.048 R | 1.410 | +33.78 |
| New York | 13 | 53.8% | +1.073 R | 1.169 | +84.43 |
| Asie | 22 | 40.9% | -4.382 R | 0.671 | -207.09 |
| Londres | 15 | 33.3% | -5.037 R | 0.496 | -152.06 |

Ces chiffres sont descriptifs, pas encore une autorisation de doser les lots. L'echantillon est
petit et les paires/strategies ne sont pas reparties pareil entre les sessions. Une modulation ne
sera defendable qu'apres assez de cas dans le meme contexte exact et avec confirmation hors
echantillon. Pour l'instant, les lots et filtres live restent inchanges.

Le rapport Shadow HTML et `shadow_audit_report.sh` incluent maintenant ce tableau live. Les
services `orderflow`, `omni-strategy` et `omni-telegram-bot` sont actifs et sains apres deploiement.

### Fichiers modifies

- `PATCH_PLAN.md`;
- `tools/tc_fetch_task.cmd`;
- `tools/tc_watchdog.ps1`;
- `services/omni-telegram-bot/bot/sources_index.py`;
- `services/omni-telegram-bot/tests/test_sources_index.py`;
- `services/orderflow/orderflow/storage.py`;
- `infra/vps/mt5-monitor/shadow_audit_report.sh`;
- `infra/vps/mt5-monitor/digest_shadow.sh`.

## PLAFOND DE RISQUE ENGAGE A 7% - 24/07/2026

Decision utilisateur appliquee immediatement sur la demo:

- plafond de perte journaliere realisee/flottante conserve a `2%`;
- plafond cumule du risque aux stops, positions + ordres en attente, passe a `7%`;
- budget journalier engage passe egalement a `7%`;
- risque maximal de chaque ordre Zone conserve a `1%`;
- compte reel toujours bloque sur l'instance active (`AllowDemoOnly=true`);
- position ou ordre sans stop continue de bloquer toute nouvelle exposition.

L'ancien parametre `ZoneMaxDailyLossPct` melangeait perte journaliere et budget engage. Le nouveau
parametre explicite `ZoneMaxCommittedRiskPctV2` les separe. Son nom neuf garantit que le defaut
`7.0` est charge par le graphique existant, meme si MT5 avait memorise l'ancien input.

Profils:

- actif `EA_OMNI_VPS_FREQ_H1`: `7%`;
- `EA_OMNI_ALL`, `AUTO`, `XAU`: `7%`;
- `SAFE_DEMO` et `MICRO_DEMO`: `2%`;
- `USER_ACCEPTED_ADVANCED`: `15%`;
- `RESEARCH_AGGRESSIVE`: `20%`.

Compilation MetaEditor: `0 erreur, 0 avertissement`. Source, include et EX5 locaux/VPS ont des
SHA-256 identiques. Le conteneur MT5 a redemarre et le terminal est actif.

Verification runtime dans `ACCT.txt`:

`day_loss_cap=2.0000|day_committed_cap=7.0000|risk_cap=7.0000`

Etat apres activation:

- 1 position ouverte et 9 ordres en attente, tous avec stop;
- risque engage environ `5.998% / 7%`;
- budget journalier engage environ `6.002% / 7%`;
- aucune exposition non bornee;
- aucune alerte du moniteur.

Le budget libere a ete utilise automatiquement par des plans deja admissibles dans les feeds.
Le moteur n'a pas force le risque a 7%; il s'est arrete sous le plafond faute de candidat
supplementaire admissible dans le reliquat.

Fichiers modifies:

- `PATCH_PLAN.md`;
- `src/EA_OMNI.mq5`;
- `src/OmniZoneExec.mqh`;
- `src/EA_OMNI.ex5`;
- `infra/vps/mt5-monitor/account_guard.sh`;
- `infra/vps/monitor.env.example`;
- `tools/audit_omni_sets.py`;
- les huit profils `EA_OMNI*.set`.
