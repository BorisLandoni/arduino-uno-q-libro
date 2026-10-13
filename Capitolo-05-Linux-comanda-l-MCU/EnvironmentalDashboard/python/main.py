from arduino.app_utils import App, Bridge
import math, threading
import time

def leggi_bme280():
    """Chiede all'MCU una misura del BME280 via Bridge."""
    temp = Bridge.call("bme_temperatura")
    umid = Bridge.call("bme_umidita")
    press = Bridge.call("bme_pressione")
    return temp, umid, press    # NAN se il sensore manca

def colore_da_temperatura(temp):
    """Mappa la temperatura a un colore RGB dell'anello.
    < 20 C    -> blu freddo
    20-25 C   -> verde (zona comfort)
    25-30 C   -> giallo (attenzione)
    > 30 C    -> rosso (caldo)
    """
    if temp < 20.0:
        return (0, 50, 150)      # blu
    elif temp < 25.0:
        return (0, 120, 0)       # verde
    elif temp < 30.0:
        return (180, 120, 0)     # giallo
    else:
        return (200, 0, 0)       # rosso

def aggiorna_display(temp, umid, press):
    """Aggiorna OLED e NeoPixel con i dati ambientali."""
    # Testo su due righe per il display 128x64
    testo = f"T:{temp:.1f}C U:{umid:.0f}%\nP:{press:.0f}hPa"
    Bridge.call("oled_mostra", testo)
    # Colore anello basato sulla temperatura
    r, g, b = colore_da_temperatura(temp)
    Bridge.call("neo_colore", r, g, b)
    print(f"T={temp:.1f}C U={umid:.1f}% P={press:.0f}hPa -> RGB({r},{g},{b})")

# --- Loop principale ---
def loop_display():
    """Ciclo di aggiornamento display/NeoPixel ogni 5 s,
    in thread separato."""
    Bridge.call("oled_mostra", "Dashboard\navvio...")
    Bridge.call("neo_effetto", 3)   # rotazione blu di avvio
    time.sleep(2)
    while True:
        temp, umid, press = leggi_bme280()
        if not math.isnan(temp):
            aggiorna_display(temp, umid, press)
        else:
            # BME280 non trovato: lampeggio arancione
            Bridge.call("oled_mostra", "BME280 assente")
            Bridge.call("neo_effetto", 2)
        time.sleep(5)

threading.Thread(target=loop_display, daemon=True).start()
App.run()
