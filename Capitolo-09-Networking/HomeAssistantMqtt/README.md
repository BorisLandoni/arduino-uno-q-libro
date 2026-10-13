# Hub domotico — Home Assistant via MQTT Discovery (Cap. 9)

Trasforma Arduino UNO Q in un **hub domotico** che si integra con **Home Assistant**
tramite **MQTT Discovery**: la scheda si auto-registra come dispositivo
"Arduino UNO Q" con cinque entità (tre sensori ambientali dal BME280, un
binary_sensor di movimento dal PIR, e uno switch per il relè), tutto **bidirezionale**.

L'MCU (STM32U585) legge il sensore e comanda l'hardware; il lato Linux (Python)
parla MQTT con il broker **Mosquitto** locale e con Home Assistant. Il networking
(Wi-Fi 5 / Bluetooth 5.1 del modulo Qualcomm WCBN3536A) passa interamente
dall'MPU Linux.

Questa cartella riunisce in un'unica app i due listati che il capitolo costruisce
in sequenza — la versione base (BME280 + relè) e il **progetto completo** che
aggiunge il PIR (`binary_sensor`), la riconnessione automatica MQTT e il timer di
auto-reset del PIR. Qui è inclusa la versione **completa**.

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
  l'MCU aziona fisicamente il relè (modulo attivo alto: `HIGH` = relè acceso).

## Servizi Bridge (MCU ↔ Python)

| Nome servizio        | Definito da | Chiamato da | Scopo                                  |
|----------------------|-------------|-------------|----------------------------------------|
| `pubblica_sensori`   | Python      | MCU         | Invia temp/umidità/pressione a Linux   |
| `movimento_rilevato` | Python      | MCU         | Notifica un evento PIR a Linux         |
| `imposta_rele`       | MCU         | Python      | Riceve il comando ON/OFF per il relè   |

I nomi combaciano esattamente tra `sketch/sketch.ino` e `python/main.py`.

## Topic MQTT (Tab. 9.1)

| Entità      | Tipo HA        | Topic stato                                   | Topic cmd                                     |
|-------------|----------------|-----------------------------------------------|-----------------------------------------------|
| Temperatura | sensor         | `casa/arduino_uno_q/sensori/temperatura`      | —                                             |
| Umidità     | sensor         | `casa/arduino_uno_q/sensori/umidita`          | —                                             |
| Pressione   | sensor         | `casa/arduino_uno_q/sensori/pressione`        | —                                             |
| Relè        | switch         | `casa/arduino_uno_q/attuatori/rele/stato`     | `casa/arduino_uno_q/attuatori/rele/imposta`   |
| PIR         | binary_sensor  | `casa/arduino_uno_q/sensori/pir`              | —                                             |

I messaggi di Discovery (`homeassistant/<componente>/arduino_uno_q/<id>/config`) e
le letture dei sensori sono pubblicati con `retain=True`, così HA riceve l'ultimo
stato anche se si riavvia dopo il Q.

## Componenti e cablaggio

| Componente          | Pin UNO Q  | Note                                            |
|---------------------|------------|-------------------------------------------------|
| BME280 — SDA        | D20 (SDA)  | Bus I2C principale `Wire` (PB11)                |
| BME280 — SCL        | D21 (SCL)  | Bus I2C principale `Wire` (PB10)                |
| BME280 — VCC / GND  | 3.3V / GND | Indirizzo I2C 0x76 (fallback 0x77)             |
| Relè — IN           | D8 (PB4)   | Modulo attivo alto: `HIGH` = acceso            |
| PIR — OUT           | D2 (PB3)   | Interrupt `RISING`, debounce 5 s                |

Il relè parte in fail-safe spento (`digitalWrite(PIN_RELE, HIGH)` in `setup()`).

## Software lato Linux / Home Assistant

- **Mosquitto** già installato (Cap. 7) e in ascolto in rete sulla porta 1883 (`listener 1883` + `allow_anonymous true`): dal container dell'App la scheda si raggiunge come `msgpack-rpc-router`.
- **Home Assistant** su macchina dedicata (RPi 4 / PC / Docker). Aggiungere
  l'integrazione **MQTT** puntando come broker host all'IP del Q e porta 1883.
  Le entità compaiono da sole grazie a MQTT Discovery.
- Dipendenza Python: `paho-mqtt` (auto-installata da App Lab; vedi
  `requirements.txt`).

## Fix di revisione applicati

Dai rilievi in `findings/cap9_code.md`:

1. **paho-mqtt ≥ 2.0 — costruttore `Client()`.** Con il pip della 2.x il
   costruttore accetta la versione dell'API dei callback: usiamo la v2
   (`mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=DEVICE_ID, clean_session=False)`),
   con `on_disconnect(client, userdata, flags, reason_code, properties)`; la
   riconnessione la gestisce il thread di `loop_start()`. Senza l'argomento la 2.x usa
   la vecchia API v1, deprecata, e stampa un avviso a ogni avvio. L'immagine Python
   di App Lab contiene già paho-mqtt 2.1.0.

   Lo sketch riunisce i Listati 9.2 e 9.4, `main.py` i Listati 9.3 e 9.5 (righe del
   libro identiche; tolti solo i commenti di istruzione come "Aggiungere…").
2. **Indentazione PIR.** `def reset()` e
   `threading.Thread(target=reset, daemon=True).start()` sono **annidati dentro**
   `movimento_rilevato()`: così un nuovo timer di 30 s parte a ogni rilevazione di
   movimento (se fossero a livello di modulo, il thread partirebbe una sola volta
   all'avvio). Nel listato del libro l'estrazione appiattiva l'indentazione.
3. **`model` del dispositivo HA.** Allineato a **`ABX00173`** (variante 4 GB citata
   esplicitamente nel testo del progetto) invece di `ABX00162`. Campo solo
   descrittivo, ma ora coerente con la variante del capitolo.

> Pattern PIR retained confermato corretto e mantenuto: `ON` con `retain=False`,
> `OFF` con `retain=True` (convenzione HA: non si vuole ri-triggerare "ON" al
> riavvio di Home Assistant).

## Comandi utili (dal capitolo)

```sh
# Wi-Fi via nmcli
nmcli device status
nmcli device wifi list
nmcli device wifi connect "NomeDellaRete" password "laVostraPassword"
ip addr show wlan0

# Accesso remoto via SSH con chiave pubblica
ssh-keygen -t ed25519 -C "lab-arduino"
ssh-copy-id arduino@arduino.local
scp -r networking/ arduino@arduino.local:~/ArduinoApps/

# Debug MQTT (wildcard + e #)
mosquitto_sub -h localhost -t "casa/arduino_uno_q/sensori/+"
mosquitto_sub -h localhost -t "casa/arduino_uno_q/#"
```

## Come eseguire

1. Verificare che **Mosquitto** sia attivo sul Q e che **Home Assistant** abbia
   l'integrazione MQTT configurata sul broker del Q.
2. Importare la cartella in Arduino App Lab e premere **Run**: App Lab compila lo
   sketch sull'MCU, avvia `main.py` su Linux e installa `paho-mqtt`.
3. In Home Assistant comparirà il dispositivo **Arduino UNO Q** con le cinque
   entità auto-registrate.
4. (Opzionale) Dall'icona ingranaggio dell'app attivare **Run As Startup** così il
   Q diventa un hub domotico autonomo a ogni accensione (vedi Fig. 9.4).

Codice tratto dal Capitolo 9 (sketch MCU completo BME280 + relè + PIR, e script
Python completo con MQTT Discovery, riconnessione e timer PIR), con i fix di
`findings/cap9_code.md` applicati.

## Note sulle figure del capitolo (didascalie verificate)

Verifica contenuto reale vs didascalia (vedi `findings/cap9_images.md`); i file
veri sono `Fig_9_1_wifi-new.png`, `Fig_9_2.png`, `Fig_9_3.png`, `Fig_9_4.png`:

- **Fig. 9.2 (`Fig_9_2.png`)** — l'immagine è un terminale `bluetoothctl`
  (`power on` / `scan on`, lista device BT con indirizzi MAC): è una **scansione
  Bluetooth**, non una scansione di rete IP. La didascalia va corretta in qualcosa
  come: *"Scansione Bluetooth con `bluetoothctl`: power on / scan on e l'elenco dei
  dispositivi BLE vicini con i rispettivi indirizzi MAC."*
- **Fig. 9.3 (`Fig_9_3.png`)** — l'immagine è la GUI "Bluetooth Devices" su desktop
  Linux con i dispositivi accoppiati (Nest Hub, ASUS_…). Tematicamente è il
  **pannello Bluetooth**; la didascalia attuale di 9.3 è coerente con questo
  contenuto. In pratica le didascalie 9.2 e 9.3 risultano **scambiate** nel testo:
  vanno riassegnate ai contenuti reali (entrambe sono Bluetooth), **senza eliminare
  le immagini**.
- **Fig. 9.1 (`Fig_9_1_wifi-new.png`)** — mostra un mockup generico del desktop con
  logo Arduino, non la schermata di rete/Wi-Fi descritta: la didascalia va
  ammorbidita oppure l'immagine sostituita con uno screenshot reale di
  `nmcli device wifi list` / pannello di rete di App Lab.
- **Fig. 9.4 (`Fig_9_4.png`)** — coerente (menu App Lab con "Run As Startup"
  attivo). Allineare la didascalia all'etichetta UI reale **"Run As Startup"**.
