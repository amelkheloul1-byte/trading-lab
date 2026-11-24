import os
import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt

# On reutilise les strategies deja ecrites, SANS changer leurs reglages
from backtest import backtest, buy_and_hold, statistiques, CAPITAL_DEPART
from backtest_rsi import backtest_rsi

# ---------- 1. Parametres ----------

ACTIFS = ["BTC-USD", "ETH-USD", "SPY", "AAPL", "GLD"]
# BTC/ETH : cryptos. SPY : les 500 plus grandes entreprises americaines.
# AAPL : l'action Apple. GLD : l'or.

DEBUT = "2020-01-01"          # debut des trades
DEBUT_TELECHARGEMENT = "2019-06-01"
# On telecharge quelques mois en plus AVANT 2020 pour que la MM100 soit deja calculee
# le 1er janvier 2020 (sinon la strategie ne pourrait trader qu'a partir de mai 2020).

DOSSIER = "donnees_actifs"    # les CSV de chaque actif sont ranges ici


# ---------- 2. Telechargement (avec un fichier CSV par actif) ----------

def charger(symbole, debut_telechargement=DEBUT_TELECHARGEMENT, dossier=DOSSIER):
    """Telecharge les cours journaliers d'un actif, ou les relit si deja sauvegardes."""
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.join(dossier, f"{symbole}.csv")
    if not os.path.exists(chemin):
        df = yf.download(symbole, start=debut_telechargement, interval="1d",
                         auto_adjust=True, progress=False)
        if df.columns.nlevels > 1:
            df.columns = df.columns.get_level_values(0)
        df.to_csv(chemin)
    return pd.read_csv(chemin, index_col="Date", parse_dates=True)


# ---------- 3. Mesures rendement / risque ----------

def ratios(capital, jours_par_an, capital_initial=CAPITAL_DEPART):
    """Calcule le rendement annuel, le ratio de Sharpe et le ratio de Calmar.

    - Rendement annuel : le rendement "moyen par an" qui donnerait le meme resultat final
      (ex : +100 % en 2 ans = environ +41 % par an, car les gains se cumulent).
    - Sharpe : rendement moyen par jour / variabilite (ecart-type) des rendements par jour,
      ramene a l'annee en multipliant par racine(nombre de jours de cotation par an).
      -> "combien je gagne pour chaque unite de secousses subies". Plus c'est haut, mieux c'est.
      (taux sans risque = 0, donc on ne le soustrait pas)
    - Calmar : rendement annuel / pire baisse (drawdown max).
      -> "combien je gagne par an pour chaque % de pire chute". Plus c'est haut, mieux c'est.
    """
    annees = (capital.index[-1] - capital.index[0]).days / 365.25
    rdt_annuel = (capital.iloc[-1] / capital_initial) ** (1 / annees) - 1

    rendements_jour = capital.pct_change().dropna()
    if rendements_jour.std() > 0:
        sharpe = rendements_jour.mean() / rendements_jour.std() * jours_par_an ** 0.5
    else:
        sharpe = float("nan")   # jamais investi : pas de risque, Sharpe non calculable

    dd = abs((capital / capital.cummax() - 1).min())
    calmar = rdt_annuel / dd if dd > 0 else float("nan")

    return {
        "Rdt annuel (%)": round(rdt_annuel * 100, 1),
        "Sharpe": round(sharpe, 2),
        "Calmar": round(calmar, 2),
    }


# ---------- Programme principal ----------
# main() ne s'execute que si on lance "python multi_actifs.py" directement.
# Un autre fichier peut donc importer charger() et ratios() sans tout relancer.

def main():
    # ---------- 4. Backtests sur chaque actif ----------

    lignes = []
    courbes = {"MM10/MM100": {}, "RSI 20/80": {}, "Buy & hold": {}}
    tous_les_trades = {"MM10/MM100": [], "RSI 20/80": [], "Buy & hold": []}

    for symbole in ACTIFS:
        donnees = charger(symbole)
        # Les cryptos cotent tous les jours (365 j/an), les actions et l'or ~252 j/an
        jours_par_an = 365 if symbole.endswith("-USD") else 252

        resultats = {
            "MM10/MM100": backtest(donnees, 10, 100, DEBUT),
            "RSI 20/80": backtest_rsi(donnees, 20, 80, DEBUT),
            "Buy & hold": buy_and_hold(donnees, DEBUT),
        }

        for nom, (capital, trades) in resultats.items():
            stats = statistiques(nom, capital, trades)
            stats.update(ratios(capital, jours_par_an))
            stats["Actif"] = symbole
            lignes.append(stats)
            courbes[nom][symbole] = capital
            tous_les_trades[nom] += trades

    tableau = pd.DataFrame(lignes).set_index(["Actif", "Strategie"])
    tableau = tableau.drop(columns="Capital final ($)")
    COLONNES = ["Rendement (%)", "Rdt annuel (%)", "Drawdown max (%)", "Sharpe", "Calmar", "Trades", "Gagnants (%)"]
    tableau = tableau[COLONNES]

    print(f"Periode : {DEBUT} -> aujourd'hui, {CAPITAL_DEPART} $ par actif, frais 0,1 %, execution a l'ouverture J+1\n")
    print("=" * 95)
    print("RESULTATS PAR ACTIF")
    print("=" * 95)
    print(tableau.to_string(na_rep="-"))


    # ---------- 5. Comparaison avec le buy & hold, actif par actif ----------

    print("\n" + "=" * 95)
    print("LA STRATEGIE FAIT-ELLE MIEUX QUE LE BUY & HOLD ? (nombre d'actifs sur 5)")
    print("=" * 95)
    for nom in ["MM10/MM100", "RSI 20/80"]:
        compte = {"rendement": 0, "drawdown": 0, "Sharpe": 0, "Calmar": 0}
        for symbole in ACTIFS:
            s = tableau.loc[(symbole, nom)]
            bh = tableau.loc[(symbole, "Buy & hold")]
            compte["rendement"] += s["Rendement (%)"] > bh["Rendement (%)"]
            compte["drawdown"] += s["Drawdown max (%)"] > bh["Drawdown max (%)"]  # -20 > -50 : moins de baisse
            compte["Sharpe"] += s["Sharpe"] > bh["Sharpe"]       # (un "-" compte comme perdu)
            compte["Calmar"] += s["Calmar"] > bh["Calmar"]
        print(f"{nom:<11}: rendement {compte['rendement']}/5 | plus petit drawdown {compte['drawdown']}/5 | "
              f"Sharpe {compte['Sharpe']}/5 | Calmar {compte['Calmar']}/5")


    # ---------- 6. Total : un portefeuille avec 1000 $ sur chaque actif ----------
    # On additionne les 5 courbes de capital (5000 $ au depart).
    # Les actions ne cotent pas le week-end : ffill() garde la derniere valeur connue.
    # Le portefeuille a donc une valeur tous les jours -> Sharpe annualise avec 365 jours.

    print("\n" + "=" * 95)
    print(f"TOTAL : PORTEFEUILLE DE {len(ACTIFS) * CAPITAL_DEPART} $ ({CAPITAL_DEPART} $ PAR ACTIF)")
    print("=" * 95)

    totaux = {}
    lignes_total = []
    for nom in courbes:
        total = pd.DataFrame(courbes[nom]).ffill().dropna().sum(axis=1)
        totaux[nom] = total
        trades = tous_les_trades[nom]
        gagnants = sum(1 for t in trades if t > 0)
        capital_initial = len(ACTIFS) * CAPITAL_DEPART
        ligne = {
            "Strategie": nom,
            "Capital final ($)": round(total.iloc[-1]),
            "Rendement (%)": round((total.iloc[-1] / capital_initial - 1) * 100),
            "Drawdown max (%)": round((total / total.cummax() - 1).min() * 100, 1),
            "Trades": len(trades),
            "Gagnants (%)": round(gagnants / len(trades) * 100) if trades else 0,
        }
        ligne.update(ratios(total, 365, capital_initial))
        lignes_total.append(ligne)
    print(pd.DataFrame(lignes_total).set_index("Strategie")[["Capital final ($)"] + COLONNES].to_string())


    # ---------- 7. Graphique du portefeuille total ----------

    plt.figure(figsize=(12, 6))
    couleurs = {"MM10/MM100": "blue", "RSI 20/80": "purple", "Buy & hold": "black"}
    for nom, total in totaux.items():
        plt.plot(total.index, total, label=nom, color=couleurs[nom])
    plt.axhline(len(ACTIFS) * CAPITAL_DEPART, color="gray", linestyle="--", label="Capital de depart")
    plt.title("Portefeuille de 5 actifs (1000 $ chacun) : BTC, ETH, SPY, AAPL, GLD")
    plt.xlabel("Date")
    plt.ylabel("Capital total ($)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.show()


if __name__ == "__main__":
    main()
