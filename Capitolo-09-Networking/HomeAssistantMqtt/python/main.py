from arduino.app_utils import App, Bridge
import paho.mqtt.client as mqtt
import json, threading, time

# -- Configurazione ----------------------------------------------------
MQTT_HOST = "msgpack-rpc-router"  # Linux della scheda (host)
MQTT_PORT = 1883
DEVICE_ID = "arduino_uno_q"
BASE = f"casa/{DEVICE_ID}"
HA_DISC = "homeassistant"
TOPIC_RELE_STATO = f"{BASE}/attuatori/rele/stato"
TOPIC_RELE_CMD = f"{BASE}/attuatori/rele/imposta"
TOPIC_PIR = f"{BASE}/sensori/pir"

# -- Client MQTT -------------------------------------------------------
# paho-mqtt 2.x: usiamo la API v2 dei callback
# (vedi il box sulla versione di paho-mqtt)
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                     client_id=DEVICE_ID, clean_session=False)
client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
client.loop_start()

# -- MQTT Discovery ----------------------------------------------------
device_info = {
    "identifiers": [DEVICE_ID],
    "name": "Arduino UNO Q",
    "model": "ABX00173",
    "manufacturer": "Arduino"
}

def registra_sensore(id_obj, nome, topic, unita, dc):
    cfg = {
        "name": nome,
        "state_topic": topic,
        "unit_of_measurement": unita,
        "device_class": dc,
        "unique_id": f"{DEVICE_ID}_{id_obj}",
        "device": device_info
    }
    client.publish(f"{HA_DISC}/sensor/{DEVICE_ID}/{id_obj}/config",
                   json.dumps(cfg), retain=True)

def registra_switch(id_obj, nome, topic_stato, topic_cmd):
    cfg = {
        "name": nome,
        "state_topic": topic_stato,
        "command_topic": topic_cmd,
        "payload_on": "ON", "payload_off": "OFF",
        "unique_id": f"{DEVICE_ID}_{id_obj}",
        "device": device_info
    }
    client.publish(f"{HA_DISC}/switch/{DEVICE_ID}/{id_obj}/config",
                   json.dumps(cfg), retain=True)

# Registra le entità in Home Assistant
registra_sensore("temperatura", "Temperatura",
                 f"{BASE}/sensori/temperatura", "°C", "temperature")
registra_sensore("umidita", "Umidità",
                 f"{BASE}/sensori/umidita", "%", "humidity")
registra_sensore("pressione", "Pressione",
                 f"{BASE}/sensori/pressione", "hPa", "atmospheric_pressure")
registra_switch("rele", "Relè", TOPIC_RELE_STATO, TOPIC_RELE_CMD)

def registra_binary_sensor(id_obj, nome, topic, dc):
    cfg = {
        "name": nome,
        "state_topic": topic,
        "payload_on": "ON", "payload_off": "OFF",
        "device_class": dc,
        "unique_id": f"{DEVICE_ID}_{id_obj}",
        "device": device_info
    }
    client.publish(f"{HA_DISC}/binary_sensor/{DEVICE_ID}/{id_obj}/config",
                   json.dumps(cfg), retain=True)

registra_binary_sensor("pir", "Movimento", TOPIC_PIR, "motion")

# Riconnessione: ci pensa il thread di loop_start(),
# qui segnaliamo solo la disconnessione
def on_disconnect(client, userdata, flags, reason_code, properties):
    if reason_code != 0:
        print(f"MQTT disconnesso ({reason_code}), riconnessione...")

client.on_disconnect = on_disconnect

# -- Comandi da Home Assistant -----------------------------------------
def on_messaggio(client, userdata, msg):
    if msg.topic == TOPIC_RELE_CMD:
        cmd = msg.payload.decode().strip()   # "ON" o "OFF"
        Bridge.call("imposta_rele", 1 if cmd == "ON" else 0)
        client.publish(TOPIC_RELE_STATO, cmd, retain=True)

client.on_message = on_messaggio
client.subscribe(TOPIC_RELE_CMD)

# -- Ricezione dati MCU via Bridge -------------------------------------
def pubblica_sensori(temp, humi, pres):
    client.publish(f"{BASE}/sensori/temperatura", f"{temp:.1f}", retain=True)
    client.publish(f"{BASE}/sensori/umidita", f"{humi:.1f}", retain=True)
    client.publish(f"{BASE}/sensori/pressione", f"{pres:.1f}", retain=True)

Bridge.provide("pubblica_sensori", pubblica_sensori)

# Gestione evento PIR:
def movimento_rilevato():
    client.publish(TOPIC_PIR, "ON", retain=False)
    def reset():
        time.sleep(30)
        client.publish(TOPIC_PIR, "OFF", retain=True)
    threading.Thread(target=reset, daemon=True).start()

Bridge.provide("movimento_rilevato", movimento_rilevato)

App.run()
