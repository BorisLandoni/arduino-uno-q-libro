from arduino.app_utils import App, Bridge
from flask import Flask, jsonify
import math, threading, time
import os

# ora italiana (la scheda usa il fuso UTC)
os.environ["TZ"] = "Europe/Rome"
time.tzset()

SOGLIA_ON  = 28.0   # gradi C: sopra -> rele ON (es. attiva ventilatore)
SOGLIA_OFF = 24.0   # gradi C: sotto -> rele OFF (isteresi 4 gradi C)

# -- Stato condiviso -----------------------------------------
stato = {
    "rele": False,        # stato fisico
    "modo": "manuale",    # "manuale" o "auto"
    "temp": None,         # ultima temperatura letta
    "ts":   "-",          # ora dell'ultima lettura
}
lock = threading.RLock()

# -- Controllo Bridge ----------------------------------------
def rele_accendi():
    Bridge.call("rele_accendi")
    with lock: stato["rele"] = True

def rele_spegni():
    Bridge.call("rele_spegni")
    with lock: stato["rele"] = False

# -- Thread automazione --------------------------------------
def loop_automatico():
    """Misura la temperatura e controlla il rele con le soglie."""
    while True:
        try:
            temp = Bridge.call("misura")   # gradi C, NaN senza sensore
        except Exception as e:
            print(f"[AUTO] Errore Bridge: {e}")
            temp = math.nan
        if math.isnan(temp):
            print("[AUTO] Temperatura non disponibile")
        else:
            with lock:
                stato["temp"] = temp
                stato["ts"]   = time.strftime("%H:%M:%S")
                attuale = stato["rele"]
                if stato["modo"] == "auto":
                    if temp > SOGLIA_ON and not attuale:
                        rele_accendi()
                        print(f"[AUTO] T={temp:.1f} C > {SOGLIA_ON} -> ON")
                    elif temp < SOGLIA_OFF and attuale:
                        rele_spegni()
                        print(f"[AUTO] T={temp:.1f} C < {SOGLIA_OFF} -> OFF")
        time.sleep(10)

# -- Interfaccia web: comandi manuali e modalita AUTO --------
app = Flask(__name__)

@app.route("/")
def index():
    return """<!DOCTYPE html>
<html lang="it"><head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Domotica - Arduino UNO Q</title>
<style>
  body { font-family: sans-serif; background: #1a1a2e; color: #eee;
         display: flex; flex-direction: column; align-items: center;
         padding: 2rem; gap: 0.8rem; }
  h1 { color: #a78bfa; }
  .info { font-size: 1.1rem; }
  .on   { color: #34d399; font-weight: bold; }
  .off  { color: #f87171; font-weight: bold; }
  .auto { color: #fbbf24; font-weight: bold; }
  button { padding: 0.8rem 2rem; font-size: 1rem; border: none;
           border-radius: 8px; cursor: pointer; margin: 0.3rem; }
  .g { background: #059669; color: white; }
  .r { background: #dc2626; color: white; }
  .v { background: #7c3aed; color: white; }
  .s { background: #374151; color: white; }
</style>
</head><body>
<h1>Domotica - Arduino UNO Q</h1>
<div class="info" id="st">Caricamento...</div>
<div>
  <button class="g" onclick="cmd('on')">Accendi</button>
  <button class="r" onclick="cmd('off')">Spegni</button>
</div>
<div>
  <button class="v" onclick="cmd('auto')">Modo AUTO</button>
  <button class="s" onclick="cmd('manuale')">Modo MANUALE</button>
</div>
<script>
async function aggiorna() {
  const d = await (await fetch('/stato')).json();
  const rs = d.rele
    ? '<span class="on">ACCESO</span>'
    : '<span class="off">SPENTO</span>';
  const ms = d.modo === "auto"
    ? '<span class="auto">AUTO</span>'
    : 'MANUALE';
  const ts = d.temp !== null
    ? ` | T: ${d.temp.toFixed(1)} C` : "";
  document.getElementById("st").innerHTML =
    `Rele: ${rs} | Modo: ${ms}${ts}`;
}
async function cmd(a) {
  await fetch('/cmd/' + a, { method: 'POST' });
  aggiorna();
}
aggiorna();
setInterval(aggiorna, 3000);
</script>
</body></html>"""

@app.route("/stato")
def get_stato():
    with lock:
        return jsonify(dict(stato))

@app.route("/cmd/<azione>", methods=["POST"])
def comando(azione):
    if azione == "on":
        with lock: stato["modo"] = "manuale"
        rele_accendi()
    elif azione == "off":
        with lock: stato["modo"] = "manuale"
        rele_spegni()
    elif azione == "auto":
        with lock: stato["modo"] = "auto"
    elif azione == "manuale":
        with lock: stato["modo"] = "manuale"
    return jsonify({"ok": True})

# Avvia thread automazione e server web
threading.Thread(target=loop_automatico, daemon=True).start()
threading.Thread(
    target=lambda: app.run(host="0.0.0.0", port=5001, threaded=True),
    daemon=True).start()

App.run()
