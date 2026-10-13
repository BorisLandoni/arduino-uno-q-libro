import threading
from flask import Flask, render_template, jsonify
from arduino.app_utils import App, Bridge

app = Flask(__name__)

# Dati sensore condivisi tra Bridge e Flask
dati = {"temperatura": 0.0, "umidita": 0.0, "pressione": 0.0}

# Callback Bridge: l'MCU chiama questa funzione
def aggiorna_dati(temp, umid, press):
    dati["temperatura"] = round(float(temp), 1)
    dati["umidita"]     = round(float(umid), 1)
    dati["pressione"]   = round(float(press), 1)
    print(f"BME280: {dati}")

Bridge.provide("aggiorna_dati", aggiorna_dati)

# Route Flask: pagina principale
@app.route("/")
def index():
    return render_template("dashboard.html")

# Route Flask: dati JSON per aggiornamento live
@app.route("/api/dati")
def api_dati():
    return jsonify(dati)

# Avvia Flask (bloccante) in un thread daemon
threading.Thread(
    target=lambda: app.run(host="0.0.0.0", port=5000),
    daemon=True
).start()

App.run()
