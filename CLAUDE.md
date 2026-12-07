# Trading Lab

Projet d'**apprentissage du trading algorithmique en Python**.

## Contexte
- L'utilisatrice est **débutante** en Python et en trading.
- Objectif : comprendre les concepts (données de marché, indicateurs, gestion du risque, backtests), pas gagner de l'argent.

## Règles importantes
- **Jamais d'argent réel.** Pas d'ordres réels, pas de clés de compte réel. Uniquement des données historiques, des simulations et du paper trading.
- Alpaca est utilisé **en mode PAPER uniquement** (`paper=True`, numéro de compte commençant par `PA`). Ne jamais passer d'ordre sans demande explicite.
- Les clés sont dans `.env` (exclu par `.gitignore`) : ne jamais afficher, lire à voix haute ni copier leurs valeurs.
- **Toujours expliquer le code simplement, en français** : commentaires clairs dans le code + explication courte après chaque modification (ce que fait le code, pourquoi, et les notions de trading utilisées).
- Préférer du code simple et lisible (fonctions courtes, noms de variables en français) plutôt que des astuces avancées.
- Éviter les accents dans les messages `print` si l'affichage console pose problème sous Windows.

## Stack
- Python 3.11 (Windows)
- `pandas` : manipulation des données (tableaux / séries temporelles)
- `yfinance` : téléchargement des cours (Yahoo Finance)
- `matplotlib` : graphiques

## Fichiers
- `trading.py` : bases de la gestion du risque (taille de position, take-profit, espérance, simulation de capital).
- `donnees.py` : téléchargement des cours journaliers BTC-USD depuis 2020, sauvegarde dans `btc.csv`, graphique avec moyennes mobiles 20 et 50 jours.
- `backtest.py` : backtest des croisements de moyennes mobiles (courtes 10/20/30 × longues 50/100/200) sur `btc.csv` (1000 $, frais 0,1 %, pas de short), comparé au buy & hold. Règle d'état : investie tant que MM courte > MM longue, en cash sinon (pas d'attente d'un croisement en début de période). Signal à la clôture, exécution à l'ouverture du lendemain (pas de biais d'anticipation). Contient les fonctions réutilisables (`backtest`, `buy_and_hold`, `statistiques`, `tester_toutes`, avec `debut`/`fin` optionnels).
- `backtest_rsi.py` : stratégie de retour à la moyenne RSI 14 jours (seuils bas 20-35 × hauts 60-80). Test hors échantillon direct (choix sur 2020-2023, application sur 2024 → aujourd'hui), comparée au buy & hold et à MM10/MM100.
- `multi_actifs.py` : MM10/MM100 et RSI 20/80 (réglages figés) sur BTC-USD, ETH-USD, SPY, AAPL, GLD depuis 2020, comparés au buy & hold, plus un total en portefeuille (1000 $ par actif). Calcule aussi rendement annuel, Sharpe annualisé (365 j cryptos et portefeuille total, 252 j autres actifs, taux sans risque 0) et Calmar. Les cours sont mis en cache dans `donnees_actifs/` (supprimer un CSV pour le retélécharger).
- `multi_actifs_2015.py` : MM10/MM100 vs buy & hold sur 25 actifs (indices, actions, obligations, matières premières, immobilier, cryptos) depuis 2015, bilan par famille et portefeuille total avec et sans cryptos. Cache dans `donnees_2015/`.
- `test_2000.py` : MM10/MM100 vs buy & hold sur SPY, QQQ, DIA, EWJ depuis 2000, portefeuille des 4 et découpage par sous-périodes (2000-02, 2003-07, 2008-09, 2010-19, 2020+). Cache dans `donnees_2000/`.
- `momentum.py` : dual momentum mensuel depuis 2004. Le dernier jour de bourse du mois, rendement 12 mois de SPY, EFA et SHY : le meilleur de SPY/EFA s'il bat SHY, sinon AGG, execution a l'ouverture du lendemain (1000 $, frais 0,1 %). Compare au buy & hold SPY et a un 60/40 SPY/AGG reequilibre chaque annee, sur la periode complete et par sous-periodes (2004-09, 2010-19, 2020+). Graphique dans `images/dual_momentum.png`. Cache dans `donnees_momentum/`.
- `alpaca_test.py` : connexion Alpaca PAPER en lecture seule (solde, pouvoir d'achat, positions, dernier prix SPY). Ne passe aucun ordre.
- `bot_spy.py` : bot quotidien MM10/MM100 (règle d'état) sur SPY, Alpaca PAPER. `--simulation` par défaut (aucun ordre), `--reel` passe l'ordre sur le compte paper. Ne décide que sur des journées terminées, ne passe aucun ordre en cas d'erreur, si un ordre SPY est déjà en attente, ou si le marché est ouvert au moment de l'ordre (vérifié avec `get_clock`, journal : « marche ouvert, ordre reporte »). Chaque exécution est notée dans `journal.csv`. Ne lancer `--reel` que si l'utilisatrice le demande.
- `lancer_bot.bat` : lance `bot_spy.py --reel` (paper) et ajoute la sortie à `bot_log.txt`. Appelé par la tâche planifiée Windows **`BotSPY_paper`**, **désactivée depuis le 24/11/2026** (remplacée par GitHub Actions). Réactiver : `Enable-ScheduledTask -TaskName "BotSPY_paper"` (seulement si le workflow GitHub est désactivé, sinon doublons).
- `.github/workflows/bot.yml` : lance `bot_spy.py --reel` (paper) sur GitHub Actions du lundi au vendredi à 21 h 30 UTC, plus un rattrapage à 02 h 17 UTC du mardi au samedi (+ bouton manuel `workflow_dispatch`), puis commit et pousse `journal.csv`. Dépôt **privé** `trading-lab`, clés dans les secrets du dépôt (`ALPACA_API_KEY`, `ALPACA_SECRET_KEY`). Faire `git pull` avant de travailler en local, car le workflow pousse le journal chaque soir.
- `requirements.txt` : bibliothèques et versions du projet.
- `hors_echantillon.py` : test hors échantillon. Choix de la meilleure combinaison sur 2020-2023, puis application sans modification sur 2024 → aujourd'hui, comparée au buy & hold.

## Lancer un script
```
python donnees.py
```
