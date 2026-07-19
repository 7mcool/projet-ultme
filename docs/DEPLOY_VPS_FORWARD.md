# DEPLOY_VPS_FORWARD.md — Forward-test démo CHoCH H4 sur VPS (24/7)

But : faire tourner le forward-test démo **en continu** sur le VPS (MT5 sous Wine + KasmVNC), au lieu du PC
local. **100 % démo**, garde-fou `AllowDemoOnly=true` intact, aucun ordre réel possible (l'EA refuse si
`ACCOUNT_TRADE_MODE_REAL`). Le VPS n'est qu'un hébergeur d'observation, PAS un passage en réel/production.

## Infra (constatée)
- VPS Ubuntu 24.04 `srv1769401` (`187.127.235.148`), accès SSH par clé dédiée `~/.ssh/id_ed25519_vps`
  (alias `vps-mt5`). Conteneur Docker `metatrader-5-8haa-mt5-1` (image `gmag11/metatrader5_vnc`).
- MT5 **portable**, build **5836**, données dans le volume `metatrader-5-8haa_mt5-config` → `/config/.wine/...`.
- GUI via **KasmVNC** : `https://metatrader-5-8haa.srv1769401.hstgr.cloud` (login `admin` / `ADMIN_PASSWORD`).
- Pas de bridge Python (port 8001 fermé) → pilotage = GUI KasmVNC ; le reste se fait par SSH/Docker.

## Compte de test
- **Zero** #81676582, serveur **Exness-MT5Trial10**, levier 1:500, capital 1000 USD (DÉMO).
- Particularité Zero : **spread ~0.0 pip** sur majeures + **commission variable**. La validation backtest a été
  costée avec commission Raw 3.5 $/lot/sens → modèle proche. **Vérifier la commission réelle/lot** en live.

## Déjà fait (headless, par SSH)
1. `EA_CHOCH_H4.mq5` copié dans `MQL5/Experts/`.
2. Presets copiés dans `MQL5/Presets/` : `EA_CHOCH_H4_validated.set` (OB off) et `EA_CHOCH_H4_OB.set`.
3. Compilé sur le VPS via MetaEditor headless → **`EA_CHOCH_H4.ex5`, 0 errors / 0 warnings** (build 5836).
   Commande qui marche (chemin RELATIF + `cd`) :
   ```
   docker exec -u abc -e WINEPREFIX=/config/.wine -e DISPLAY=:1 metatrader-5-8haa-mt5-1 \
     bash -c 'cd "/config/.wine/drive_c/Program Files/MetaTrader 5" && \
              wine MetaEditor64.exe /compile:"MQL5\Experts\EA_CHOCH_H4.mq5" /log'
   ```

## DÉPLOYÉ ET ARMÉ (2026-06-20, confirmé par logs)
EA actif sur **EURUSDz H4** et **USDJPYz H4**, compte démo `81676582 / Exness-MT5Trial10`, balance 1000,
`mode=DEMO -> ORDRES AUTORISES`, Algo Trading global ON. Le forward-test tourne 24/7.

### Faits confirmés en live (à connaître)
- **Symboles Zero = suffixe `z`** : EURUSD**z**, USDJPY**z** (PAS `m`, PAS sans suffixe). Le compte Zero a 311 symboles.
- ⚠️ **Changer de compte dans MT5 désactive l'Algo Trading global** (`automated trading is disabled because
  the account has been changed`) → il faut **recliquer le bouton Algo Trading** après tout changement de compte.
- Au moment précis du switch de compte, l'EA a lu un état transitoire `mode=REAL bal=0 -> BLOQUE` : c'est le
  garde-fou qui fait son travail (blocage dans le doute), puis l'état se stabilise en `DEMO bal=1000`.
- Éviter les serveurs `Exness-MT5RealXX` (réels, refusent ce compte démo : « no demo/preliminary groups »).

### Procédure GUI (rappel, si re-déploiement)
1. KasmVNC (`admin` / mot de passe conteneur). 2. Fichier → Se connecter : `81676582` / mdp / **Exness-MT5Trial10**.
3. Ouvrir **EURUSDz** et **USDJPYz** en H4. 4. Glisser EA_CHOCH_H4 → preset `EA_CHOCH_H4_validated.set` →
   *Autoriser trading algo*. 5. **Bouton Algo Trading global ON** (😀 sur chaque graphe).
(Option qualité EURUSD : 2ᵉ instance EURUSDz avec `EA_CHOCH_H4_OB.set`, MagicNumber différent.)

## Vérification (par SSH, après attache)
- Journal écrit dans le dossier Common :
  `/config/.wine/drive_c/users/abc/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EA_CHOCH_H4_Journal.csv`.
- Confirmer la démo : chercher la ligne `CHOCH|ACCOUNT|... mode=DEMO -> ORDRES AUTORISES` dans le journal Experts.
- Stats live : `bash tools/forward_demo_stats_vps.sh` (tire le journal du conteneur, parse win%/PF/spread/sessions).

## Sécurité (rappel)
Démo only. `AllowDemoOnly=true` jamais retiré. Aucun `OrderSend` réel. Une position, max 3/jour, pas de
martingale/grid. Aucun passage réel avant verdict démo (cf `CLAUDE.md`, `docs/CLAUDE_SAFE_FINAL.md`).
