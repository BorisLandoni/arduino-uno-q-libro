# Script Python (Linux): domotica integrata.
# Capitolo 6 — Automazione e domotica (progetto completo).
#
# Unisce in un'unica App:
#   - controllo manuale via web (pulsanti Accendi / Spegni),
#   - automazione a soglie su un thread separato (modo AUTO),
#   - commutazione tra le due modalita' con un click.
#
# In modo AUTO un thread interroga ogni 10 s il database SQLite del
# Cap. 4 (App "iot_ambientale"), legge l'ultima temperatura del BME280 e
# comanda il relè con isteresi: ON sopra SOGLIA_ON, OFF sotto SOGLIA_OFF.
# In modo MANUALE il thread continua a girare ma non agisce: comanda
# l'utente dalla dashboard.
#
# Flask e il thread di automazione girano in thread daemon; App.run()
# resta nel thread principale per inizializzare il Bridge.

from arduino.app_utils import App, Bridge
from flask import Flask, jsonify
import sqlite3
import threading
import time
import os

# -- Configurazione ---------------------------------------------------
# Percorso del DB SQLite generato dall'App "iot_ambientale" del Cap. 4.
DB_PATH = os.path.expanduser("~/ArduinoApps/iot_ambientale/dati.db")
SOGLIA_ON = 28.0    # °C: sopra -> relè ON (es. attiva ventilatore)
SOGLIA_OFF = 24.0   # °C: sotto -> relè OFF (isteresi 4 °C)
PORTA = 5001        # porta del server web Flask

# -- Stato condiviso (protetto da lock) -------------------------------
stato = {
    "rele": False,      # stato fisico del relè
    "modo": "manuale",  # "manuale" o "auto"
    "temp": None,       # ultima temperatura letta
    "ts": "—",          # timestamp ultima lettura
}
# RLock rientrante: il thread di automazione tiene il lock per tutta la
# logica decisionale e chiama rele_accendi()/rele_spegni(), che a loro
# volta riacquisiscono il lock per aggiornare stato["rele"].
lock = threading.RLock()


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


# -- Thread automazione termica ---------------------------------------
def loop_automatico():
    """Legge SQLite e controlla il relè in base alle soglie (isteresi)."""
    while True:
        with lock:
            modo = stato["modo"]

        if modo == "auto":
            try:
                con = sqlite3.connect(DB_PATH)
                cur = con.cursor()
                cur.execute("""
                    SELECT temperatura, timestamp
                    FROM misurazioni
                    ORDER BY id DESC
                    LIMIT 1
                """)
                riga = cur.fetchone()
                con.close()

                if riga:
                    temp, ts = riga
                    # Tutta la logica condizionale resta dentro il lock:
                    # lettura, decisione e comando sono atomici rispetto
                    # agli altri thread (fix race condition).
                    with lock:
                        stato["temp"] = temp
                        stato["ts"] = ts
                        attuale = stato["rele"]
                        if temp > SOGLIA_ON and not attuale:
                            rele_accendi()
                            print(f"[AUTO] T={temp:.1f}°C > {SOGLIA_ON}°C → ON")
                        elif temp < SOGLIA_OFF and attuale:
                            rele_spegni()
                            print(f"[AUTO] T={temp:.1f}°C < {SOGLIA_OFF}°C → OFF")

            except Exception as e:
                print(f"[AUTO] Errore SQLite: {e}")

        time.sleep(10)


# -- Interfaccia web Flask --------------------------------------------
app = Flask(__name__)


@app.route("/")
def index():
    return """<!DOCTYPE html>
<html lang="it"><head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Domotica — Arduino UNO Q</title>
  <style>
    body { font-family: sans-serif; background: #1a1a2e; color: #eee;
           display: flex; flex-direction: column; align-items: center;
           padding: 2rem; gap: 0.8rem; }
    h1 { color: #a78bfa; }
    .info { font-size: 1.1rem; }
    .on { color: #34d399; font-weight: bold; }
    .off { color: #f87171; font-weight: bold; }
    .auto { color: #fbbf24; font-weight: bold; }
    button { padding: 0.8rem 2rem; font-size: 1rem; border: none;
             border-radius: 8px; cursor: pointer; margin: 0.3rem; }
    .g { background: #059669; color: white; }
    .r { background: #dc2626; color: white; }
    .v { background: #7c3aed; color: white; }
    .s { background: #374151; color: white; }
  </style>
</head><body>
  <h1>Domotica — Arduino UNO Q</h1>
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
        ? '<span class="on">&#9679; ACCESO</span>'
        : '<span class="off">&#9675; SPENTO</span>';
      const ms = d.modo === "auto"
        ? '<span class="auto">AUTO</span>'
        : 'MANUALE';
      const ts = d.temp !== null
        ? ` | T: ${d.temp.toFixed(1)} °C` : "";
      document.getElementById("st").innerHTML =
        `Relè: ${rs} | Modo: ${ms}${ts}`;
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
        with lock:
            stato["modo"] = "manuale"
        rele_accendi()
    elif azione == "off":
        with lock:
            stato["modo"] = "manuale"
        rele_spegni()
    elif azione == "auto":
        with lock:
            stato["modo"] = "auto"
        print("[WEB] Modalità AUTO attivata")
    elif azione == "manuale":
        with lock:
            stato["modo"] = "manuale"
        print("[WEB] Modalità MANUALE attivata")
    return jsonify({"ok": True})


# -- Avvio -----------------------------------------------------------
# Thread automazione termica (daemon).
threading.Thread(target=loop_automatico, daemon=True).start()

# Flask in thread daemon: non blocca il thread principale.
threading.Thread(
    target=lambda: app.run(host="0.0.0.0", port=PORTA, threaded=True),
    daemon=True,
).start()

print(f"[DOMOTICA] Web UI: http://arduino.local:{PORTA}")
print(f"[DOMOTICA] Soglie: ON={SOGLIA_ON}°C / OFF={SOGLIA_OFF}°C")

# App.run() nel thread principale: inizializza il Bridge.
App.run()
