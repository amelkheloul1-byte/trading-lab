import pandas as pd
import matplotlib.pyplot as plt

# On reutilise ce qui existe deja dans backtest.py
from backtest import donnees, backtest, buy_and_hold, statistiques, CAPITAL_DEPART, FRAIS

# ---------- 1. Parametres ----------

PERIODE_RSI = 14
SEUILS_BAS = [20, 25, 30, 35]
SEUILS_HAUTS = [60, 65, 70, 75, 80]

ENTRAINEMENT = ("2020-01-01", "2023-12-31")
TEST = ("2024-01-01", None)


# ---------- 2. Calcul du RSI ----------

def calculer_rsi(prix, periode=14):
    """RSI (Relative Strength Index), entre 0 et 100.
    - On regarde les variations de prix d'un jour a l'autre.
    - On fait la moyenne des hausses et la moyenne des baisses (lissage de Wilder).
    - RSI = 100 - 100 / (1 + hausses_moyennes / baisses_moyennes)
    RSI bas (ex : < 30) = le prix a beaucoup baisse recemment ("survendu").
    RSI haut (ex : > 70) = le prix a beaucoup monte recemment ("surachete")."""
    variation = prix.diff()
    hausses = variation.clip(lower=0)      # on garde seulement les hausses (sinon 0)
    baisses = -variation.clip(upper=0)     # on garde seulement les baisses, en positif
    # ewm(alpha=1/14) = moyenne qui donne plus de poids aux jours recents (methode de Wilder)
    moy_hausses = hausses.ewm(alpha=1 / periode, adjust=False, min_periods=periode).mean()
    moy_baisses = baisses.ewm(alpha=1 / periode, adjust=False, min_periods=periode).mean()
    return 100 - 100 / (1 + moy_hausses / moy_baisses)


# ---------- 3. Backtest de la strategie RSI ----------

def backtest_rsi(donnees, bas, haut, debut=None, fin=None):
    """Retour a la moyenne :
    - ACHAT quand le RSI passe SOUS le seuil bas (hier >= bas, aujourd'hui < bas)
    - VENTE quand le RSI passe AU-DESSUS du seuil haut (hier <= haut, aujourd'hui > haut)
    Signal a la cloture du jour J, execution a l'ouverture du jour J+1.
    Le RSI est calcule sur tout l'historique puis coupe (il n'utilise que le passe)."""
    rsi = calculer_rsi(donnees["Close"], PERIODE_RSI).loc[debut:fin]
    donnees = donnees.loc[debut:fin]

    cash = CAPITAL_DEPART
    btc = 0.0
    en_position = False
    ordre_demain = None
    valeur_a_l_achat = 0
    resultats_trades = []
    capital = []

    for i in range(len(donnees)):
        ouverture = donnees["Open"].iloc[i]
        cloture = donnees["Close"].iloc[i]

        # Le matin : execution de l'ordre decide la veille
        if ordre_demain == "achat":
            valeur_a_l_achat = cash
            btc = cash * (1 - FRAIS) / ouverture
            cash = 0
            en_position = True
        elif ordre_demain == "vente":
            cash = btc * ouverture * (1 - FRAIS)
            btc = 0
            en_position = False
            resultats_trades.append(cash - valeur_a_l_achat)
        ordre_demain = None

        # Le soir : on regarde le RSI
        if i > 0 and not pd.isna(rsi.iloc[i - 1]):
            rsi_hier = rsi.iloc[i - 1]
            rsi_jour = rsi.iloc[i]
            if not en_position and rsi_hier >= bas and rsi_jour < bas:
                ordre_demain = "achat"
            elif en_position and rsi_hier <= haut and rsi_jour > haut:
                ordre_demain = "vente"

        capital.append(cash + btc * cloture)

    if en_position:
        resultats_trades.append(capital[-1] - valeur_a_l_achat)

    return pd.Series(capital, index=donnees.index), resultats_trades


def tester_seuils(debut, fin):
    """Teste les 20 combinaisons de seuils sur une periode, triees par rendement."""
    lignes = []
    for bas in SEUILS_BAS:
        for haut in SEUILS_HAUTS:
            capital, trades = backtest_rsi(donnees, bas, haut, debut, fin)
            lignes.append(statistiques(f"RSI {bas}/{haut}", capital, trades))
    return pd.DataFrame(lignes).set_index("Strategie").sort_values("Rendement (%)", ascending=False)


# ---------- Programme principal ----------
# main() ne s'execute que si on lance "python backtest_rsi.py" directement.
# Un autre fichier peut donc faire "from backtest_rsi import backtest_rsi" sans tout relancer.

def main():
    # ---------- 4. Entrainement : on choisit la meilleure combinaison ----------

    tableau_entr = tester_seuils(*ENTRAINEMENT)
    capital_bh_entr, trades_bh_entr = buy_and_hold(donnees, *ENTRAINEMENT)

    print("=" * 80)
    print(f"PERIODE D'ENTRAINEMENT : {ENTRAINEMENT[0]} -> {ENTRAINEMENT[1]}")
    print("=" * 80)
    print(tableau_entr.to_string())
    bh = statistiques("Buy & hold", capital_bh_entr, trades_bh_entr)
    print(f"\n(Buy & hold sur la meme periode : {bh['Rendement (%)']} %, drawdown {bh['Drawdown max (%)']} %)")

    meilleure = tableau_entr.index[0]                       # ex : "RSI 30/70"
    bas, haut = [int(x) for x in meilleure.replace("RSI ", "").split("/")]
    print(f"\n-> Combinaison choisie : {meilleure}")


    # ---------- 5. Test : on applique UNIQUEMENT ce choix, sans rien changer ----------

    capital_rsi, trades_rsi = backtest_rsi(donnees, bas, haut, *TEST)
    capital_mm, trades_mm = backtest(donnees, 10, 100, *TEST)   # choix de hors_echantillon.py
    capital_bh, trades_bh = buy_and_hold(donnees, *TEST)

    resultat_test = pd.DataFrame([
        statistiques(f"{meilleure} (choisie)", capital_rsi, trades_rsi),
        statistiques("MM10/MM100", capital_mm, trades_mm),
        statistiques("Buy & hold", capital_bh, trades_bh),
    ]).set_index("Strategie")

    print("\n" + "=" * 80)
    print(f"PERIODE DE TEST : {capital_bh.index[0].date()} -> {capital_bh.index[-1].date()}")
    print("=" * 80)
    print(resultat_test.to_string())

    # Pour information seulement (interdit de s'en servir pour choisir) :
    tableau_test = tester_seuils(*TEST)
    rang = list(tableau_test.index).index(meilleure) + 1
    rangs = pd.DataFrame({
        "entr": tableau_entr["Rendement (%)"].rank(ascending=False),
        "test": tableau_test["Rendement (%)"].rank(ascending=False),
    })
    print(f"\n{meilleure} : 1re sur l'entrainement -> {rang}e sur {len(tableau_test)} sur le test")
    print(f"Correlation des classements (Spearman) : {rangs['entr'].corr(rangs['test']):+.2f}")
    print("\nClassement sur la periode de test (pour information) :")
    print(tableau_test.to_string())


    # ---------- 6. Graphique de la periode de test ----------

    plt.figure(figsize=(12, 6))
    plt.plot(capital_rsi.index, capital_rsi, label=f"{meilleure} (choisie a l'entrainement)", color="purple")
    plt.plot(capital_mm.index, capital_mm, label="MM10/MM100", color="blue")
    plt.plot(capital_bh.index, capital_bh, label="Buy & hold", color="black")
    plt.axhline(CAPITAL_DEPART, color="gray", linestyle="--", label="Capital de depart")
    plt.title("Test hors echantillon (2024 -> aujourd'hui) - RSI vs MM vs buy & hold")
    plt.xlabel("Date")
    plt.ylabel("Capital ($)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.show()


if __name__ == "__main__":
    main()
