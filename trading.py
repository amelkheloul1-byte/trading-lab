import random
import matplotlib.pyplot as plt

# ---------- Fonctions ----------

def taille_position(capital, risque_pct, entree, stop):
    if stop >= entree:
        raise ValueError("Pour un achat, le stop doit etre SOUS le prix d'entree")
    risque_total = capital * risque_pct / 100
    risque_unite = entree - stop
    return risque_total / risque_unite

def take_profit(entree, stop, ratio=2):
    return entree + (entree - stop) * ratio

def esperance(taux_reussite, gain_moyen, perte_moyenne):
    return taux_reussite * gain_moyen - (1 - taux_reussite) * perte_moyenne

def simuler(capital, risque_pct, ratio, taux_reussite, nb_trades=100):
    historique = [capital]
    for _ in range(nb_trades):
        risque = capital * risque_pct / 100
        if random.random() < taux_reussite:
            capital += risque * ratio   # take-profit touche
        else:
            capital -= risque           # stop touche
        historique.append(capital)
    return historique

# ---------- Tests ----------

print("Taille de position :", taille_position(2000, 1, 50, 48), "unites")
print("Take-profit :", take_profit(50, 48), "EUR")
print("Esperance par trade :", esperance(0.40, 10, 5), "EUR")

# ---------- Simulation ----------

random.seed(42)
capital_depart = 1000
taux = 0.40
nb = 500

h1 = simuler(capital_depart, 1, 1, taux, nb)
h2 = simuler(capital_depart, 1, 2, taux, nb)

print(f"\nRatio 1:1 -> capital final : {h1[-1]:.2f} EUR")
print(f"Ratio 1:2 -> capital final : {h2[-1]:.2f} EUR")

# ---------- Graphique ----------

plt.figure(figsize=(10, 5))
plt.plot(h1, label="Ratio 1:1", color="red")
plt.plot(h2, label="Ratio 1:2", color="green")
plt.axhline(capital_depart, color="gray", linestyle="--", label="Capital de depart")
plt.title(f"Evolution du capital ({int(taux*100)} % de trades gagnants)")
plt.xlabel("Nombre de trades")
plt.ylabel("Capital (EUR)")
plt.legend()
plt.grid(alpha=0.3)
plt.show()