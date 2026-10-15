from arduino.app_utils import App, Bridge
import sqlite3, threading, os, time
from flask import Flask, jsonify, render_template

# ora italiana (la scheda usa il fuso UTC)
os.environ["TZ"] = "Europe/Rome"
time.tzset()

DB_PATH = os.path.join(os.getcwd(), 'accessi.db')
app_flask = Flask(__name__)

def get_db():
    return sqlite3.connect(DB_PATH, timeout=10)

def init_db():
    conn = get_db()
    conn.execute('CREATE TABLE IF NOT EXISTS utenti('
                 'uid TEXT PRIMARY KEY, nome TEXT, attivo INT DEFAULT 1)')
    conn.execute('CREATE TABLE IF NOT EXISTS log('
                 'id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, '
                 'nome TEXT, uid TEXT, esito TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS log_ambiente('
                 'id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, '
                 'temp REAL, umid REAL, press REAL)')
    conn.commit(); conn.close()

# --- Funzioni di supporto (non riportate nel Listato 14.2) ---------------
# mqtt_pubblica() e persona_presente() sono le due funzioni descritte nel
# box "Le funzioni di supporto" del capitolo.
import json
from arduino.app_bricks.video_objectdetection import VideoObjectDetection

# MQTT: il broker Mosquitto della scheda (installato nel Cap. 7, in ascolto
# in rete come nel Cap. 9). Dal container dell'App "localhost" e' il container
# stesso: la scheda si raggiunge come msgpack-rpc-router.
MQTT_HOST = 'msgpack-rpc-router'
MQTT_PORT = 1883

try:
    import paho.mqtt.client as mqtt

    def mqtt_connesso(client, userdata, flags, reason_code, properties):
        print(f'MQTT connesso a {MQTT_HOST}:{MQTT_PORT} ({reason_code})')

    mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                              client_id='uno_q_accessi')
    mqtt_client.on_connect = mqtt_connesso
    # connessione e riconnessione automatica in background: se il broker
    # non c'e' ancora, il sistema funziona lo stesso e riprova da solo
    mqtt_client.connect_async(MQTT_HOST, MQTT_PORT, keepalive=60)
    mqtt_client.loop_start()
    MQTT_OK = True
except Exception as e:
    MQTT_OK = False
    print(f'MQTT non disponibile ({e}): si prosegue senza notifiche')

def mqtt_pubblica(topic, dati):
    # Pubblica un dizionario in formato JSON (accessi/log, accessi/ambiente)
    if MQTT_OK:
        mqtt_client.publish(topic, json.dumps(dati))

# Visione: il Brick Video Object Detection (arduino:video_object_detection
# in app.yaml) analizza di continuo la prima webcam USB con il modello
# YoloX-Nano (80 classi COCO), che App Lab fornisce gia' pronto. A noi
# interessa solo la classe "person": ricordiamo quando e' stata vista
# l'ultima volta. Senza webcam App Lab non avvia l'App
# ("No Camera Device Found"). App.run() avvia anche il Brick.
SOGLIA_PERSONA = 0.5      # confidenza minima (50%)
FINESTRA_PERSONA = 5      # s: una persona vista negli ultimi 5 s conta come presente
ultima_persona = 0.0

def on_rilevamenti(rilevamenti: dict):
    # rilevamenti = {"person": [{"confidence": 0.87,
    #                            "bounding_box_xyxy": (x1, y1, x2, y2)}, ...], ...}
    global ultima_persona
    if rilevamenti.get('person'):
        ultima_persona = time.time()

rilevatore = VideoObjectDetection(confidence=SOGLIA_PERSONA)
rilevatore.on_detect_all(on_rilevamenti)

def persona_presente():
    return time.time() - ultima_persona < FINESTRA_PERSONA
# --- fine delle funzioni di supporto -------------------------------------

# --- Servizi Python chiamati dall'MCU (MCU->Linux) ---

def on_movimento_rilevato():
    # Il Brick ha visto una persona negli ultimi secondi?
    if persona_presente():
        Bridge.notify('scrivi_oled', 'Avvicina', 'tessera')
        Bridge.notify('imposta_neopixel', 'attesa')

def on_verifica_uid(uid: str):
    uid = uid.strip().upper()
    conn = get_db()
    row = conn.execute('SELECT nome FROM utenti '
                       'WHERE uid=? AND attivo=1', (uid,)).fetchone()
    ts = time.strftime('%Y-%m-%d %H:%M:%S')
    if row:
        nome, esito = row[0], 'OK'
        print(f'[{ts}] ACCESSO OK - {uid} ({nome})')
        Bridge.notify('risposta_accesso', nome, 1)
    else:
        nome, esito = '', 'NEGATO'
        print(f'[{ts}] ACCESSO NEGATO - {uid}')
        Bridge.notify('risposta_accesso', '', 0)
    conn.execute('INSERT INTO log(ts, nome, uid, esito) VALUES(?,?,?,?)',
                 (ts, nome, uid, esito))
    conn.commit(); conn.close()
    mqtt_pubblica('accessi/log', {'uid': uid, 'nome': nome, 'esito': esito})

def on_dati_ambiente(temp: float, umid: float, press: float):
    ts = time.strftime('%Y-%m-%d %H:%M:%S')
    conn = get_db()
    conn.execute('INSERT INTO log_ambiente(ts, temp, umid, press) '
                 'VALUES(?,?,?,?)', (ts, temp, umid, press))
    conn.commit(); conn.close()
    mqtt_pubblica('accessi/ambiente',
                  {'temp': temp, 'umid': umid, 'press': press})

# --- Route della dashboard Flask ---

@app_flask.route('/')
def home():
    return render_template('dashboard.html')

@app_flask.route('/api/log')
def api_log():
    conn = get_db()
    rows = conn.execute('SELECT ts, nome, uid, esito FROM log '
                        'ORDER BY id DESC LIMIT 20').fetchall()
    conn.close()
    return jsonify([{'ts': r[0], 'nome': r[1],
                     'uid': r[2], 'esito': r[3]} for r in rows])

@app_flask.route('/api/ambiente')
def api_ambiente():
    conn = get_db()
    r = conn.execute('SELECT temp, umid, press FROM log_ambiente '
                     'ORDER BY id DESC LIMIT 1').fetchone()
    conn.close()
    if not r:
        return jsonify({})
    return jsonify({'temp': r[0], 'umid': r[1], 'press': r[2]})

init_db()
Bridge.provide('movimento_rilevato', on_movimento_rilevato)
Bridge.provide('verifica_uid', on_verifica_uid)
Bridge.provide('dati_ambiente', on_dati_ambiente)

threading.Thread(
    target=lambda: app_flask.run(host='0.0.0.0', port=5004),
    daemon=True).start()

App.run()
