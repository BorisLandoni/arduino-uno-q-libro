# ============================================================
# App Python (Linux) — Dashboard kiosk fullscreen (Capitolo 11)
#
# Tre compiti:
#   1. ricevere i dati del BME280 dal Bridge (callback dall'MCU);
#   2. servirli su una pagina web Flask (porta 5000) + endpoint JSON;
#   3. avviare Chromium in modalita' kiosk sul monitor HDMI locale.
#
# Flask gira in un thread daemon separato, cosi' non blocca il
# Bridge: App.run() resta raggiungibile nel thread principale.
# Chromium viene lanciato solo dopo aver verificato che il server
# Flask risponda (poll su http://localhost:5000), invece di un
# ritardo fisso: piu' robusto se Flask impiega qualche secondo.
# ============================================================

import subprocess
import threading
import time
import urllib.request

from flask import Flask, render_template, jsonify
from arduino.app_utils import App, Bridge

app = Flask(__name__)

# Dati sensore condivisi tra Bridge e Flask
dati = {"temperatura": 0.0, "umidita": 0.0, "pressione": 0.0}


# Callback Bridge: l'MCU invia qui i valori del BME280
def aggiorna_dati(temp, umid, press):
    dati["temperatura"] = round(float(temp), 1)
    dati["umidita"] = round(float(umid), 1)
    dati["pressione"] = round(float(press), 1)
    print(f"BME280: {dati}")


Bridge.provide("aggiorna_dati", aggiorna_dati)


# Route Flask: pagina principale (template fullscreen)
@app.route("/")
def index():
    return render_template("dashboard.html")


# Route Flask: dati JSON per l'aggiornamento live via fetch()
@app.route("/api/dati")
def api_dati():
    return jsonify(dati)


def attendi_flask(url="http://localhost:5000", tentativi=30):
    """Attende che il server Flask risponda, invece di un sleep fisso."""
    for _ in range(tentativi):
        try:
            urllib.request.urlopen(url, timeout=1)
            return True
        except Exception:
            time.sleep(0.5)
    return False


def avvia_chromium():
    # Aspetta che Flask sia effettivamente pronto prima di aprire il browser
    attendi_flask()
    # DISPLAY=:0 indica il monitor HDMI locale, indispensabile quando
    # il comando parte da un processo in background senza sessione grafica.
    subprocess.Popen([
        "bash", "-c",
        "DISPLAY=:0 chromium-browser --kiosk "
        "--no-sandbox --disable-infobars "
        "--disable-session-crashed-bubble "
        "--disable-translate --noerrdialogs "
        "http://localhost:5000"
    ])


# Avvia Chromium in background (thread daemon)
threading.Thread(target=avvia_chromium, daemon=True).start()

# Avvia Flask in un thread daemon separato: non deve bloccare il Bridge
threading.Thread(
    target=lambda: app.run(host="0.0.0.0", port=5000),
    daemon=True,
).start()

# App.run() gestisce il Bridge nel thread principale (bloccante)
App.run()
