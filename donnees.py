import yfinance as yf
import matplotlib.pyplot as plt

# ---------- 1. Telechargement des donnees ----------

# On demande a Yahoo Finance les cours journaliers du Bitcoin en dollars
# depuis le 1er janvier 2020 jusqu'a aujourd'hui.
symbole = "BTC-USD"
donnees = yf.download(symbole, start="2020-01-01", interval="1d", auto_adjust=True)

# Les versions recentes de yfinance renvoient des colonnes a deux niveaux
# (ex : ("Close", "BTC-USD")). On garde seulement le premier niveau ("Close").
if donnees.columns.nlevels > 1:
    donnees.columns = donnees.columns.get_level_values(0)

print(f"{len(donnees)} jours telecharges")
print(donnees.tail())  # affiche les 5 dernieres lignes

# ---------- 2. Sauvegarde dans un fichier CSV ----------

# Un CSV est un simple fichier texte (lisible aussi avec Excel).
donnees.to_csv("btc.csv")
print("Donnees sauvegardees dans btc.csv")

# ---------- 3. Moyennes mobiles ----------

# Une moyenne mobile 20 jours = moyenne des 20 derniers prix de cloture.
# Elle "lisse" le prix pour mieux voir la tendance.
# rolling(20) prend une fenetre glissante de 20 jours, mean() en fait la moyenne.
donnees["MM20"] = donnees["Close"].rolling(20).mean()
donnees["MM50"] = donnees["Close"].rolling(50).mean()

# ---------- 4. Graphique ----------

plt.figure(figsize=(12, 6))
plt.plot(donnees.index, donnees["Close"], label="Prix de cloture", color="gray", linewidth=1)
plt.plot(donnees.index, donnees["MM20"], label="Moyenne mobile 20 j", color="blue")
plt.plot(donnees.index, donnees["MM50"], label="Moyenne mobile 50 j", color="orange")
plt.title("Bitcoin (BTC-USD) - cours journalier depuis 2020")
plt.xlabel("Date")
plt.ylabel("Prix (USD)")
plt.legend()
plt.grid(alpha=0.3)
plt.show()
