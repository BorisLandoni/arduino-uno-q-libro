"""
Capitolo 14 - Progetto finale: orchestratore Linux del sistema di accessi
Script Python (gira sull'MPU, Debian Linux) per Arduino UNO Q.

E' l'intelligenza del sistema. Coordina piu' compiti in parallelo grazie al
modulo threading:
  - risponde ai messaggi Bridge ricevuti dall'MCU (movimento, UID, ambiente);
  - attiva la visione YOLOv5n solo quando il PIR segnala movimento, per non
    gravare inutilmente sulla CPU quando nessuno e' presente;
  - verifica gli UID sul database SQLite e comanda l'MCU (rele/OLED/NeoPixel);
  - registra accessi e letture ambientali su SQLite, pubblica su MQTT (Mosquitto);
  - serve la dashboard Flask sulla porta 5004.

Servizi Bridge forniti da Python (MCU -> Linux):
  movimento_rilevato()             attiva l'analisi webcam YOLOv5n
  verifica_uid(uid)                verifica su SQLite, risponde all'MCU
  dati_ambiente(temp, umid, press) logga su SQLite + MQTT

Servizi Bridge chiamati da Python (Linux -> MCU):
  risposta_accesso(nome, ok)   ok = 1 autorizzato, 0 negato
  scrivi_oled(riga1, riga2)
  imposta_neopixel(stato)      stato in {pronto, attesa, ok, ko, scan}

Il modello YOLOv5n (/home/arduino/yolov5n.onnx) e' lo stesso del Cap. 12.
Il broker MQTT Mosquitto e' quello installato nel Cap. 7 e usato nel Cap. 9.
"""

import os
import time
import sqlite3
import threading
from datetime import datetime

from arduino.app_utils import App, Bridge
from flask import Flask, jsonify, render_template

# --- Configurazione ------------------------------------------------------
DB_PATH = os.path.join(os.getcwd(), "accessi.db")
PORTA_WEB = 5004                        # dashboard Flask (coerente col testo)
MODELLO_YOLO = "/home/arduino/yolov5n.onnx"

MQTT_HOST = "localhost"                 # broker Mosquitto locale (Cap. 7)
MQTT_PORT = 1883
BASE_TOPIC = "casa/accessi"

# --- Visione YOLOv5n (import opzionali) ---------------------------------
# OpenCV e numpy servono solo per la visione: se il modello non c'e', il
# sistema funziona lo stesso (accessi RFID + ambiente), solo senza webcam.
try:
    import cv2
    import numpy as np
    VISIONE_OK = os.path.exists(MODELLO_YOLO)
except ImportError:
    VISIONE_OK = False

# --- MQTT (opzionale: se Mosquitto/paho non ci sono, si continua) --------
try:
    import paho.mqtt.client as mqtt
    mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1,
                              client_id="uno_q_accessi")
    mqtt_client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
    mqtt_client.loop_start()
    MQTT_OK = True
    print(f"MQTT connesso a {MQTT_HOST}:{MQTT_PORT}")
except Exception as e:      # broker assente o paho non installato
    MQTT_OK = False
    print(f"MQTT non disponibile ({e}); si prosegue senza notifiche MQTT")


def mqtt_pub(topic, payload):
    if MQTT_OK:
        mqtt_client.publish(f"{BASE_TOPIC}/{topic}", payload, retain=True)


# --- Database SQLite -----------------------------------------------------
def get_db():
    return sqlite3.connect(DB_PATH, timeout=10)


def init_db():
    conn = get_db()
    # Utenti autorizzati (uid in maiuscolo, senza separatori)
    conn.execute("""CREATE TABLE IF NOT EXISTS utenti(
        uid TEXT PRIMARY KEY,
        nome TEXT,
        attivo INT DEFAULT 1)""")
    # Log accessi (per la dashboard: ultimi 20)
    conn.execute("""CREATE TABLE IF NOT EXISTS log(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT,
        uid TEXT,
        nome TEXT,
        esito TEXT)""")
    # Log letture ambientali dal BME280
    conn.execute("""CREATE TABLE IF NOT EXISTS log_ambiente(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT,
        temp REAL,
        umid REAL,
        press REAL)""")
    conn.commit()
    conn.close()


# --- Servizi Bridge: MCU -> Linux ---------------------------------------
def on_movimento_rilevato():
    """Il PIR ha rilevato movimento: attiva la webcam e chiede la tessera."""
    print(f"[{datetime.now():%H:%M:%S}] Movimento rilevato")
    presente = persona_presente() if VISIONE_OK else True
    if presente:
        # Chiediamo all'MCU di invitare a passare la tessera
        Bridge.call("scrivi_oled", "Avvicina", "tessera")
        Bridge.call("imposta_neopixel", "attesa")   # giallo pulsante
    mqtt_pub("movimento", "ON")


def on_verifica_uid(uid: str):
    """Verifica reale dell'UID su SQLite e risposta all'MCU."""
    uid = uid.strip().upper()
    conn = get_db()
    riga = conn.execute(
        "SELECT nome FROM utenti WHERE uid=? AND attivo=1", (uid,)
    ).fetchone()
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if riga:
        nome, esito, ok = riga[0], "OK", 1
        print(f"[{ts}] ACCESSO OK - {uid} ({nome})")
    else:
        nome, esito, ok = "", "NEGATO", 0
        print(f"[{ts}] ACCESSO NEGATO - {uid}")

    # Registra l'evento e risponde all'MCU (che comanda rele/OLED/NeoPixel)
    conn.execute("INSERT INTO log(ts, uid, nome, esito) VALUES (?,?,?,?)",
                 (ts, uid, nome, esito))
    conn.commit()
    conn.close()

    Bridge.call("risposta_accesso", nome, ok)
    mqtt_pub("accesso", f"{esito}:{nome or uid}")


def on_dati_ambiente(temp: float, umid: float, press: float):
    """Logga la lettura BME280 su SQLite e la pubblica su MQTT."""
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_db()
    conn.execute(
        "INSERT INTO log_ambiente(ts, temp, umid, press) VALUES (?,?,?,?)",
        (ts, temp, umid, press))
    conn.commit()
    conn.close()
    mqtt_pub("ambiente/temperatura", f"{temp:.1f}")
    mqtt_pub("ambiente/umidita", f"{umid:.1f}")
    mqtt_pub("ambiente/pressione", f"{press:.1f}")


# --- Visione YOLOv5n (attivata solo su movimento) -----------------------
CLASSI_COCO_PERSONA = 0   # indice COCO della classe "person"


def persona_presente(soglia=0.50):
    """Cattura un frame dalla webcam e verifica la presenza di una persona
    con YOLOv5n (OpenCV DNN, target OpenCL Adreno 702, fallback CPU)."""
    cap = cv2.VideoCapture(0)
    ret, frame = cap.read()
    cap.release()
    if not ret:
        return False

    h, w = frame.shape[:2]
    blob = cv2.dnn.blobFromImage(frame, 1 / 255.0, (640, 640),
                                 swapRB=True, crop=False)
    _net.setInput(blob)
    output = _net.forward()  # shape: (1, 25200, 85)

    for det in output[0]:
        conf_obj = float(det[4])
        if conf_obj < soglia:
            continue
        punteggi = det[5:]
        id_cl = int(np.argmax(punteggi))       # argmax sulle 80 classi
        conf = float(punteggi[id_cl]) * conf_obj
        if id_cl == CLASSI_COCO_PERSONA and conf >= soglia:
            print(f"  Persona rilevata (conf {int(conf * 100)}%)")
            return True
    return False


_net = None
if VISIONE_OK:
    print("Caricamento YOLOv5n (OpenCV DNN, target OpenCL Adreno 702)...")
    _net = cv2.dnn.readNetFromONNX(MODELLO_YOLO)
    _net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
    if cv2.ocl.haveOpenCL():
        _net.setPreferableTarget(cv2.dnn.DNN_TARGET_OPENCL)
        print("OpenCL disponibile: inferenza su GPU Adreno 702")
    else:
        _net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
        print("OpenCL non disponibile: inferenza su CPU")
else:
    print("Visione disabilitata (modello o OpenCV assenti): "
          "il sistema procede senza webcam")


# --- Dashboard web (Flask, porta 5004) ----------------------------------
app_flask = Flask(__name__)


@app_flask.route("/")
def index():
    return render_template("dashboard.html")


@app_flask.route("/api/log")
def api_log():
    conn = get_db()
    righe = conn.execute(
        "SELECT ts, uid, nome, esito FROM log ORDER BY id DESC LIMIT 20"
    ).fetchall()
    conn.close()
    return jsonify([
        {"ts": r[0], "uid": r[1], "nome": r[2], "esito": r[3]} for r in righe
    ])


@app_flask.route("/api/ambiente")
def api_ambiente():
    conn = get_db()
    r = conn.execute(
        "SELECT temp, umid, press FROM log_ambiente ORDER BY id DESC LIMIT 1"
    ).fetchone()
    conn.close()
    if r is None:
        return jsonify({})
    return jsonify({"temp": r[0], "umid": r[1], "press": r[2]})


# --- Avvio ---------------------------------------------------------------
init_db()

Bridge.provide("movimento_rilevato", on_movimento_rilevato)
Bridge.provide("verifica_uid", on_verifica_uid)
Bridge.provide("dati_ambiente", on_dati_ambiente)

# Dashboard in thread daemon separato: non blocca App.run()
threading.Thread(
    target=lambda: app_flask.run(host="0.0.0.0", port=PORTA_WEB),
    daemon=True,
).start()
print(f"Dashboard accessi: http://localhost:{PORTA_WEB}")

App.run()
