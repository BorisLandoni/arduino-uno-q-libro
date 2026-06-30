# Script Python (Linux): dashboard web di controllo relè.
# Capitolo 6 — Automazione e domotica (controllo manuale via browser).
#
# Flask serve una pagina con due pulsanti (Accendi / Spegni) e un
# indicatore di stato aggiornato ogni 3 s via JavaScript. I comandi
# vengono inoltrati all'MCU tramite i servizi Bridge "rele_accendi" e
# "rele_spegni" esposti dallo sketch.
#
# Flask gira in un thread daemon: App.run() resta nel thread principale
# per inizializzare il Bridge (altrimenti app.run(), bloccante, lo
# impedirebbe e ogni Bridge.call() fallirebbe).

from arduino.app_utils import App, Bridge
from flask import Flask, jsonify
import threading

# -- Stato condiviso (protetto da lock) -------------------------------
stato = {"rele": False}
lock = threading.Lock()


# -- Funzioni di controllo Bridge -------------------------------------
def rele_accendi():
    """Attiva il relè via Bridge e aggiorna lo stato locale."""
    Bridge.call("rele_accendi")
    with lock:
        stato["rele"] = True


def rele_spegni():
    """Disattiva il relè via Bridge e aggiorna lo stato locale."""
    Bridge.call("rele_spegni")
    with lock:
        stato["rele"] = False


# -- Interfaccia web Flask --------------------------------------------
app = Flask(__name__)

HTML = """<!DOCTYPE html>
<html lang="it"><head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Controllo Relè — Arduino UNO Q</title>
  <style>
    body { font-family: sans-serif; background: #1a1a2e; color: #eee;
           display: flex; flex-direction: column; align-items: center;
           padding: 2rem; gap: 1rem; }
    h1 { color: #a78bfa; margin: 0; }
    .stato { font-size: 1.3rem; }
    .on { color: #34d399; font-weight: bold; }
    .off { color: #f87171; font-weight: bold; }
    button { padding: 1rem 2.5rem; font-size: 1.1rem; border: none;
             border-radius: 10px; cursor: pointer; margin: 0.3rem; }
    .btn-on { background: #059669; color: white; }
    .btn-off { background: #dc2626; color: white; }
  </style>
</head><body>
  <h1>Controllo Relè</h1>
  <div class="stato" id="s">Caricamento...</div>
  <div>
    <button class="btn-on" onclick="cmd('on')">Accendi</button>
    <button class="btn-off" onclick="cmd('off')">Spegni</button>
  </div>
  <script>
    async function aggiorna() {
      const d = await (await fetch('/stato')).json();
      document.getElementById('s').innerHTML =
        d.rele ? 'Relè: <span class="on">&#9679; ACCESO</span>'
               : 'Relè: <span class="off">&#9675; SPENTO</span>';
    }
    async function cmd(a) {
      await fetch('/cmd/' + a, { method: 'POST' });
      aggiorna();
    }
    aggiorna();
    setInterval(aggiorna, 3000);
  </script>
</body></html>"""


@app.route("/")
def index():
    return HTML


@app.route("/stato")
def get_stato():
    with lock:
        return jsonify(dict(stato))


@app.route("/cmd/<azione>", methods=["POST"])
def comando(azione):
    if azione == "on":
        rele_accendi()
    elif azione == "off":
        rele_spegni()
    return jsonify({"ok": True})


# -- Avvio -----------------------------------------------------------
# Flask in thread daemon: non blocca il thread principale.
threading.Thread(
    target=lambda: app.run(host="0.0.0.0", port=5001, threaded=True),
    daemon=True,
).start()

print("Dashboard relè disponibile su http://arduino.local:5001")

# App.run() nel thread principale: inizializza il Bridge.
App.run()
