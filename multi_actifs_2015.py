import pandas as pd
import matplotlib.pyplot as plt

# On reutilise tout ce qui existe deja, SANS changer les reglages de la strategie
from backtest import backtest, buy_and_hold, statistiques, CAPITAL_DEPART
from multi_actifs import charger, ratios

# ---------- 1. Parametres ----------

# 25 actifs, ranges par famille, pour couvrir des marches tres differents
ACTIFS = {
    "Actions US (indices)":  ["SPY", "QQQ", "IWM", "DIA"],
    "Actions hors US":       ["EFA", "EEM", "EWJ", "VGK"],
    "Actions individuelles": ["AAPL", "MSFT", "AMZN", "JPM", "XOM", "JNJ", "KO"],
    "Obligations":           ["TLT", "IEF", "LQD"],
    "Matieres premieres":    ["GLD", "SLV", "USO", "DBC"],
    "Immobilier":            ["VNQ"],
    "Cryptos":               ["BTC-USD", "ETH-USD"],
}
# SPY = S&P 500, QQQ = Nasdaq 100, IWM = petites entreprises US, DIA = Dow Jones
# EFA = pays developpes hors US, EEM = pays emergents, EWJ = Japon, VGK = Europe
# TLT = obligations d'Etat US 20 ans+, IEF = 7-10 ans, LQD = obligations d'entreprises
# GLD = or, SLV = argent, USO = petrole, DBC = panier de matieres premieres
# VNQ = immobilier cote (REIT)

DEBUT = "2015-01-01"
DEBUT_TELECHARGEMENT = "2014-06-01"   # ~7 mois en plus pour que la MM100 soit prete en 2015
DOSSIER = "donnees_2015"
COURT, LONG = 10, 100


# ---------- 2. Backtest de chaque actif ----------

lignes = []
courbes_mm = {}
courbes_bh = {}

for famille, symboles in ACTIFS.items():
    for symbole in symboles:
        donnees = charger(symbole, DEBUT_TELECHARGEMENT, DOSSIER)
        jours_par_an = 365 if symbole.endswith("-USD") else 252

        # Certains actifs n'existent pas depuis 2015 (ETH-USD : fin 2017 sur Yahoo).
        # On commence alors au 100e jour de cotation, quand la MM100 est calculable,
        # pour que la strategie et le buy & hold demarrent le MEME jour.
        debut_actif = max(pd.Timestamp(DEBUT), donnees.index[LONG - 1])

        capital_mm, trades_mm = backtest(donnees, COURT, LONG, debut_actif)
        capital_bh, trades_bh = buy_and_hold(donnees, debut_actif)
        courbes_mm[symbole] = capital_mm
        courbes_bh[symbole] = capital_bh

        for nom, capital, trades in [("MM10/MM100", capital_mm, trades_mm),
                                     ("Buy & hold", capital_bh, trades_bh)]:
            stats = statistiques(nom, capital, trades)
            stats.update(ratios(capital, jours_par_an))
            stats.update({"Famille": famille, "Actif": symbole, "Debut": debut_actif.date()})
            lignes.append(stats)

resultats = pd.DataFrame(lignes)


# ---------- 3. Tableau : strategie vs buy & hold, cote a cote ----------

mm = resultats[resultats["Strategie"] == "MM10/MM100"].set_index("Actif")
bh = resultats[resultats["Strategie"] == "Buy & hold"].set_index("Actif")

comparaison = pd.DataFrame({
    "Famille": mm["Famille"],
    "Debut": mm["Debut"],
    "Rdt/an MM": mm["Rdt annuel (%)"],
    "Rdt/an B&H": bh["Rdt annuel (%)"],
    "DD MM": mm["Drawdown max (%)"],
    "DD B&H": bh["Drawdown max (%)"],
    "Sharpe MM": mm["Sharpe"],
    "Sharpe B&H": bh["Sharpe"],
    "Calmar MM": mm["Calmar"],
    "Calmar B&H": bh["Calmar"],
    "Trades": mm["Trades"],
    "Gagn. %": mm["Gagnants (%)"],
})
comparaison["Ecart Sharpe"] = (comparaison["Sharpe MM"] - comparaison["Sharpe B&H"]).round(2)

print(f"MM{COURT}/MM{LONG} vs buy & hold depuis {DEBUT} - {len(comparaison)} actifs")
print("Regle d'etat, signal a la cloture, execution a l'ouverture J+1, frais 0,1 %\n")
print(comparaison.to_string())


# ---------- 4. Bilan : combien de fois la strategie fait mieux ? ----------

n = len(comparaison)
print("\n" + "=" * 70)
print(f"BILAN SUR {n} ACTIFS : la strategie fait mieux que le buy & hold sur...")
print("=" * 70)
print(f"  Rendement annuel : {(comparaison['Rdt/an MM'] > comparaison['Rdt/an B&H']).sum():>2} / {n}")
print(f"  Drawdown max     : {(comparaison['DD MM'] > comparaison['DD B&H']).sum():>2} / {n}  (plus petite chute)")
print(f"  Sharpe           : {(comparaison['Sharpe MM'] > comparaison['Sharpe B&H']).sum():>2} / {n}")
print(f"  Calmar           : {(comparaison['Calmar MM'] > comparaison['Calmar B&H']).sum():>2} / {n}")
print(f"\n  Ecart de Sharpe moyen (MM - B&H)  : {comparaison['Ecart Sharpe'].mean():+.2f}")
print(f"  Ecart de Sharpe median            : {comparaison['Ecart Sharpe'].median():+.2f}")

# Par famille d'actifs
print("\nPar famille (moyennes) :")
par_famille = comparaison.groupby("Famille", sort=False).agg(
    Actifs=("Trades", "size"),
    **{"Rdt/an MM": ("Rdt/an MM", "mean"), "Rdt/an B&H": ("Rdt/an B&H", "mean"),
       "DD MM": ("DD MM", "mean"), "DD B&H": ("DD B&H", "mean"),
       "Ecart Sharpe": ("Ecart Sharpe", "mean")}
).round(2)
print(par_famille.to_string())


# ---------- 5. Portefeuille total : 1000 $ sur chaque actif ----------
# ETH n'existe pas en 2015 : son argent est ajoute au portefeuille seulement a son debut,
# ce qui fausserait le rendement total. On le met donc de cote pour ce total.

complets = [s for s in comparaison.index if comparaison.loc[s, "Debut"] == pd.Timestamp(DEBUT).date()]
exclus = [s for s in comparaison.index if s not in complets]
# Le BTC a ete multiplie par ~200 depuis 2015 : dans un total "1000 $ par actif",
# il finit par peser presque tout le portefeuille. On fait donc aussi un total SANS cryptos.
sans_cryptos = [s for s in complets if not s.endswith("-USD")]


def portefeuille(symboles, titre):
    capital_initial = len(symboles) * CAPITAL_DEPART
    print("\n" + "=" * 70)
    print(f"{titre} : {len(symboles)} actifs x {CAPITAL_DEPART} $ = {capital_initial} $")
    print("=" * 70)
    print("Actifs inclus :", ", ".join(symboles))
    print("Actifs exclus :", ", ".join(s for s in comparaison.index if s not in symboles) or "aucun")
    totaux = {}
    lignes_total = []
    for nom, courbes in [("MM10/MM100", courbes_mm), ("Buy & hold", courbes_bh)]:
        total = pd.DataFrame({s: courbes[s] for s in symboles}).ffill().dropna().sum(axis=1)
        totaux[nom] = total
        ligne = {
            "Strategie": nom,
            "Capital final ($)": round(total.iloc[-1]),
            "Rendement (%)": round((total.iloc[-1] / capital_initial - 1) * 100),
            "Drawdown max (%)": round((total / total.cummax() - 1).min() * 100, 1),
        }
        # Avec des cryptos : une valeur tous les jours (365). Sans : jours de bourse (252).
        jours = 365 if any(s.endswith("-USD") for s in symboles) else 252
        ligne.update(ratios(total, jours, capital_initial))
        lignes_total.append(ligne)
    print(pd.DataFrame(lignes_total).set_index("Strategie").to_string())
    return totaux, capital_initial


print(f"\n{len(comparaison)} actifs testes au total. "
      f"Sans historique complet depuis {DEBUT} (exclus des totaux) : {', '.join(exclus) or 'aucun'}")
portefeuille(complets, "PORTEFEUILLE TOTAL AVEC BTC")
totaux, capital_initial = portefeuille(sans_cryptos, "PORTEFEUILLE TOTAL SANS CRYPTOS")


# ---------- 6. Graphiques ----------

# Les DEUX graphiques utilisent exactement la meme liste : les actifs sans cryptos.
actifs_graphique = sans_cryptos
print(f"\nGraphiques ({len(actifs_graphique)} actifs) : {', '.join(actifs_graphique)}")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

# A gauche : portefeuille total
ax1.plot(totaux["MM10/MM100"].index, totaux["MM10/MM100"], label="MM10/MM100", color="blue")
ax1.plot(totaux["Buy & hold"].index, totaux["Buy & hold"], label="Buy & hold", color="black")
ax1.axhline(capital_initial, color="gray", linestyle="--")
ax1.set_yscale("log")
ax1.set_title(f"Portefeuille de {len(actifs_graphique)} actifs (sans cryptos) depuis 2015")
ax1.set_ylabel("Capital ($, echelle log)")
ax1.legend()
ax1.grid(alpha=0.3)

# A droite : ecart de Sharpe par actif (vert = la strategie fait mieux)
ecarts = comparaison.loc[actifs_graphique, "Ecart Sharpe"].sort_values()
couleurs = ["green" if e > 0 else "red" for e in ecarts]
ax2.barh(ecarts.index, ecarts, color=couleurs)
ax2.axvline(0, color="black", linewidth=0.8)
ax2.set_title(f"Sharpe MM10/MM100 moins Sharpe buy & hold ({len(ecarts)} actifs, sans cryptos)")
ax2.set_xlabel("Ecart de Sharpe (> 0 : la strategie fait mieux)")
ax2.grid(alpha=0.3, axis="x")

plt.tight_layout()
plt.show()
