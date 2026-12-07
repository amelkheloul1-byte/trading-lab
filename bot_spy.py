"""Bot MM10/MM100 sur SPY, en paper trading Alpaca (argent fictif).

A lancer une fois par jour, de preference apres la cloture de la Bourse de New York (22 h a Paris).
    python bot_spy.py              -> mode simulation (par defaut) : affiche la decision, aucun ordre
    python bot_spy.py --simulation -> idem
    python bot_spy.py --reel       -> passe vraiment l'ordre, mais sur le compte PAPER uniquement

Regle d'etat (la meme que dans backtest.py) :
    MM10 > MM100 -> on veut etre investie dans SPY
    sinon        -> on veut etre en cash
"""

import argparse
import csv
import math
import os
import sys
from datetime import datetime, timedelta

import yfinance as yf
from dotenv import load_dotenv
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, GetOrdersRequest
from alpaca.trading.enums import OrderSide, TimeInForce, QueryOrderStatus

# ---------- Parametres ----------

SYMBOLE = "SPY"
COURT, LONG = 10, 100
PART_DU_CASH = 0.95        # on achete avec 95 % du cash (marge pour les variations de prix a l'ouverture)
JOURNAL = "journal.csv"
DONNEES_MAX_AGE_JOURS = 5  # si la derniere cloture date de plus de 5 jours : donnees jugees perimees
PAPER = True               # NE JAMAIS CHANGER : ce projet n'utilise pas d'argent reel

COLONNES_JOURNAL = ["execution", "mode", "date_cloture", "prix_cloture", "mm10", "mm100",
                    "position_cible", "position_actuelle", "decision", "ordre_passe", "details"]


# ---------- Journal ----------

def ecrire_journal(ligne):
    """Ajoute une ligne a journal.csv (cree le fichier avec l'en-tete s'il n'existe pas)."""
    nouveau = not os.path.exists(JOURNAL)
    with open(JOURNAL, "a", newline="", encoding="utf-8") as f:
        ecrivain = csv.DictWriter(f, fieldnames=COLONNES_JOURNAL)
        if nouveau:
            ecrivain.writeheader()
        ecrivain.writerow({c: ligne.get(c, "") for c in COLONNES_JOURNAL})


# ---------- Etape 0 : connexion PAPER ----------

def connecter():
    load_dotenv()
    cle_api = os.getenv("ALPACA_API_KEY")
    cle_secrete = os.getenv("ALPACA_SECRET_KEY")
    if not cle_api or not cle_secrete:
        raise RuntimeError("ALPACA_API_KEY ou ALPACA_SECRET_KEY manque dans .env")

    client = TradingClient(cle_api, cle_secrete, paper=PAPER)
    compte = client.get_account()
    # Double securite : un compte paper Alpaca a un numero qui commence par "PA"
    if not str(compte.account_number).startswith("PA"):
        raise RuntimeError("le compte n'est pas un compte PAPER : arret par securite")
    return client, compte


# ---------- Etape 1 : donnees et moyennes mobiles ----------

def calculer_signal(client):
    """Telecharge SPY, garde uniquement les journees TERMINEES, calcule MM10 et MM100."""
    donnees = yf.download(SYMBOLE, period="1y", interval="1d", auto_adjust=True, progress=False)
    if donnees is None or donnees.empty:
        raise RuntimeError("aucune donnee recue de Yahoo Finance")
    if donnees.columns.nlevels > 1:
        donnees.columns = donnees.columns.get_level_values(0)
    clotures = donnees["Close"].dropna()

    # Si la Bourse est ouverte (ou pas encore fermee aujourd'hui), la "cloture" du jour
    # n'est qu'un prix provisoire : on l'enleve pour ne decider que sur des journees finies.
    horloge = client.get_clock()                       # heure officielle de New York, fournie par Alpaca
    maintenant_ny = horloge.timestamp
    if clotures.index[-1].date() == maintenant_ny.date() and (horloge.is_open or maintenant_ny.hour < 16):
        clotures = clotures.iloc[:-1]

    if len(clotures) < LONG:
        raise RuntimeError(f"seulement {len(clotures)} clotures, il en faut au moins {LONG} pour la MM{LONG}")

    date_cloture = clotures.index[-1].date()
    age = (maintenant_ny.date() - date_cloture).days
    if age > DONNEES_MAX_AGE_JOURS:
        raise RuntimeError(f"donnees perimees : derniere cloture le {date_cloture} ({age} jours)")

    mm10 = clotures.rolling(COURT).mean().iloc[-1]
    mm100 = clotures.rolling(LONG).mean().iloc[-1]
    if math.isnan(mm10) or math.isnan(mm100):
        raise RuntimeError("moyenne mobile non calculable (donnees manquantes)")

    return date_cloture, float(clotures.iloc[-1]), float(mm10), float(mm100), horloge


# ---------- Etape 2 et 3 : decision et ordre ----------

def executer(mode_reel):
    ligne = {"execution": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
             "mode": "reel (paper)" if mode_reel else "simulation",
             "ordre_passe": "non"}
    try:
        client, compte = connecter()
        date_cloture, prix, mm10, mm100, horloge = calculer_signal(client)
        ligne.update({"date_cloture": date_cloture, "prix_cloture": round(prix, 2),
                      "mm10": round(mm10, 2), "mm100": round(mm100, 2)})

        # Position cible selon la regle d'etat
        cible = "investie" if mm10 > mm100 else "cash"

        # Position actuelle sur Alpaca
        positions = [p for p in client.get_all_positions() if p.symbol == SYMBOLE]
        quantite_detenue = float(positions[0].qty) if positions else 0.0
        actuelle = "investie" if quantite_detenue > 0 else "cash"
        ligne.update({"position_cible": cible, "position_actuelle": actuelle})

        # Un ordre deja en attente sur SPY ? (ex : bot lance deux fois le meme soir)
        ordres_en_attente = client.get_orders(GetOrdersRequest(status=QueryOrderStatus.OPEN, symbols=[SYMBOLE]))
        if ordres_en_attente:
            ligne["decision"] = "rien (ordre deja en attente)"
            ligne["details"] = f"{len(ordres_en_attente)} ordre(s) {SYMBOLE} deja en attente d'execution"
            return ligne

        if cible == actuelle:
            ligne["decision"] = "rien (deja dans la bonne position)"
            return ligne

        # Construction de l'ordre necessaire
        if cible == "investie":
            cash = float(compte.cash)
            quantite = math.floor(cash * PART_DU_CASH / prix)   # nombre entier d'actions
            if quantite < 1:
                raise RuntimeError(f"cash insuffisant ({cash:.2f} $) pour acheter 1 action a {prix:.2f} $")
            ordre = MarketOrderRequest(symbol=SYMBOLE, qty=quantite, side=OrderSide.BUY,
                                       time_in_force=TimeInForce.DAY)
            ligne["decision"] = f"ACHAT de {quantite} {SYMBOLE} (~{quantite * prix:,.0f} $, 95 % du cash)"
        else:
            ordre = MarketOrderRequest(symbol=SYMBOLE, qty=quantite_detenue, side=OrderSide.SELL,
                                       time_in_force=TimeInForce.DAY)
            ligne["decision"] = f"VENTE de {quantite_detenue:g} {SYMBOLE} (toute la position)"

        # Securite horaire : GitHub Actions demarre parfois avec plusieurs heures de retard,
        # jusqu'en pleine seance. On redemande l'heure a Alpaca juste avant l'ordre :
        # si la Bourse est ouverte, on n'envoie rien. Le lancement suivant (soir ou 02h17 UTC)
        # refera le calcul et passera l'ordre, execute a l'ouverture du lendemain comme dans le backtest.
        if client.get_clock().is_open:
            ligne["details"] = f"ordre prevu : {ligne['decision']}"
            ligne["decision"] = "rien (marche ouvert, ordre reporte)"
            return ligne

        if not mode_reel:
            ligne["details"] = "simulation : aucun ordre envoye"
            return ligne

        resultat = client.submit_order(ordre)
        ligne["ordre_passe"] = "oui"
        ouverture = "pendant la seance" if horloge.is_open else f"a l'ouverture du {horloge.next_open:%d/%m/%Y %H:%M} (NY)"
        ligne["details"] = f"ordre {resultat.id} statut {resultat.status}, execution prevue {ouverture}"
        return ligne

    except Exception as erreur:
        # Quoi qu'il arrive : aucun ordre (on ne passe jamais par submit_order apres une erreur)
        ligne["decision"] = "ERREUR - aucun ordre"
        message = " ".join(str(erreur).split())   # enleve les retours a la ligne (1 erreur = 1 ligne de CSV)
        ligne["details"] = f"{type(erreur).__name__}: {message}"
        return ligne


# ---------- Programme principal ----------

def main():
    parseur = argparse.ArgumentParser(description="Bot MM10/MM100 sur SPY (Alpaca PAPER)")
    groupe = parseur.add_mutually_exclusive_group()
    groupe.add_argument("--simulation", action="store_true", help="affiche la decision sans ordre (defaut)")
    groupe.add_argument("--reel", action="store_true", help="passe l'ordre sur le compte PAPER")
    args = parseur.parse_args()

    ligne = executer(mode_reel=args.reel)
    ecrire_journal(ligne)

    print(f"=== Bot {SYMBOLE} MM{COURT}/MM{LONG} - mode {ligne['mode']} ===")
    for cle in COLONNES_JOURNAL[2:]:
        if ligne.get(cle, "") != "":
            print(f"{cle:<18}: {ligne[cle]}")
    print(f"(ligne ajoutee a {JOURNAL})")

    # Code de sortie 1 en cas d'erreur : utile si on automatise le lancement plus tard
    if ligne["decision"].startswith("ERREUR"):
        sys.exit(1)


if __name__ == "__main__":
    main()
