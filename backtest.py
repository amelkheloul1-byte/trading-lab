import pandas as pd
import matplotlib.pyplot as plt

# ---------- 1. Parametres ----------

CAPITAL_DEPART = 1000   # en dollars (argent fictif !)
FRAIS = 0.001           # 0,1 % preleves a chaque ordre (achat OU vente)

MOYENNES_COURTES = [10, 20, 30]
MOYENNES_LONGUES = [50, 100, 200]

# ---------- 2. Chargement des donnees ----------

donnees = pd.read_csv("btc.csv", index_col="Date", parse_dates=True)


# ---------- 3. Le backtest, sous forme de fonction ----------
# On en fait une fonction pour pouvoir la relancer avec chaque combinaison de moyennes.

def backtest(donnees, court, long, debut=None, fin=None):
    """Strategie de tendance MM courte / MM longue (regle d'etat) :
    investie tant que la MM courte est au-dessus de la MM longue, en cash sinon.
    Le signal est calcule a la CLOTURE du jour J,
    l'ordre est execute a l'OUVERTURE du jour J+1 (pas de biais d'anticipation).
    debut / fin (optionnels, ex : "2024-01-01") : on ne trade que sur cette periode.
    Les moyennes sont calculees sur tout l'historique AVANT de couper : elles n'utilisent
    que des prix passes, donc pas de triche, et elles sont pretes des le premier jour."""
    mm_courte = donnees["Close"].rolling(court).mean().loc[debut:fin]
    mm_longue = donnees["Close"].rolling(long).mean().loc[debut:fin]
    donnees = donnees.loc[debut:fin]

    cash = CAPITAL_DEPART
    btc = 0.0
    en_position = False
    ordre_demain = None      # "achat", "vente" ou None : decide ce soir, execute demain matin
    valeur_a_l_achat = 0
    resultats_trades = []
    capital = []

    for i in range(len(donnees)):
        ouverture = donnees["Open"].iloc[i]
        cloture = donnees["Close"].iloc[i]

        # --- Le matin : on execute l'ordre decide la veille, au prix d'ouverture ---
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

        # --- Le soir, a la cloture : regle d'ETAT ---
        # On veut etre investie tant que MM courte > MM longue, en cash sinon.
        # On ne cherche pas le "moment du croisement" : on compare simplement
        # la position souhaitee a la position actuelle. Avantage : si la MM courte
        # est deja au-dessus le premier jour, on achete tout de suite (le lendemain).
        if not pd.isna(mm_longue.iloc[i]):
            veut_etre_investie = mm_courte.iloc[i] > mm_longue.iloc[i]

            if veut_etre_investie and not en_position:
                ordre_demain = "achat"
            elif not veut_etre_investie and en_position:
                ordre_demain = "vente"

        # Valeur du portefeuille a la cloture
        capital.append(cash + btc * cloture)

    # Trade encore ouvert a la fin : on le compte a sa valeur actuelle
    if en_position:
        resultats_trades.append(capital[-1] - valeur_a_l_achat)

    return pd.Series(capital, index=donnees.index), resultats_trades


# ---------- 4. Statistiques ----------

def drawdown_max(capital):
    # Pire baisse depuis le plus haut precedent, en %
    return (capital / capital.cummax() - 1).min() * 100

def statistiques(nom, capital, resultats_trades):
    nb = len(resultats_trades)
    gagnants = sum(1 for r in resultats_trades if r > 0)
    return {
        "Strategie": nom,
        "Capital final ($)": round(capital.iloc[-1]),
        "Rendement (%)": round((capital.iloc[-1] / CAPITAL_DEPART - 1) * 100),
        "Drawdown max (%)": round(drawdown_max(capital), 1),
        "Trades": nb,
        "Gagnants (%)": round(gagnants / nb * 100) if nb > 0 else 0,
    }



def buy_and_hold(donnees, debut=None, fin=None):
    """Achat a l'ouverture du premier jour de la periode, puis on garde."""
    donnees = donnees.loc[debut:fin]
    btc = CAPITAL_DEPART * (1 - FRAIS) / donnees["Open"].iloc[0]
    capital = btc * donnees["Close"]
    return capital, [capital.iloc[-1] - CAPITAL_DEPART]


def tester_toutes(donnees, debut=None, fin=None):
    """Teste les 9 combinaisons + le buy & hold sur une periode.
    Renvoie le tableau des statistiques et les courbes de capital."""
    lignes = []
    courbes = {}
    for court in MOYENNES_COURTES:
        for long in MOYENNES_LONGUES:
            nom = f"MM{court}/MM{long}"
            capital, trades = backtest(donnees, court, long, debut, fin)
            lignes.append(statistiques(nom, capital, trades))
            courbes[nom] = capital
    capital_bh, trades_bh = buy_and_hold(donnees, debut, fin)
    lignes.append(statistiques("Buy & hold", capital_bh, trades_bh))
    courbes["Buy & hold"] = capital_bh
    tableau = pd.DataFrame(lignes).set_index("Strategie")
    return tableau, courbes


# ---------- 5. Programme principal ----------
# main() ne s'execute que si on lance "python backtest.py" directement.
# Si un autre fichier fait "from backtest import backtest", seules les fonctions sont chargees.

def main():
    tableau, courbes = tester_toutes(donnees)

    print(f"Periode : {donnees.index[0].date()} -> {donnees.index[-1].date()}")
    print(f"Capital de depart : {CAPITAL_DEPART} $, frais : {FRAIS * 100} % par ordre\n")
    print(tableau.sort_values("Rendement (%)", ascending=False).to_string())

    plt.figure(figsize=(12, 6))
    for nom, capital in courbes.items():
        if nom == "Buy & hold":
            plt.plot(capital.index, capital, label=nom, color="black", linewidth=2)
        else:
            plt.plot(capital.index, capital, label=nom, linewidth=1, alpha=0.7)
    plt.axhline(CAPITAL_DEPART, color="gray", linestyle="--")
    plt.yscale("log")  # une meme hauteur = un meme % de variation
    plt.title("Croisements de moyennes mobiles vs buy & hold (BTC-USD)")
    plt.xlabel("Date")
    plt.ylabel("Capital ($, echelle log)")
    plt.legend(ncol=2, fontsize=8)
    plt.grid(alpha=0.3)
    plt.show()


if __name__ == "__main__":
    main()
