# Script Python (Linux): dashboard ambientale con indicatori luminosi
# Capitolo 5 — Linux comanda l'MCU (pattern Linux -> MCU).
#
# Legge periodicamente l'ultimo dato dal database SQLite del Cap. 4
# (IoT ambientale), lo mostra sull'OLED e usa l'anello NeoPixel come
# indicatore visivo di stato. Lo sketch MCU resta identico a quello
# dell'esempio dimostrativo: espone oled_mostra/neo_colore/neo_effetto.
#
# FIX DI REVISIONE (rif. cap5_code.md):
#   1) Il ciclo periodico gira in un thread daemon e App.run() e'
#      l'ultima istruzione del thread principale (gia' corretto nella
#      versione estratta: niente App.run() irraggiungibile dopo while).
#   2) Allineamento prosa/codice: il testo prometteva un "blu pulsante
#      se l'umidita' e' eccessiva" che il codice non implementava (la
#      mappa colore usava solo la temperatura). Qui aggiungiamo in
#      aggiorna_display() un controllo sull'umidita' che lancia
#      l'effetto pulsante blu (neo_effetto 3) oltre una soglia, cosi'
#      il comportamento corrisponde alla descrizione.

import os
import time
import sqlite3
import threading
from arduino.app_utils import App, Bridge

# --- Configurazione ---
# Database creato dal Cap. 4 (IoT ambientale). Usa l'utente 'arduino',
# non /root/. Lo sketch del Cap. 4 deve popolare il DB con le letture BME280.
DB_PATH = os.path.expanduser("~/ArduinoApps/iot_ambientale/dati.db")

INTERVALLO_S = 5        # periodo di aggiornamento del display
UMID_SOGLIA = 70.0      # oltre questa umidita' (%) -> indicatore blu pulsante


def leggi_ultimo_dato():
    """Legge l'ultima riga dalla tabella misurazioni in SQLite.
    Restituisce (temp, umid, press, timestamp) oppure None."""
    try:
        con = sqlite3.connect(DB_PATH)
        cur = con.cursor()
        cur.execute("""
            SELECT temperatura, umidita, pressione, timestamp
            FROM misurazioni
            ORDER BY id DESC LIMIT 1
        """)
        riga = cur.fetchone()
        con.close()
        return riga  # (temp, umid, press, timestamp)
    except Exception as e:
        print(f"Errore DB: {e}")
        return None


def colore_da_temperatura(temp):
    """Mappa la temperatura a un colore RGB dell'anello.
    < 20 C  -> blu freddo
    20-25 C -> verde (zona comfort)
    25-30 C -> giallo (attenzione)
    > 30 C  -> rosso (caldo)
    """
    if temp < 20.0:
        return (0, 50, 150)    # blu
    elif temp < 25.0:
        return (0, 120, 0)     # verde
    elif temp < 30.0:
        return (180, 120, 0)   # giallo
    else:
        return (200, 0, 0)     # rosso


def aggiorna_display(dato):
    """Aggiorna OLED e NeoPixel con i dati ambientali."""
    temp, umid, press, ts = dato

    # Testo su due righe per il display 128x64
    testo = f"T:{temp:.1f}C U:{umid:.0f}%\nP:{press:.0f}hPa"
    Bridge.call("oled_mostra", testo)

    if umid >= UMID_SOGLIA:
        # Umidita' eccessiva: indicatore blu pulsante (rotazione blu).
        # Ha priorita' sulla mappa temperatura -> colore.
        Bridge.call("neo_effetto", 3)
        print(f"[{ts}] T={temp:.1f} C U={umid:.1f}% -> "
              f"umidita' alta: blu pulsante")
    else:
        # Colore anello basato sulla temperatura
        r, g, b = colore_da_temperatura(temp)
        Bridge.call("neo_colore", r, g, b)
        print(f"[{ts}] T={temp:.1f} C U={umid:.1f}% -> RGB({r},{g},{b})")


def loop_display():
    """Ciclo di aggiornamento display/NeoPixel ogni 5 s — in thread separato."""
    Bridge.call("oled_mostra", "Dashboard\navvio...")
    Bridge.call("neo_effetto", 3)  # rotazione blu avvio
    time.sleep(2)

    while True:
        dato = leggi_ultimo_dato()
        if dato:
            aggiorna_display(dato)
        else:
            # Nessun dato disponibile: lampeggio arancione
            Bridge.call("oled_mostra", "Attesa dati...")
            Bridge.call("neo_effetto", 2)
        time.sleep(INTERVALLO_S)


# Il loop gira in background (daemon): termina con l'app.
# App.run() avvia il Bridge e resta in ultima riga del thread principale.
threading.Thread(target=loop_display, daemon=True).start()
App.run()
