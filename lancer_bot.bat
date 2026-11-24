@echo off
REM Lance le bot SPY en mode --reel (compte Alpaca PAPER, argent fictif).
REM Appele par le Planificateur de taches Windows (tache "BotSPY_paper").

REM Se placer dans le dossier du projet (la ou se trouvent .env et journal.csv)
cd /d "%~dp0"

REM Ecrire la date, puis tout ce qu'affiche le bot (et ses erreurs eventuelles) dans bot_log.txt
echo ===== %date% %time% ===== >> bot_log.txt
"C:\Users\pc\AppData\Local\Microsoft\WindowsApps\python.exe" bot_spy.py --reel >> bot_log.txt 2>&1
