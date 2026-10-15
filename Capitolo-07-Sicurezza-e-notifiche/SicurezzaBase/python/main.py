# Script Python (Linux): gestione base dell'evento PIR.
# Capitolo 7 — Sicurezza e notifiche (versione base).
#
# Registra il gestore "motion_detected" che lo sketch MCU invoca via
# Bridge.notify() quando il sensore PIR rileva un movimento. Ad ogni evento
# esegue tre azioni di notifica:
#   1. log su database SQLite (allarme.db);
#   2. pubblicazione di un messaggio JSON sul broker MQTT locale (mosquitto);
#   3. invio di una email di notifica via SMTP.
#
# smtplib e sqlite3 sono nella libreria standard di Python; l'unica
# dipendenza esterna e' paho-mqtt (vedi requirements.txt).

from arduino.app_utils import App, Bridge
import paho.mqtt.client as mqtt
import smtplib
import sqlite3
from email.mime.text import MIMEText
from datetime import datetime
import os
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


def log_evento(timestamp):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO eventi (timestamp) VALUES (?)",
        (timestamp,)
    )
    conn.commit()
    conn.close()
    print(f"[LOG] {timestamp}")


# ── MQTT ────────────────────────────────────────────────────
def pubblica_mqtt(timestamp):
    try:
        # paho-mqtt >= 2.0 richiede CallbackAPIVersion.
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        payload = (
            f'{{"evento":"movimento",'
            f'"timestamp":"{timestamp}"}}'
        )
        client.publish(MQTT_TOPIC, payload)
        client.disconnect()
        print(f"[MQTT] -> {MQTT_TOPIC}")
    except Exception as e:
        print(f"[MQTT] Errore: {e}")


# ── Email ───────────────────────────────────────────────────
def invia_email(timestamp):
    try:
        testo = (
            f"Movimento rilevato alle {timestamp}\n\n"
            f"Dispositivo : Arduino UNO Q\n"
            f"Sensore : PIR (pin D2)"
        )
        msg = MIMEText(testo)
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
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n[ALLARME] Movimento alle {timestamp}")
    log_evento(timestamp)
    pubblica_mqtt(timestamp)
    invia_email(timestamp)


# ── Avvio ───────────────────────────────────────────────────
init_db()
Bridge.provide("motion_detected", motion_detected)
print("[SICUREZZA] Sistema attivo — in attesa di eventi PIR...")
App.run()
