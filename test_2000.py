import pandas as pd
import matplotlib.pyplot as plt

# On reutilise tout ce qui existe deja, SANS changer les reglages de la strategie
from backtest import backtest, buy_and_hold, statistiques, CAPITAL_DEPART
from multi_actifs import charger, ratios

# ---------- 1. Parametres ----------

ACTIFS = ["SPY", "QQQ", "DIA", "EWJ"]
# SPY = S&P 500, QQQ = Nasdaq 100, DIA = Dow Jones, EWJ = Japon

DEBUT = "2000-01-01"
DEBUT_TELECHARGEMENT = "1999-01-01"   # 1 an en plus pour que la MM100 soit prete en 2000
DOSSIER = "donnees_2000"
COURT, LONG = 10, 100
JOURS_PAR_AN = 252   # que des actifs de bourse

# Sous-periodes pour voir comment la strategie se comporte selon le "climat" du marche.
# On relance le backtest a zero (1000 $) au debut de chaque sous-periode.
SOUS_PERIODES = [
    ("2000-2002 bulle internet", "2000-01-01", "2002-12-31"),
    ("2003-2007 reprise",        "2003-01-01", "2007-12-31"),
    ("2008-2009 crise",          "2008-01-01", "2009-12-31"),
    ("2010-2019 hausse",         "2010-01-01", "2019-12-31"),
    ("2020-2026 recent",         "2020-01-01", None),
]


def mesurer(nom, capital, trades):
    """Statistiques + ratios dans un seul dictionnaire."""
    stats = statistiques(nom, capital, trades)
    stats.update(ratios(capital, JOURS_PAR_AN))
    return stats


# ---------- 2. Periode complete : 2000 -> aujourd'hui ----------

donnees_par_actif = {s: charger(s, DEBUT_TELECHARGEMENT, DOSSIER) for s in ACTIFS}

lignes = []
courbes = {}
for symbole, donnees in donnees_par_actif.items():
    cap_mm, tr_mm = backtest(donnees, COURT, LONG, DEBUT)
    cap_bh, tr_bh = buy_and_hold(donnees, DEBUT)
    courbes[symbole] = {"MM10/MM100": cap_mm, "Buy & hold": cap_bh}
    for nom, cap, tr in [("MM10/MM100", cap_mm, tr_mm), ("Buy & hold", cap_bh, tr_bh)]:
        ligne = mesurer(nom, cap, tr)
        ligne["Actif"] = symbole
        lignes.append(ligne)

COLONNES = ["Capital final ($)", "Rendement (%)", "Rdt annuel (%)", "Drawdown max (%)",
            "Sharpe", "Calmar", "Trades", "Gagnants (%)"]
tableau = pd.DataFrame(lignes).set_index(["Actif", "Strategie"])[COLONNES]

premier_jour = min(c["Buy & hold"].index[0] for c in courbes.values()).date()
dernier_jour = max(c["Buy & hold"].index[-1] for c in courbes.values()).date()
print(f"MM{COURT}/MM{LONG} vs buy & hold, {premier_jour} -> {dernier_jour}")
print("Regle d'etat, signal a la cloture, execution a l'ouverture J+1, frais 0,1 %\n")
print("=" * 105)
print("PERIODE COMPLETE PAR ACTIF")
print("=" * 105)
print(tableau.to_string())


# ---------- 3. Portefeuille : 1000 $ sur chacun des 4 actifs ----------

print("\n" + "=" * 105)
print(f"PORTEFEUILLE : {len(ACTIFS)} actifs x {CAPITAL_DEPART} $ ({', '.join(ACTIFS)})")
print("=" * 105)
capital_initial = len(ACTIFS) * CAPITAL_DEPART
lignes_total = []
totaux = {}
for nom in ["MM10/MM100", "Buy & hold"]:
    total = pd.DataFrame({s: courbes[s][nom] for s in ACTIFS}).ffill().dropna().sum(axis=1)
    totaux[nom] = total
    ligne = {"Strategie": nom,
             "Capital final ($)": round(total.iloc[-1]),
             "Rendement (%)": round((total.iloc[-1] / capital_initial - 1) * 100),
             "Drawdown max (%)": round((total / total.cummax() - 1).min() * 100, 1)}
    ligne.update(ratios(total, JOURS_PAR_AN, capital_initial))
    lignes_total.append(ligne)
print(pd.DataFrame(lignes_total).set_index("Strategie").to_string())


# ---------- 4. Par sous-periode ----------

print("\n" + "=" * 105)
print("PAR SOUS-PERIODE (backtest relance a 1000 $ au debut de chaque periode)")
print("=" * 105)

lignes_periodes = []
for titre, debut, fin in SOUS_PERIODES:
    for symbole, donnees in donnees_par_actif.items():
        cap_mm, tr_mm = backtest(donnees, COURT, LONG, debut, fin)
        cap_bh, tr_bh = buy_and_hold(donnees, debut, fin)
        mm = mesurer("MM", cap_mm, tr_mm)
        bh = mesurer("BH", cap_bh, tr_bh)
        lignes_periodes.append({
            "Periode": titre, "Actif": symbole,
            "Rdt/an MM": mm["Rdt annuel (%)"], "Rdt/an B&H": bh["Rdt annuel (%)"],
            "DD MM": mm["Drawdown max (%)"], "DD B&H": bh["Drawdown max (%)"],
            "Sharpe MM": mm["Sharpe"], "Sharpe B&H": bh["Sharpe"],
            "Trades": mm["Trades"],
        })

periodes = pd.DataFrame(lignes_periodes).set_index(["Periode", "Actif"])
print(periodes.to_string())

# Resume : moyenne des 4 actifs pour chaque sous-periode
print("\nMoyenne des 4 actifs par sous-periode :")
resume = periodes.groupby(level="Periode", sort=False).mean().round(2)
resume["MM meilleur Sharpe"] = (periodes["Sharpe MM"] > periodes["Sharpe B&H"]) \
    .groupby(level="Periode", sort=False).sum().astype(str) + f"/{len(ACTIFS)}"
print(resume.drop(columns="Trades").to_string())


# ---------- 5. Graphique : un petit graphique par actif ----------

fig, axes = plt.subplots(2, 2, figsize=(14, 9))
for ax, symbole in zip(axes.flat, ACTIFS):
    for nom, couleur in [("MM10/MM100", "blue"), ("Buy & hold", "black")]:
        cap = courbes[symbole][nom]
        ax.plot(cap.index, cap, label=nom, color=couleur, linewidth=1)
    ax.axhline(CAPITAL_DEPART, color="gray", linestyle="--", linewidth=0.8)
    # Zones grises = les deux grandes crises
    ax.axvspan(pd.Timestamp("2000-03-01"), pd.Timestamp("2002-10-31"), color="gray", alpha=0.15)
    ax.axvspan(pd.Timestamp("2007-10-01"), pd.Timestamp("2009-03-31"), color="gray", alpha=0.15)
    ax.set_yscale("log")
    ax.set_title(symbole)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
fig.suptitle("MM10/MM100 vs buy & hold depuis 2000 (zones grises : krach internet et crise de 2008)")
plt.tight_layout()
plt.show()
