# ============================================================
# Script Python (Linux) — IoT ambientale (Capitolo 4)
#
# Riceve dall'MCU, via Bridge, le misurazioni del BME280
# (temperatura, umidita', pressione), le persiste in un database
# SQLite e le pubblica su una web dashboard Flask con grafici
# live (Chart.js) accessibile da qualsiasi browser della rete
# locale, sulla porta 5000.
#
# Servizio Bridge: Bridge.provide("dati_sensore", dati_sensore)
#   <- lato MCU: Bridge.call("dati_sensore", temp, umid, press)
#
# sqlite3 e datetime sono nella libreria standard di Python;
# l'unica dipendenza esterna e' flask (vedi requirements.txt).
# ============================================================

import sqlite3
import datetime
import threading
from flask import Flask, jsonify, render_template_string
from arduino.app_utils import App, Bridge

DB_PATH = "/home/arduino/ambiente.db"

app_flask = Flask(__name__)

# ── HTML della dashboard ─────────────────────────────────────
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="it">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Arduino UNO Q — Dati ambientali</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <style>
    body { font-family: sans-serif; background: #1a1a2e; color: #eee; margin: 0; padding: 20px; }
    h1 { color: #a78bfa; }
    .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
    .card { background: #16213e; border-radius: 12px; padding: 16px; }
    canvas { max-height: 180px; }
  </style>
</head>
<body>
  <h1>&#127777; Monitoraggio ambientale — Arduino UNO Q</h1>
  <div class="grid">
    <div class="card"><canvas id="cT"></canvas></div>
    <div class="card"><canvas id="cU"></canvas></div>
    <div class="card"><canvas id="cP"></canvas></div>
  </div>
  <script>
    const charts = {};
    function mkChart(id, label, color) {
      charts[id] = new Chart(document.getElementById(id), {
        type: "line",
        data: { labels: [], datasets: [{ label, borderColor: color,
          data: [], tension: 0.4, pointRadius: 2 }] },
        options: { animation: false, plugins: { legend: { labels: { color: "#eee" } } },
          scales: { x: { ticks: { color: "#aaa", maxTicksLimit: 6 } },
            y: { ticks: { color: "#aaa" } } } }
      });
    }
    mkChart("cT", "Temperatura (°C)", "#f87171");
    mkChart("cU", "Umidità (%)", "#60a5fa");
    mkChart("cP", "Pressione (hPa)", "#a78bfa");

    async function update() {
      const r = await fetch("/api/dati");
      const d = await r.json();
      ["cT", "cU", "cP"].forEach((id, i) => {
        const key = ["temp", "umidita", "pressione"][i];
        charts[id].data.labels = d.map(x => x.ts.slice(11, 19));
        charts[id].data.datasets[0].data = d.map(x => x[key]);
        charts[id].update();
      });
    }
    update();
    setInterval(update, 30000);  // aggiornamento ogni 30 secondi
  </script>
</body>
</html>
"""


# ── Database SQLite ──────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS misurazioni (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            temp REAL,
            umidita REAL,
            pressione REAL
        )
    """)
    conn.commit()
    conn.close()


# ── Bridge receiver: persiste le misurazioni ─────────────────
def dati_sensore(temperatura, umidita, pressione):
    ts = datetime.datetime.now().isoformat()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO misurazioni (timestamp, temp, umidita, pressione)"
        " VALUES (?, ?, ?, ?)",
        (ts, temperatura, umidita, pressione)
    )
    conn.commit()
    conn.close()
    print(f"[{ts}] T={temperatura:.1f}°C U={umidita:.1f}% P={pressione:.1f} hPa")


# ── Endpoint Flask ───────────────────────────────────────────
@app_flask.route("/")
def index():
    return render_template_string(DASHBOARD_HTML)


@app_flask.route("/api/dati")
def api_dati():
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT timestamp, temp, umidita, pressione"
        " FROM misurazioni ORDER BY id DESC LIMIT 50"
    ).fetchall()
    conn.close()
    # Ordine cronologico per i grafici
    rows.reverse()
    return jsonify([
        {"ts": r[0], "temp": r[1], "umidita": r[2], "pressione": r[3]}
        for r in rows
    ])


# ── Avvio Flask in un thread separato ────────────────────────
def avvia_flask():
    app_flask.run(host="0.0.0.0", port=5000, use_reloader=False)


init_db()
Bridge.provide("dati_sensore", dati_sensore)

flask_thread = threading.Thread(target=avvia_flask, daemon=True)
flask_thread.start()

print("Dashboard disponibile su http://<IP-del-Q>:5000")
App.run()
