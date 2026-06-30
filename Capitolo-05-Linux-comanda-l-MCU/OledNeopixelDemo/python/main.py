# Script Python (Linux): sequenza dimostrativa OLED + NeoPixel
# Capitolo 5 — Linux comanda l'MCU (pattern Linux -> MCU).
#
# Linux e' il master: decide cosa mostrare sull'OLED e quali colori
# accendere sull'anello, e chiama i tre servizi esposti dall'MCU.
# I wrapper mostra_oled()/colore_ring()/effetto_ring() nascondono i
# nomi interni dei servizi MCU, rendendo il codice piu' leggibile.
#
# FIX DI REVISIONE (rif. cap5_code.md):
#   La sequenza dimostrativa usa Bridge.call() PRIMA che il Bridge sia
#   pronto: nel framework App Lab e' App.run() ad avviare il canale
#   Bridge. Se la sequenza gira a livello di modulo prima di App.run(),
#   i comandi possono andare persi o fallire (stesso anti-pattern del
#   blocco dashboard). Qui la sequenza e' spostata in un thread daemon
#   e App.run() e' l'unica istruzione bloccante del thread principale.

import time
import threading
from arduino.app_utils import App, Bridge


# --- Funzioni di controllo (wrapper sui servizi MCU) ---
def mostra_oled(testo):
    """Invia una stringa al display OLED via Bridge."""
    Bridge.call("oled_mostra", testo)


def colore_ring(r, g, b):
    """Imposta il colore uniforme dell'anello (0-255 per canale)."""
    Bridge.call("neo_colore", r, g, b)


def effetto_ring(numero):
    """Lancia un effetto animato (0=off, 1=arcobaleno,
    2=lampeggio, 3=rotazione)."""
    Bridge.call("neo_effetto", numero)


# --- Sequenza dimostrativa (in thread daemon) ---
def sequenza_demo():
    print("Avvio sequenza dimostrativa...")

    # 1. Benvenuto sul display, anello verde
    mostra_oled("Arduino UNO Q\nPronto!")
    colore_ring(0, 80, 0)   # verde attenuato
    time.sleep(2)

    # 2. Messaggio di sistema, anello blu
    mostra_oled("Sistema attivo\nBridge OK")
    colore_ring(0, 0, 150)  # blu
    time.sleep(2)

    # 3. Effetto arcobaleno con testo festivo
    mostra_oled("Arcobaleno!")
    effetto_ring(1)         # arcobaleno statico
    time.sleep(2)

    # 4. Effetto rotazione
    mostra_oled("Rotazione...")
    effetto_ring(3)
    time.sleep(3)

    # 5. Spegni tutto, messaggio finale
    effetto_ring(0)         # tutti i LED spenti
    mostra_oled("Pronto.")

    print("Sequenza completata.")


# La sequenza gira in background: e' daemon, quindi termina con l'app.
# App.run() avvia il Bridge e resta in ultima riga del thread principale.
threading.Thread(target=sequenza_demo, daemon=True).start()
App.run()
