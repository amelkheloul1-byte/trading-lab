import os
import sys

from dotenv import load_dotenv
from alpaca.trading.client import TradingClient
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockLatestTradeRequest
from alpaca.data.enums import DataFeed

# IMPORTANT : ce script ne fait que LIRE des informations.
# Il n'importe aucune classe d'ordre (MarketOrderRequest, submit_order...) : il ne peut rien acheter ni vendre.

# ---------- 1. Lecture des cles depuis .env ----------

load_dotenv()                                   # lit le fichier .env et charge ses lignes en memoire
cle_api = os.getenv("ALPACA_API_KEY")           # recupere la valeur de ALPACA_API_KEY
cle_secrete = os.getenv("ALPACA_SECRET_KEY")    # recupere la valeur de ALPACA_SECRET_KEY

if not cle_api or not cle_secrete:
    # On dit seulement QUELLE cle manque, jamais sa valeur
    print("Erreur : ALPACA_API_KEY ou ALPACA_SECRET_KEY manque dans le fichier .env")
    sys.exit(1)

# ---------- 2. Connexion au compte PAPER (argent fictif) ----------

PAPER = True   # ne jamais mettre False : ce projet n'utilise pas d'argent reel

client = TradingClient(cle_api, cle_secrete, paper=PAPER)
compte = client.get_account()                   # demande a Alpaca les infos du compte

# Securite en plus : les numeros de compte paper d'Alpaca commencent par "PA"
if not str(compte.account_number).startswith("PA"):
    print("Arret : ce compte ne ressemble pas a un compte PAPER. Rien n'a ete fait.")
    sys.exit(1)

# ---------- 3. Solde et pouvoir d'achat ----------

print("=== Compte Alpaca PAPER (argent fictif) ===")
print(f"Statut            : {compte.status}")
print(f"Cash              : {float(compte.cash):,.2f} $")
print(f"Valeur totale     : {float(compte.equity):,.2f} $")
print(f"Pouvoir d'achat   : {float(compte.buying_power):,.2f} $")

# ---------- 4. Positions ouvertes ----------

positions = client.get_all_positions()          # liste des actions detenues

print("\n=== Positions ouvertes ===")
if not positions:
    print("Aucune position.")
for p in positions:
    print(f"{p.symbol:<6} quantite {p.qty:>8} | prix moyen {float(p.avg_entry_price):>10,.2f} $ | "
          f"prix actuel {float(p.current_price):>10,.2f} $ | gain/perte {float(p.unrealized_pl):>+10,.2f} $")

# ---------- 5. Dernier prix de SPY ----------

client_donnees = StockHistoricalDataClient(cle_api, cle_secrete)   # client separe pour les donnees de marche
requete = StockLatestTradeRequest(symbol_or_symbols="SPY", feed=DataFeed.IEX)  # IEX = flux gratuit
dernier = client_donnees.get_stock_latest_trade(requete)["SPY"]

print("\n=== Dernier prix de SPY ===")
print(f"{dernier.price:,.2f} $ (echange du {dernier.timestamp:%d/%m/%Y a %H:%M:%S} UTC, source IEX)")
