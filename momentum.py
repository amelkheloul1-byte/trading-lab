"""Dual momentum mensuel (idee de Gary Antonacci), teste depuis 2004.

Regle, appliquee le dernier jour de bourse de chaque mois :
  1. On calcule le rendement sur 12 mois de SPY (actions US), EFA (actions hors US)
     et SHY (obligations d'Etat tres courtes = quasi-cash).
  2. Momentum RELATIF : on garde le meilleur des deux entre SPY et EFA.
  3. Momentum ABSOLU : si ce meilleur fait mieux que SHY, on investit tout dedans.
     Sinon (les actions font moins bien que le cash), on se met a l'abri dans AGG (obligations).
  4. L'ordre est passe le lendemain a l'ouverture (pas de biais d'anticipation).

Comparaisons : buy & hold SPY, et portefeuille 60 % SPY / 40 % AGG reequilibre chaque annee.
"""
import pandas as pd
import matplotlib.pyplot as plt

# On reutilise ce qui existe deja dans le projet
from backtest import buy_and_hold, CAPITAL_DEPART, FRAIS   # 1000 $ et 0,1 % par ordre
from multi_actifs import charger, ratios

# ---------- 1. Parametres ----------

DEBUT = "2004-01-01"
DEBUT_TELECHARGEMENT = "2002-01-01"   # il faut 12 mois d'historique avant 2004 pour le signal
DOSSIER = "donnees_momentum"
JOURS_PAR_AN = 252                    # que des actifs de bourse

ACTIONS = ["SPY", "EFA"]   # les deux candidats "risques"
CASH = "SHY"               # la reference "sans risque" du momentum absolu
REFUGE = "AGG"             # ou l'on va quand les actions font moins bien que le cash

SOUS_PERIODES = [
    ("2004-2009", "2004-01-01", "2009-12-31"),
    ("2010-2019", "2010-01-01", "2019-12-31"),
    ("2020-auj.", "2020-01-01", None),
]


# ---------- 2. Donnees ----------

def charger_tout():
    """Renvoie deux tableaux (une colonne par actif) : cours d'ouverture et de cloture.
    Les cours sont "ajustes" : ils incluent les dividendes / coupons, ce qui est
    indispensable pour SHY et AGG dont le rendement vient surtout des coupons."""
    symboles = ACTIONS + [CASH, REFUGE]
    donnees = {s: charger(s, DEBUT_TELECHARGEMENT, DOSSIER) for s in symboles}
    ouvertures = pd.DataFrame({s: d["Open"] for s, d in donnees.items()})
    clotures = pd.DataFrame({s: d["Close"] for s, d in donnees.items()})
    return donnees, ouvertures, clotures


def calculer_signaux(clotures):
    """Pour chaque fin de mois : rendements sur 12 mois et actif choisi."""
    # Dernier jour de bourse de chaque mois = derniere ligne de chaque mois
    fins_de_mois = clotures.groupby(clotures.index.to_period("M")).tail(1)

    # Le mois en cours n'est pas termine : son "dernier jour" n'est pas une vraie fin de mois
    if fins_de_mois.index[-1].to_period("M") == pd.Timestamp.today().to_period("M"):
        fins_de_mois = fins_de_mois.iloc[:-1]

    # Rendement sur 12 mois = cours fin de mois / cours 12 fins de mois plus tot - 1
    rdt_12m = fins_de_mois / fins_de_mois.shift(12) - 1

    choix = []
    for date, ligne in rdt_12m.iterrows():
        if ligne[ACTIONS + [CASH]].isna().any():
            choix.append(None)                    # pas encore 12 mois d'historique
            continue
        meilleur = ligne[ACTIONS].idxmax()        # momentum relatif : SPY ou EFA ?
        if ligne[meilleur] > ligne[CASH]:         # momentum absolu : mieux que le cash ?
            choix.append(meilleur)
        else:
            choix.append(REFUGE)
    rdt_12m["Choix"] = choix
    return rdt_12m


# ---------- 3. Simulation de la strategie ----------

def dual_momentum(ouvertures, clotures, signaux, debut=None, fin=None):
    """Simule la strategie jour par jour.
    Renvoie la courbe de capital, le nombre de changements et l'actif detenu chaque jour."""
    # Le choix fait a la cloture d'une fin de mois s'applique a partir du jour SUIVANT :
    # on le "recopie" sur tous les jours, puis on le decale d'un jour (shift).
    choix_du_jour = signaux["Choix"].reindex(clotures.index).ffill().shift(1)

    jours = clotures.loc[debut:fin].index
    detenu = None        # actif actuellement en portefeuille
    parts = 0.0          # nombre de parts de cet actif
    cash = CAPITAL_DEPART
    changements = 0
    capital = []
    detenus = []

    for jour in jours:
        cible = choix_du_jour.loc[jour]
        if isinstance(cible, str) and cible != detenu:
            # 1) on vend l'actif actuel a l'ouverture (frais 0,1 %)
            if detenu is not None:
                cash = parts * ouvertures.loc[jour, detenu] * (1 - FRAIS)
                changements += 1
            # 2) on achete le nouvel actif a l'ouverture (frais 0,1 %)
            parts = cash * (1 - FRAIS) / ouvertures.loc[jour, cible]
            cash = 0.0
            detenu = cible
        # valeur du portefeuille a la cloture
        valeur = parts * clotures.loc[jour, detenu] if detenu else cash
        capital.append(valeur)
        detenus.append(detenu)

    return pd.Series(capital, index=jours), changements, pd.Series(detenus, index=jours)


def soixante_quarante(ouvertures, clotures, debut=None, fin=None):
    """60 % SPY / 40 % AGG, reequilibre le premier jour de bourse de chaque annee.
    Sans reequilibrage, la part des actions grossirait avec le temps (car elles montent plus)."""
    poids = {"SPY": 0.6, "AGG": 0.4}
    jours = clotures.loc[debut:fin].index
    parts = {s: 0.0 for s in poids}
    capital = []
    annee_precedente = None
    reequilibrages = 0

    for jour in jours:
        if jour.year != annee_precedente:
            # valeur actuelle a l'ouverture (ou 1000 $ le tout premier jour)
            if annee_precedente is None:
                total = CAPITAL_DEPART
            else:
                total = sum(parts[s] * ouvertures.loc[jour, s] for s in poids)
                reequilibrages += 1
            for s, p in poids.items():
                prix = ouvertures.loc[jour, s]
                montant_vise = total * p
                montant_actuel = parts[s] * prix
                # frais de 0,1 % seulement sur la somme achetee ou vendue
                frais = abs(montant_vise - montant_actuel) * FRAIS
                parts[s] = (montant_vise - frais) / prix
            annee_precedente = jour.year
        capital.append(sum(parts[s] * clotures.loc[jour, s] for s in poids))

    return pd.Series(capital, index=jours), reequilibrages


def mesurer(nom, capital, changements):
    """Toutes les mesures demandees dans un dictionnaire (une ligne du tableau)."""
    ligne = {"Strategie": nom,
             "Capital final ($)": round(capital.iloc[-1])}
    ligne.update(ratios(capital, JOURS_PAR_AN))
    ligne["Drawdown max (%)"] = round((capital / capital.cummax() - 1).min() * 100, 1)
    ligne["Changements"] = changements
    return ligne


def comparer(donnees, ouvertures, clotures, signaux, debut, fin=None):
    """Lance les 3 strategies sur une periode, renvoie le tableau et les courbes."""
    cap_dm, nb_dm, detenus = dual_momentum(ouvertures, clotures, signaux, debut, fin)
    cap_bh, _ = buy_and_hold(donnees["SPY"], debut, fin)
    cap_6040, nb_6040 = soixante_quarante(ouvertures, clotures, debut, fin)
    lignes = [mesurer("Dual momentum", cap_dm, nb_dm),
              mesurer("Buy & hold SPY", cap_bh, 0),
              mesurer("60/40 SPY/AGG", cap_6040, nb_6040)]
    colonnes = ["Capital final ($)", "Rdt annuel (%)", "Drawdown max (%)",
                "Sharpe", "Calmar", "Changements"]
    tableau = pd.DataFrame(lignes).set_index("Strategie")[colonnes]
    courbes = {"Dual momentum": cap_dm, "Buy & hold SPY": cap_bh, "60/40 SPY/AGG": cap_6040}
    return tableau, courbes, detenus


# ---------- 4. Programme principal ----------

def main():
    donnees, ouvertures, clotures = charger_tout()
    signaux = calculer_signaux(clotures)

    # --- Periode complete ---
    tableau, courbes, detenus = comparer(donnees, ouvertures, clotures, signaux, DEBUT)
    print(f"DUAL MOMENTUM (SPY / EFA / SHY -> AGG), {detenus.index[0].date()} -> "
          f"{detenus.index[-1].date()}")
    print(f"Capital {CAPITAL_DEPART} $, frais {FRAIS * 100} % par ordre, signal en fin de mois, "
          "execution a l'ouverture du lendemain")
    print("Changements : dual momentum = changements d'actif ; 60/40 = reequilibrages annuels\n")
    print("=" * 90)
    print("PERIODE COMPLETE")
    print("=" * 90)
    print(tableau.to_string())

    # Temps passe dans chaque actif
    print("\nTemps passe dans chaque actif (dual momentum) :")
    print((detenus.value_counts(normalize=True) * 100).round(1).astype(str) + " %")

    # Signal actuel (pour la curiosite, ce n'est pas un conseil !)
    dernier = signaux.dropna().iloc[-1]
    print(f"\nDernier signal ({signaux.dropna().index[-1].date()}) : "
          f"SPY {dernier['SPY']:+.1%}, EFA {dernier['EFA']:+.1%}, SHY {dernier['SHY']:+.1%} "
          f"-> {dernier['Choix']}")

    # --- Sous-periodes ---
    print("\n" + "=" * 90)
    print("PAR SOUS-PERIODE (relance a 1000 $ au debut de chaque periode)")
    print("=" * 90)
    gagnees = 0
    for titre, debut, fin in SOUS_PERIODES:
        t, _, _ = comparer(donnees, ouvertures, clotures, signaux, debut, fin)
        print(f"\n--- {titre} ---")
        print(t.to_string())
        if t.loc["Dual momentum", "Sharpe"] > t.loc["Buy & hold SPY", "Sharpe"]:
            gagnees += 1
    print(f"\nDual momentum a un meilleur Sharpe que le buy & hold SPY "
          f"dans {gagnees}/{len(SOUS_PERIODES)} sous-periodes")

    # --- Graphique ---
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 9), sharex=True,
                                   gridspec_kw={"height_ratios": [3, 1]})
    for nom, couleur in [("Dual momentum", "tab:blue"), ("Buy & hold SPY", "black"),
                         ("60/40 SPY/AGG", "tab:orange")]:
        ax1.plot(courbes[nom].index, courbes[nom], label=nom, color=couleur, linewidth=1.2)
    ax1.axhline(CAPITAL_DEPART, color="gray", linestyle="--", linewidth=0.8)
    for _, debut, _ in SOUS_PERIODES[1:]:   # traits verticaux entre les sous-periodes
        ax1.axvline(pd.Timestamp(debut), color="gray", linestyle=":", linewidth=1)
    ax1.set_yscale("log")
    ax1.set_ylabel("Capital ($, echelle log)")
    ax1.set_title("Dual momentum mensuel vs buy & hold SPY vs 60/40 (depuis 2004)")
    ax1.grid(alpha=0.3)
    ax1.legend()

    # En bas : quel actif la strategie detient chaque jour
    couleurs = {"SPY": "tab:green", "EFA": "tab:purple", "AGG": "tab:red"}
    for actif, couleur in couleurs.items():
        ax2.fill_between(detenus.index, 0, 1, where=(detenus == actif),
                         color=couleur, label=actif, step="post")
    ax2.set_yticks([])
    ax2.set_title("Actif detenu par le dual momentum")
    ax2.legend(loc="upper left", ncol=3, fontsize=8)

    plt.tight_layout()
    plt.savefig("images/dual_momentum.png", dpi=120)
    plt.show()


if __name__ == "__main__":
    main()
