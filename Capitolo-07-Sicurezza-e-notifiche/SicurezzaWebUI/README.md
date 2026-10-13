# Allarme PIR con web UI (Cap. 7)

Versione completa del sistema di allarme PIR del Capitolo 7. Estende la
[versione base](../SicurezzaBase/README.md) con una **dashboard web Flask**
(porta 5002), la **modalità armato/disarmato** e la lettura in **tempo
reale** dello stato del sensore tramite il servizio `pir_stato` esposto
dall'MCU.

Lo sketch MCU è identico a quello della versione base (cambiano solo i
commenti): interrupt hardware sul fronte di salita di `D2`, debounce
software di 5 s e notifica via `Bridge.notify("motion_detected")`.

## Architettura Bridge

- **MCU** (`sketch/sketch.ino`): possiede il PIR su `D2` (PB3 / EXTI3).
  Interrupt `RISING`, ISR minimale con flag `volatile`, notifica
  `Bridge.notify("motion_detected")` nel `loop()` con debounce 5 s e riga
  `[MCU] Evento PIR inviato a Linux` sul Serial Monitor. Espone con
  `Bridge.provide()` il servizio `pir_stato` → `pir_leggi_stato()` (`0`/`1`).

- **Linux** (`python/main.py`):
  - registra `Bridge.provide("motion_detected", motion_detected)`: ogni
    evento viene **sempre** registrato su SQLite (`allarme.db`); le notifiche
    MQTT ed email partono solo se `stato_armato` è `True` (valore iniziale);
  - MQTT: client `mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)` (paho-mqtt
    2.x), broker `msgpack-rpc-router` sulla porta 1883, topic
    `casa/allarme/pir`, payload `{"evento":"movimento","ts":"..."}`;
  - email: `smtplib.SMTP` sulla porta 587 con `starttls()`;
  - serve la dashboard Flask in un **thread daemon** (porta 5002) con
    pulsante Arma/Disarma e tabella degli ultimi 20 eventi; la pagina si
    ricarica da sola ogni 15 s;
  - a ogni caricamento la pagina legge lo stato istantaneo del PIR con
    `Bridge.call("pir_stato")` e lo mostra come `fermo`/`movimento`;
  - `App.run()` resta nel thread principale per mantenere vivo il Bridge.

Endpoint Flask: `/` (dashboard), `POST /arma/on`, `POST /arma/off`,
`GET /api/eventi` (ultimi 50 timestamp in JSON), `GET /api/stato`
(`{"armato": ...}`).

I nomi dei servizi Bridge (`motion_detected`, `pir_stato`) coincidono tra
sketch MCU e codice Python.

> La dashboard non chiede password: chiunque sia sulla stessa rete può
> armare o disarmare il sistema. Usarla solo su una rete fidata.

## Componenti e cablaggio

Sensore PIR (Futura **2846-PIRMOD**, modulo tipo HC-SR501), uscita TTL già
a 3,3 V: nessun convertitore di livello, nessun pull-up.

| Pin PIR | Arduino UNO Q   | Nota                                  |
|---------|-----------------|---------------------------------------|
| VCC     | 5V              | Alimentazione modulo                  |
| GND     | GND             | Massa comune                          |
| OUT     | **D2** (PB3)    | Uscita evento, interrupt EXTI3        |

Lasciare il PIR alimentato ~30 s (warm-up del piroelettrico) prima del
test, per evitare falsi positivi all'avvio.

## Broker MQTT sulla scheda (mosquitto)

Da un terminale sulla scheda (per esempio via SSH):

```bash
sudo apt-get install -y mosquitto mosquitto-clients
sudo systemctl enable mosquitto
sudo systemctl start mosquitto
```

Lo script raggiunge il broker dal container come `msgpack-rpc-router`:
come nella versione base, creare `/etc/mosquitto/conf.d/lan.conf` con le
righe `listener 1883` e `allow_anonymous true`, poi riavviare con
`sudo systemctl restart mosquitto`.

## Configurazione email

Per Gmail usare una **Password per le app** in `EMAIL_PASS` (Account Google
→ Sicurezza → Password per le app), non la password normale. Con i provider
che lavorano in SSL sulla porta 465 (per esempio Libero `smtp.libero.it`,
Aruba `smtps.aruba.it`) occorre impostare `EMAIL_SMTP` ed `EMAIL_PORT`,
sostituire `smtplib.SMTP` con `smtplib.SMTP_SSL` e togliere la riga
`smtp.starttls()`.

## Come eseguire

1. Installare e configurare il broker mosquitto (vedi sopra).
2. Importare la cartella in Arduino App Lab (anche via zip) e premere Run:
   App Lab installa `paho-mqtt` e `flask` da `python/requirements.txt`,
   compila lo sketch e avvia `main.py`.
3. Aprire `http://<nome-scheda>.local:5002` (oppure `http://<IP-scheda>:5002`)
   da un dispositivo sulla stessa rete: la porta 5002 è dichiarata in
   `app.yaml`. La dashboard mostra lo stato PIR, il pulsante Arma/Disarma e
   gli ultimi eventi. Nel tab Python della Console compaiono le righe
   `[PIR]`, `[WEB]`, `[MQTT]` ed `[EMAIL]`.

Il database si trova nella cartella dell'App:
`~/ArduinoApps/sicurezzawebui/allarme.db`.

## Modalità armato/disarmato e avvio automatico

Disarmare **non** ferma il log su SQLite: sospende solo le notifiche
MQTT/email. Esempio crontab sulla scheda per armare di notte e disarmare di
giorno (`crontab -e`):

```cron
0 22 * * * curl -s -X POST http://localhost:5002/arma/on  > /dev/null
0  7 * * * curl -s -X POST http://localhost:5002/arma/off > /dev/null
```

Per avviare l'App a ogni accensione della scheda:

```bash
arduino-app-cli properties set default user:sicurezzawebui
arduino-app-cli properties get default
```

Codice del Capitolo 7 (Listato 7.1 per lo sketch, Listato 7.3 per `main.py`).
