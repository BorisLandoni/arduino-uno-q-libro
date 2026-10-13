from arduino.app_utils import App, Bridge
import threading
import time

# --- Funzioni di controllo ---
def mostra_oled(testo):
    """Invia una stringa al display OLED via Bridge."""
    Bridge.call("oled_mostra", testo)

def colore_ring(r, g, b):
    """Imposta il colore uniforme dell'anello (0-255 per canale)."""
    Bridge.call("neo_colore", r, g, b)

def effetto_ring(numero):
    """Lancia un effetto animato
    (0=off, 1=arcobaleno, 2=lampeggio, 3=rotazione)."""
    Bridge.call("neo_effetto", numero)

# --- Sequenza dimostrativa ---
def sequenza_demo():
    print("Avvio sequenza dimostrativa...")

    # 1. Benvenuto sul display, anello verde
    mostra_oled("Arduino UNO Q\nPronto!")
    colore_ring(0, 80, 0)        # verde attenuato
    time.sleep(2)

    # 2. Messaggio di sistema, anello blu
    mostra_oled("Sistema attivo\nBridge OK")
    colore_ring(0, 0, 150)       # blu
    time.sleep(2)

    # 3. Effetto arcobaleno con testo festivo
    mostra_oled("Arcobaleno!")
    effetto_ring(1)              # arcobaleno statico
    time.sleep(2)

    # 4. Effetto rotazione
    mostra_oled("Rotazione...")
    effetto_ring(3)
    time.sleep(3)

    # 5. Spegni tutto, messaggio finale
    effetto_ring(0)              # tutti i LED spenti
    mostra_oled("Pronto.")
    print("Sequenza completata.")

# La sequenza parte in un thread separato:
# App.run() tiene in vita l'App fino allo Stop.
threading.Thread(target=sequenza_demo, daemon=True).start()
App.run()
