# ── main.py ──
# Python (Linux): nessuna logica attiva in questo primo esempio.
# App.run() inizializza il Bridge e mantiene l'app in esecuzione:
# senza di esso il Bridge non viene inizializzato e la comunicazione
# tra i due processori non funziona.

from arduino.app_utils import App

App.run()
