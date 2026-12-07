# Trading Lab — backtests de stratégies et bot de paper trading automatisé

Projet Python qui **évalue de façon rigoureuse une stratégie de croisement de moyennes mobiles** (MM10/MM100) et la fait tourner chaque jour, **en argent fictif**, via un bot automatisé sur GitHub Actions.
Compétences démontrées : analyse de séries temporelles avec pandas, méthodologie de backtest (biais d'anticipation, test hors échantillon, robustesse multi-actifs), indicateurs de risque (drawdown, Sharpe, Calmar), intégration d'une API de courtage et automatisation CI/CD avec gestion des secrets.
Conclusion principale, sans enjoliver : **la stratégie réduit fortement les chutes, mais ne bat pas le buy & hold en rendement**.

> Projet d'apprentissage. Aucun argent réel n'est utilisé : uniquement des données historiques et un compte Alpaca **paper** (simulé).

---

## 1. Méthode

### Stratégie testée
- **Croisement de moyennes mobiles** : investi tant que la moyenne mobile courte (ex. 10 jours) est au-dessus de la longue (ex. 100 jours), en cash sinon. Pas de vente à découvert.
- 9 combinaisons testées (courtes 10/20/30 × longues 50/100/200), plus une stratégie de **retour à la moyenne RSI 14 jours** (seuils 20-35 / 60-80) à titre de comparaison.
- Hypothèses réalistes : **frais de 0,1 % par ordre**, capital de départ fictif de 1 000 $ par actif.
- Référence systématique : le **buy & hold** (acheter au début, ne plus toucher).

### Correction du biais d'anticipation
Un backtest naïf achète au cours de clôture du jour même qui a produit le signal. Or, ce cours n'est connu qu'une fois la séance terminée : en réalité, il est trop tard pour acheter à ce prix. Ici :
- le signal est calculé sur la **clôture du jour J** ;
- l'ordre est exécuté à **l'ouverture du jour J+1**.

Le bot réel applique la même règle : il ignore la bougie du jour tant que la Bourse n'est pas fermée.

### Test hors échantillon
Pour éviter de « choisir après coup » le meilleur réglage :
1. sélection de la meilleure combinaison sur **2020-2023** (période d'entraînement, BTC-USD) ;
2. application **sans aucune modification** sur **2024 → novembre 2026** (période de test).

### Tests de robustesse
- **25 actifs depuis 2015** : indices US, actions hors US, actions individuelles, obligations, matières premières, immobilier, cryptos. Bilan par famille et portefeuille global (avec et sans cryptos).
- **4 ETF depuis 2000** (SPY, QQQ, DIA, EWJ), découpés en sous-périodes : bulle internet 2000-02, reprise 2003-07, crise 2008-09, hausse 2010-19, période récente 2020+.

### Indicateurs utilisés
Rendement total et annualisé, **drawdown maximal** (pire chute depuis un sommet), **ratio de Sharpe** annualisé (252 jours pour les actions, 365 pour les cryptos, taux sans risque 0), **ratio de Calmar** (rendement annuel / drawdown max), nombre de trades et taux de trades gagnants.

---

## 2. Résultats clés

Stratégie MM10/MM100 comparée au buy & hold, frais inclus. Données arrêtées au 19/11/2026.

| Test | Période | Rendement stratégie | Rendement buy & hold | Chute max stratégie | Chute max buy & hold | Sharpe stratégie | Sharpe buy & hold |
|---|---|---:|---:|---:|---:|---:|---:|
| BTC-USD, entraînement (réglage choisi ici) | 2020-2023 | +719 % | +487 % | −41 % | −77 % | – | – |
| BTC-USD, **hors échantillon** | 2024 → 2026 | +27 % | **+51 %** | −41 % | −53 % | – | – |
| Portefeuille 23 actifs **sans cryptos** | 2015 → 2026 | 5,6 %/an | **13,1 %/an** | **−14 %** | −26 % | 0,67 | **0,86** |
| Portefeuille 24 actifs avec Bitcoin | 2015 → 2026 | 23,8 %/an | 23,4 %/an | **−40 %** | −65 % | **0,86** | 0,76 |
| Portefeuille SPY, QQQ, DIA, EWJ | 2000 → 2026 | 5,6 %/an | **7,1 %/an** | **−34 %** | −55 % | **0,53** | 0,46 |
| Même portefeuille, crise 2008-2009 | 2008-2009 | **+10,6 %/an** | −9,5 %/an | **−11 %** | −50 % | **0,86** | −0,10 |

**Sur les 25 actifs pris un par un**, la stratégie fait mieux que le buy & hold :
- en rendement annuel : **5 / 25** ;
- en chute maximale (plus petite chute) : **22 / 25** ;
- en ratio de Sharpe : **4 / 25**.

**Le réglage « optimal » ne tient pas dans le temps.** MM10/MM100, 1re combinaison sur 9 en entraînement, ne termine que **6e sur 9** en test. La corrélation entre les deux classements est même négative (Spearman −0,37) : c'est un cas typique de **sur-optimisation**.

### Conclusion
- **Ce qui fonctionne** : la stratégie **réduit nettement les chutes**. Elle sort du marché pendant les krachs longs (2000-2002, 2008-2009) et protège le capital.
- **Ce qui ne fonctionne pas** : elle **ne bat pas le buy & hold** en rendement. Pendant les marchés haussiers, elle rate une partie de la hausse et paie des faux signaux, tant en rendement brut qu'en rendement ajusté du risque (Sharpe), sur la grande majorité des actifs.
- L'avantage apparent du portefeuille « avec Bitcoin » vient d'**un seul actif** extrêmement volatil. Sans les cryptos, le buy & hold l'emporte nettement.
- Ce projet ne prétend donc pas avoir trouvé une stratégie gagnante. Il montre **comment vérifier honnêtement** si une stratégie l'est.

![Portefeuille de 23 actifs depuis 2015 et écart de Sharpe par actif](images/portefeuille_25_actifs_2015.png)
*À gauche : capital du portefeuille de 23 actifs (sans cryptos), stratégie en bleu, buy & hold en noir. À droite : écart de Sharpe par actif (vert = la stratégie fait mieux).*

![MM10/MM100 contre buy & hold depuis 2000 sur SPY, QQQ, DIA, EWJ](images/test_depuis_2000.png)
*Depuis 2000 : la stratégie (bleu) évite les krachs (zones grises) mais prend du retard pendant les longues phases de hausse.*

### Deuxième stratégie : dual momentum mensuel (2004 → 2026)

Règle : le dernier jour de bourse de chaque mois, on compare le rendement sur 12 mois de SPY (actions US), EFA (actions hors US) et SHY (quasi-cash). On investit tout dans le meilleur de SPY/EFA s'il fait mieux que SHY, sinon dans AGG (obligations). L'ordre est exécuté à l'ouverture du lendemain, avec des frais de 0,1 % par ordre. Comparaison avec le buy & hold SPY et un portefeuille 60 % SPY / 40 % AGG rééquilibré chaque année (`momentum.py`, données arrêtées au 04/12/2026).

| Période | Rdt/an dual momentum | Rdt/an B&H SPY | Rdt/an 60/40 | Chute max dual momentum | Chute max B&H SPY | Chute max 60/40 | Sharpe dual momentum | Sharpe B&H SPY | Sharpe 60/40 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2004-2009 | **11,8 %** | 2,0 % | 3,7 % | **−23 %** | −55 % | −34 % | **0,86** | 0,20 | 0,36 |
| 2010-2019 | 4,9 % | **13,3 %** | 9,6 % | −22 % | −19 % | **−12 %** | 0,40 | 0,92 | **1,11** |
| 2020 → 2026 | 6,9 % | **14,0 %** | 8,7 % | −34 % | −34 % | **−21 %** | 0,45 | **0,75** | 0,73 |
| **2004 → 2026** | 7,4 % | **10,5 %** | 7,8 % | −35 % | −55 % | **−34 %** | 0,53 | 0,63 | **0,75** |

**Conclusion : le simple 60/40 fait mieux.** Le dual momentum brille en 2004-2009, quand il évite la crise de 2008 en passant en obligations. En revanche, il est battu dans les deux sous-périodes suivantes. Sur l'ensemble de la période, le 60/40 obtient un rendement proche, une chute maximale équivalente et un meilleur Sharpe, sans aucune règle de décision. L'avantage du dual momentum dépend donc d'une seule période. Depuis 2010, ses changements fréquents (43 au total) lui font acheter et vendre trop tard, et son signal mensuel est trop lent pour éviter un krach rapide comme celui du Covid en 2020.

![Dual momentum contre buy & hold SPY et 60/40 depuis 2004](images/dual_momentum.png)
*En haut : capital des trois stratégies (échelle log). En bas : actif détenu par le dual momentum (SPY, EFA ou AGG).*

---

## 3. Architecture du bot de paper trading

`bot_spy.py` applique la règle MM10/MM100 à l'ETF SPY, une fois par jour ouvré, sur un compte Alpaca **paper** (argent fictif).

```mermaid
flowchart LR
    A[GitHub Actions<br/>lun-ven 21h30 UTC<br/>ou lancement manuel] --> B[Données<br/>cours SPY journaliers<br/>Yahoo Finance]
    B --> C[Signal<br/>MM10 vs MM100<br/>journées terminées uniquement]
    C --> D[Décision<br/>position cible vs position actuelle]
    D --> E[Ordre au marché<br/>Alpaca PAPER]
    D --> F[journal.csv]
    E --> F
    F --> G[Commit automatique<br/>dans le dépôt]
```

1. **Données** : téléchargement d'un an de cours journaliers SPY. La bougie du jour est écartée si la Bourse n'est pas encore fermée (heure officielle de New York fournie par l'API Alpaca). Les données trop anciennes sont refusées.
2. **Signal** : calcul de MM10 et MM100 ; cible = « investi » si MM10 > MM100, « cash » sinon.
3. **Ordre** : un ordre au marché n'est envoyé que si la position réelle diffère de la cible.
4. **Journal** : chaque exécution ajoute une ligne à `journal.csv` (date, cours, moyennes, décision, ordre). Le workflow la commit ensuite dans le dépôt, ce qui donne un historique complet et auditable.

### Sécurités
- **Paper uniquement** : `paper=True` dans le code, et le bot vérifie que le numéro de compte commence par `PA` (compte simulé) avant toute action.
- **Mode simulation par défaut** : sans l'option `--reel`, le bot affiche sa décision sans passer d'ordre.
- **Aucun ordre en cas de doute** : toute erreur (connexion, données manquantes, ordre refusé) est journalisée. Le bot se termine alors avec un code d'erreur, GitHub marque l'exécution en échec et envoie une notification.
- **Pas de doublon** : pas de nouvel ordre si un ordre SPY est déjà en attente, et jamais deux exécutions simultanées (`concurrency` dans le workflow).
- **Secrets** : les clés API sont stockées dans les **secrets chiffrés du dépôt GitHub** et injectées comme variables d'environnement au moment de l'exécution. En local, elles sont lues depuis un fichier `.env` exclu de git. Aucune clé n'apparaît dans le code ni dans l'historique.

---

## 4. Stack technique

| Outil | Usage |
|---|---|
| Python 3.11 | langage |
| pandas | séries temporelles, moyennes mobiles, calcul des statistiques |
| yfinance | cours historiques (Yahoo Finance) |
| matplotlib | graphiques |
| alpaca-py | API de courtage Alpaca (compte paper) |
| python-dotenv | chargement des clés en local |
| GitHub Actions | exécution planifiée du bot, commit automatique du journal |

### Organisation des fichiers

| Fichier | Rôle |
|---|---|
| `trading.py` | bases de la gestion du risque : taille de position, take-profit, espérance, simulation de capital |
| `donnees.py` | téléchargement des cours BTC-USD et graphique des moyennes mobiles |
| `backtest.py` | moteur de backtest réutilisable : 9 croisements de moyennes mobiles vs buy & hold |
| `backtest_rsi.py` | stratégie RSI 14 jours avec test hors échantillon |
| `hors_echantillon.py` | choix du réglage sur 2020-2023, application sur 2024 → aujourd'hui |
| `multi_actifs.py` | 5 actifs depuis 2020, Sharpe et Calmar |
| `multi_actifs_2015.py` | 25 actifs depuis 2015, bilan par famille et portefeuille global |
| `test_2000.py` | 4 ETF depuis 2000, découpage en sous-périodes de marché |
| `momentum.py` | dual momentum mensuel (SPY / EFA / SHY → AGG) depuis 2004, comparé au buy & hold et au 60/40 |
| `bot_spy.py` | bot quotidien MM10/MM100 sur SPY (Alpaca paper) |
| `.github/workflows/bot.yml` | planification du bot sur GitHub Actions |

### Lancer le projet

```bash
git clone <url-du-depot>
cd trading-lab
pip install -r requirements.txt

# Backtests (les cours sont téléchargés puis mis en cache automatiquement)
python donnees.py            # télécharge btc.csv et affiche les moyennes mobiles
python backtest.py           # 9 combinaisons de moyennes mobiles sur BTC-USD
python hors_echantillon.py   # test hors échantillon
python multi_actifs_2015.py  # 25 actifs depuis 2015
python test_2000.py          # 4 ETF depuis 2000
python momentum.py           # dual momentum depuis 2004

# Bot (nécessite un compte Alpaca paper et ses clés dans un fichier .env local)
python bot_spy.py            # simulation : affiche la décision, aucun ordre
```

Pour l'automatisation : ajouter les clés paper comme secrets du dépôt (`gh secret set -f .env`). Le workflow `bot.yml` se lance alors chaque soir de semaine, ou à la main depuis l'onglet **Actions**.

---

## 5. Ce que j'ai appris

- **Un bon backtest est plus difficile qu'il n'y paraît.** Un simple décalage d'un jour entre signal et exécution change les résultats. Le biais d'anticipation est facile à introduire sans s'en rendre compte.
- **Le meilleur réglage du passé n'est pas celui de demain.** Le test hors échantillon a montré que la combinaison n° 1 retombait au milieu du classement : optimiser sur l'historique produit surtout du sur-ajustement.
- **Tester large avant de conclure.** Un résultat brillant sur le Bitcoin disparaît sur 25 actifs. Seule la réduction des chutes se retrouve de façon constante.
- **Le rendement seul ne suffit pas.** Drawdown, Sharpe et Calmar racontent une autre histoire : une stratégie peut perdre en rendement tout en étant beaucoup moins douloureuse à détenir.
- **Le buy & hold est une référence exigeante**, surtout sur les marchés actions des quinze dernières années.
- **Passer du backtest à l'exécution** demande de gérer ce que le backtest ignore : bougie du jour non terminée, ordres en attente, erreurs réseau, fuseaux horaires, journalisation.
- **Automatiser proprement** : GitHub Actions, secrets chiffrés, `.gitignore`, codes de sortie pour signaler une erreur, historique versionné des décisions du bot.
