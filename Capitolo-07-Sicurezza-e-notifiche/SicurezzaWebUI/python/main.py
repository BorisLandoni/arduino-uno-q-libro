# Script Python (Linux): sistema di allarme PIR completo con web UI.
# Capitolo 7 — Sicurezza e notifiche (progetto completo).
#
# Estende la versione base con tre funzionalita':
#   1. una dashboard web Flask (porta 5002) per consultare il log eventi
#      da qualsiasi browser sulla rete locale;
#   2. la modalita' armato/disarmato per sospendere le notifiche MQTT/email
#      senza interrompere il log su SQLite;
#   3. la lettura in tempo reale dello stato del PIR tramite il servizio
#      "pir_stato" esposto dall'MCU (Bridge.call).
#
# Flask gira in un thread daemon: App.run() resta nel thread principale per
# inizializzare e mantenere vivo il Bridge.

from arduino.app_utils import App, Bridge
import paho.mqtt.client as mqtt
import smtplib
import sqlite3
from email.mime.text import MIMEText
from datetime import datetime
import threading
import os
from flask import (
    Flask, jsonify, redirect, render_template_string
)
import time

# ora italiana (la scheda usa il fuso UTC)
os.environ["TZ"] = "Europe/Rome"
time.tzset()

# ── Configurazione ──────────────────────────────────────────
MQTT_BROKER = "msgpack-rpc-router"
MQTT_PORT   = 1883
MQTT_TOPIC  = "casa/allarme/pir"

EMAIL_DA    = "arduino@tuodominio.com"
EMAIL_A     = "utente@tuodominio.com"
EMAIL_SMTP  = "smtp.gmail.com"
EMAIL_PORT  = 587
EMAIL_PASS  = "password_app_gmail"

DB_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "allarme.db")
FLASK_PORTA = 5002

stato_armato = True   # True = notifiche attive


# ── Database ────────────────────────────────────────────────
def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS eventi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            tipo TEXT NOT NULL DEFAULT 'movimento'
        )
    """)
    conn.commit()
    conn.close()


def log_evento(ts):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO eventi (timestamp) VALUES (?)", (ts,)
    )
    conn.commit()
    conn.close()


def leggi_eventi(limite=20):
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT timestamp FROM eventi ORDER BY id DESC LIMIT ?",
        (limite,)
    ).fetchall()
    conn.close()
    return [r[0] for r in rows]


# ── Notifiche ───────────────────────────────────────────────
def pubblica_mqtt(ts):
    try:
        # paho-mqtt >= 2.0 richiede CallbackAPIVersion.
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        payload = f'{{"evento":"movimento","ts":"{ts}"}}'
        client.publish(MQTT_TOPIC, payload)
        client.disconnect()
        print(f"[MQTT] -> {MQTT_TOPIC}")
    except Exception as e:
        print(f"[MQTT] Errore: {e}")


def invia_email(ts):
    try:
        msg = MIMEText(
            f"Movimento alle {ts}\nSensore: PIR D2 — Arduino UNO Q"
        )
        msg['Subject'] = '[Arduino UNO Q] Allarme movimento'
        msg['From'] = EMAIL_DA
        msg['To'] = EMAIL_A
        with smtplib.SMTP(EMAIL_SMTP, EMAIL_PORT) as smtp:
            smtp.starttls()
            smtp.login(EMAIL_DA, EMAIL_PASS)
            smtp.send_message(msg)
        print(f"[EMAIL] -> {EMAIL_A}")
    except Exception as e:
        print(f"[EMAIL] Errore: {e}")


# ── Gestore evento Bridge ───────────────────────────────────
def motion_detected():
    global stato_armato
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[PIR] Movimento: {ts} | armato={stato_armato}")
    log_evento(ts)
    if stato_armato:
        pubblica_mqtt(ts)
        invia_email(ts)


# ── Template HTML ───────────────────────────────────────────
HTML = """<!DOCTYPE html>
<html lang='it'>
<head>
  <meta charset='UTF-8'>
  <meta http-equiv='refresh' content='15'>
  <title>Allarme — Arduino UNO Q</title>
  <style>
    body { font-family: sans-serif; max-width: 680px;
           margin: 36px auto; padding: 0 20px; }
    h1 { color: #340085; }
    h2 { color: #340085; font-size: 1.05em; }
    .btn { padding: 10px 24px; font-size: 1em; border: none;
           border-radius: 4px; cursor: pointer; margin-top: 8px; }
    .on { background: #c00; color: #fff; }
    .off { background: #080; color: #fff; }
    table { width: 100%; border-collapse: collapse; }
    th { background: #340085; color: #fff; padding: 8px; }
    td { padding: 8px; border-bottom: 1px solid #ddd; }
    tr:nth-child(even) { background: #f0eaff; }
    .ARMATO { color: #c00; font-weight: bold; }
    .DISARMATO { color: #080; font-weight: bold; }
  </style>
</head>
<body>
  <h1>Sistema di Allarme</h1>
  <p>PIR corrente:
    <b>{{ pir_ora }}</b> &nbsp;|&nbsp; Stato:
    <span class='{{ "ARMATO" if armato else "DISARMATO" }}'>
      {{ "ARMATO" if armato else "DISARMATO" }}
    </span>
  </p>
  <form method='post' action='{{ "/arma/off" if armato else "/arma/on" }}'>
    <button class='btn {{ "off" if armato else "on" }}' type='submit'>
      {{ "Disarma" if armato else "Arma" }}
    </button>
  </form>
  <h2>Ultimi {{ eventi|length }} eventi</h2>
  <table>
    <tr><th>#</th><th>Timestamp</th></tr>
    {% for e in eventi %}
    <tr><td>{{ loop.index }}</td><td>{{ e }}</td></tr>
    {% endfor %}
  </table>
</body></html>"""


# ── Flask ───────────────────────────────────────────────────
app_flask = Flask(__name__)


@app_flask.route("/")
def pagina():
    # pir_stato ritorna 0/1 dall'MCU; lo mappiamo a un testo leggibile.
    pir_raw = Bridge.call("pir_stato")
    pir_ora = "movimento" if pir_raw else "fermo"
    return render_template_string(
        HTML,
        armato=stato_armato,
        pir_ora=pir_ora,
        eventi=leggi_eventi(20)
    )


@app_flask.route("/arma/on", methods=["POST"])
def arma_on():
    global stato_armato
    stato_armato = True
    print("[WEB] Sistema ARMATO")
    return redirect("/")


@app_flask.route("/arma/off", methods=["POST"])
def arma_off():
    global stato_armato
    stato_armato = False
    print("[WEB] Sistema DISARMATO")
    return redirect("/")


@app_flask.route("/api/eventi")
def api_eventi():
    return jsonify(leggi_eventi(50))


@app_flask.route("/api/stato")
def api_stato():
    return jsonify({"armato": stato_armato})


def avvia_flask():
    app_flask.run(host="0.0.0.0", port=FLASK_PORTA, debug=False)


# ── Avvio ───────────────────────────────────────────────────
init_db()
Bridge.provide("motion_detected", motion_detected)

t = threading.Thread(target=avvia_flask, daemon=True)
t.start()

print(f"[SICUREZZA] Web UI: http://<IP-scheda>:{FLASK_PORTA}")
print(f"[SICUREZZA] MQTT broker: {MQTT_BROKER}:{MQTT_PORT}")
print("[SICUREZZA] Sistema attivo — in attesa di eventi PIR...")
App.run()
