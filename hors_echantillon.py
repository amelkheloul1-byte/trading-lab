import pandas as pd
import matplotlib.pyplot as plt

# On reutilise les fonctions deja ecrites dans backtest.py
from backtest import donnees, backtest, buy_and_hold, statistiques, tester_toutes, CAPITAL_DEPART

# ---------- 1. Les deux periodes ----------
# Entrainement : on a le droit de regarder les resultats et de choisir.
# Test : periode "inconnue", on applique le choix SANS rien modifier.

ENTRAINEMENT = ("2020-01-01", "2023-12-31")
TEST = ("2024-01-01", None)   # None = jusqu'a la derniere date du fichier

# ---------- 2. Periode d'entrainement : on teste les 9 combinaisons ----------

tableau_entr, _ = tester_toutes(donnees, *ENTRAINEMENT)
tableau_entr = tableau_entr.sort_values("Rendement (%)", ascending=False)

print("=" * 80)
print(f"PERIODE D'ENTRAINEMENT : {ENTRAINEMENT[0]} -> {ENTRAINEMENT[1]}")
print("=" * 80)
print(tableau_entr.to_string())

# On choisit la meilleure combinaison (hors buy & hold) selon le rendement
classement_entr = tableau_entr.drop("Buy & hold")
meilleure = classement_entr.index[0]          # ex : "MM10/MM50"
court, long = [int(x) for x in meilleure.replace("MM", "").split("/")]
print(f"\n-> Combinaison choisie : {meilleure}")

# ---------- 3. Periode de test : on applique UNIQUEMENT cette combinaison ----------

capital_strat, trades_strat = backtest(donnees, court, long, *TEST)
capital_bh, trades_bh = buy_and_hold(donnees, *TEST)

resultat_test = pd.DataFrame([
    statistiques(f"{meilleure} (choisie)", capital_strat, trades_strat),
    statistiques("Buy & hold", capital_bh, trades_bh),
]).set_index("Strategie")

print("\n" + "=" * 80)
print(f"PERIODE DE TEST : {capital_bh.index[0].date()} -> {capital_bh.index[-1].date()}")
print("=" * 80)
print(resultat_test.to_string())

# ---------- 4. Bonus : le classement des 9 sur la periode de test ----------
# (uniquement pour comparer : on n'a PAS le droit de s'en servir pour choisir !)

tableau_test, _ = tester_toutes(donnees, *TEST)
classement_test = tableau_test.drop("Buy & hold").sort_values("Rendement (%)", ascending=False)

comparaison = pd.DataFrame({
    "Rang entrainement": range(1, 10),
    "Combinaison (entr.)": classement_entr.index,
    "Rendement entr. (%)": classement_entr["Rendement (%)"].values,
    "Rang test": range(1, 10),
    "Combinaison (test)": classement_test.index,
    "Rendement test (%)": classement_test["Rendement (%)"].values,
}).set_index("Rang entrainement")

print("\n" + "=" * 80)
print("CLASSEMENT DES 9 COMBINAISONS SUR CHAQUE PERIODE")
print("=" * 80)
print(comparaison.drop(columns="Rang test").to_string())

rang_test_meilleure = list(classement_test.index).index(meilleure) + 1
print(f"\n{meilleure} : 1re sur l'entrainement -> {rang_test_meilleure}e sur 9 sur le test")

# Correlation des rangs : +1 = meme ordre, 0 = aucun lien, -1 = ordre inverse
rangs = pd.DataFrame({
    "entr": classement_entr["Rendement (%)"].rank(ascending=False),
    "test": classement_test["Rendement (%)"].rank(ascending=False),
})
print(f"Correlation des classements (Spearman) : {rangs['entr'].corr(rangs['test']):+.2f}")

# ---------- 5. Graphique de la periode de test ----------

plt.figure(figsize=(12, 6))
plt.plot(capital_strat.index, capital_strat, label=f"{meilleure} (choisie a l'entrainement)", color="blue")
plt.plot(capital_bh.index, capital_bh, label="Buy & hold", color="black")
plt.axhline(CAPITAL_DEPART, color="gray", linestyle="--", label="Capital de depart")
plt.title("Test hors echantillon (2024 -> aujourd'hui) - BTC-USD")
plt.xlabel("Date")
plt.ylabel("Capital ($)")
plt.legend()
plt.grid(alpha=0.3)
plt.show()
