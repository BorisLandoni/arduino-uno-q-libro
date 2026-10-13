# Hub domotico — Home Assistant via MQTT Discovery (Cap. 9)

Trasforma Arduino UNO Q in un **hub domotico** che si integra con **Home Assistant**
tramite **MQTT Discovery**: la scheda si auto-registra come dispositivo
"Arduino UNO Q" con cinque entità (tre sensori ambientali dal BME280, un
binary_sensor di movimento dal PIR, e uno switch per il relè), tutto **bidirezionale**.

L'MCU (STM32U585) legge il sensore e comanda l'hardware; il lato Linux (Python)
parla MQTT con il broker **Mosquitto** locale e con Home Assistant. Il networking
(Wi-Fi 5 / Bluetooth 5.1 del modulo Qualcomm WCBN3536A) passa interamente
dall'MPU Linux.

Il capitolo costruisce il progetto in due passi: la versione base (BME280 +
relè) e il **progetto completo**, che aggiunge il PIR (`binary_sensor`), la
riconnessione automatica MQTT e il timer di auto-reset del PIR. In questa app è
inclusa la versione **completa**.

## Architettura

```
BME280 --I2C--> MCU --Bridge.call("pubblica_sensori")--> Linux --MQTT publish--> Mosquitto --> Home Assistant
 PIR  --IRQ-->  MCU --Bridge.call("movimento_rilevato")-> Linux --MQTT publish-->
Rele  <--------  MCU <--Bridge.call("imposta_rele")------ Linux <--MQTT cmd------ Mosquitto <-- Home Assistant
```

Flusso bidirezionale:
- **Sensori (MCU → HA):** ogni 30 s l'MCU misura BME280 e chiama
  `Bridge.call("pubblica_sensori", temp, humi, pres)`; Python ripubblica i tre
  valori su `casa/arduino_uno_q/sensori/...` (retained).
- **PIR (MCU → HA):** l'ISR su D2 segnala il movimento; l'MCU chiama
  `Bridge.call("movimento_rilevato")`; Python pubblica `ON` sul topic PIR e, dopo
  30 s, riporta `OFF` (timer in un thread daemon).
- **Relè (HA → MCU):** dallo switch in HA, Mosquitto consegna `ON`/`OFF` sul topic
  comando; il callback `on_messaggio` chiama `Bridge.call("imposta_rele", 1|0)` e
  l'MCU aziona fisicamente il relè (modulo attivo alto: `HIGH` = relè eccitato).
  Il servizio `imposta_rele` è registrato con `Bridge.provide_safe()`, che lo
  esegue nel contesto del `loop()` perché usa `digitalWrite()`.

## Servizi Bridge (MCU ↔ Python)

| Nome servizio        | Definito da | Chiamato da | Scopo                                  |
|----------------------|-------------|-------------|----------------------------------------|
| `pubblica_sensori`   | Python      | MCU         | Invia temp/umidità/pressione a Linux   |
| `movimento_rilevato` | Python      | MCU         | Notifica un evento PIR a Linux         |
| `imposta_rele`       | MCU         | Python      | Riceve il comando ON/OFF per il relè   |

I nomi combaciano esattamente tra `sketch/sketch.ino` e `python/main.py`.

## Topic MQTT

| Entità      | Tipo HA        | Topic stato                                   | Topic cmd                                     |
|-------------|----------------|-----------------------------------------------|-----------------------------------------------|
| Temperatura | sensor         | `casa/arduino_uno_q/sensori/temperatura`      | —                                             |
| Umidità     | sensor         | `casa/arduino_uno_q/sensori/umidita`          | —                                             |
| Pressione   | sensor         | `casa/arduino_uno_q/sensori/pressione`        | —                                             |
| Relè        | switch         | `casa/arduino_uno_q/attuatori/rele/stato`     | `casa/arduino_uno_q/attuatori/rele/imposta`   |
| PIR         | binary_sensor  | `casa/arduino_uno_q/sensori/pir`              | —                                             |

I messaggi di Discovery (`homeassistant/<componente>/arduino_uno_q/<id>/config`) e
le letture dei sensori sono pubblicati con `retain=True`, così HA riceve l'ultimo
stato anche se si riavvia dopo Arduino UNO Q.

## Componenti e cablaggio

| Componente          | Pin Arduino UNO Q | Note                                     |
|---------------------|-------------------|------------------------------------------|
| BME280 — SDA        | D20 (SDA)         | Bus I2C principale `Wire` (PB11)         |
| BME280 — SCL        | D21 (SCL)         | Bus I2C principale `Wire` (PB10)         |
| BME280 — VCC / GND  | 3.3V / GND        | Indirizzo I2C 0x76 (fallback 0x77)       |
| Relè — S            | D8 (PB4)          | Modulo attivo alto: `HIGH` = eccitato    |
| PIR — OUT           | D2 (PB3)          | Interrupt `RISING`, debounce 5 s nell'ISR |

Il relè parte in fail-safe spento (`digitalWrite(PIN_RELE, LOW)` in `setup()`).
Le letture del BME280 (modo `MODE_FORCED`) partono ogni 30 s (`INTERVALLO`).

> Librerie MCU (vedi `sketch/sketch.yaml`): **Adafruit BME280 Library** con le
> dipendenze **Adafruit Unified Sensor** e **Adafruit BusIO**, tutte con la
> versione tra parentesi.

## Software lato Linux / Home Assistant

- **Mosquitto** già installato (Cap. 7) e in ascolto in rete sulla porta 1883
  (file `/etc/mosquitto/conf.d/lan.conf` con `listener 1883` e
  `allow_anonymous true`): dal container dell'App la scheda si raggiunge come
  `msgpack-rpc-router` (`MQTT_HOST` in `main.py`).
- **Home Assistant** su macchina dedicata (RPi 4 / PC / Docker). Aggiungere
  l'integrazione **MQTT** puntando come broker host all'IP di Arduino UNO Q e
  porta 1883.
  Le entità compaiono da sole grazie a MQTT Discovery.
- Dipendenza Python: `paho-mqtt` (auto-installata da App Lab; vedi
  `requirements.txt`).

## Note sul codice

- **paho-mqtt 2.x.** Il client è creato con l'API v2 dei callback:
  `mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=DEVICE_ID, clean_session=False)`,
  con `on_disconnect(client, userdata, flags, reason_code, properties)`. La
  riconnessione la gestisce il thread di `loop_start()`; `on_disconnect` si
  limita a segnalarla nel log.
- **Timer del PIR.** `def reset()` e
  `threading.Thread(target=reset, daemon=True).start()` sono **annidati dentro**
  `movimento_rilevato()`: così un nuovo timer di 30 s parte a ogni rilevazione di
  movimento.
- **Stato del PIR.** `ON` è pubblicato con `retain=False`, `OFF` con
  `retain=True`: al riavvio Home Assistant non riceve un "ON" vecchio.
- **Comando del relè.** `on_messaggio` chiama `Bridge.call("imposta_rele", 1|0)`
  e ripubblica il comando ricevuto sul topic di stato (`retain=True`).
- **Dispositivo HA.** Il campo `model` vale `ABX00173` (variante da 4 GB); è
  solo descrittivo.

## Comandi utili (dal capitolo)

```sh
# Wi-Fi via nmcli
nmcli device status
nmcli device wifi list
nmcli device wifi connect "NomeDellaRete" password "PasswordDellaRete"
ip addr show wlan0

# Accesso remoto via SSH con chiave pubblica
ssh-keygen -t ed25519 -C "lab-arduino"
ssh-copy-id arduino@<nome-scheda>.local
scp -r networking/ arduino@<nome-scheda>.local:~/ArduinoApps/

# Debug MQTT (wildcard + e #)
mosquitto_sub -h localhost -t "casa/arduino_uno_q/sensori/+"
mosquitto_sub -h localhost -t "casa/arduino_uno_q/#"
```

## Come eseguire

1. Verificare che **Mosquitto** sia attivo su Arduino UNO Q e che **Home
   Assistant** abbia l'integrazione MQTT configurata sul broker della scheda.
2. Importare la cartella in Arduino App Lab e premere **Run**: App Lab compila lo
   sketch sull'MCU, avvia `main.py` su Linux e installa `paho-mqtt`.
3. In Home Assistant comparirà il dispositivo **Arduino UNO Q** con le cinque
   entità auto-registrate.
4. (Opzionale) Dall'icona ingranaggio dell'app attivare **Run As Startup**: così
   Arduino UNO Q diventa un hub domotico autonomo a ogni accensione.

Codice del Capitolo 9 (Listati 9.2 e 9.4 per lo sketch, Listati 9.3 e 9.5 per
`main.py`).
