# Allarme PIR base (Cap. 7)

Sistema di allarme minimale basato su un **sensore PIR** collegato
ad Arduino UNO Q. Lo sketch MCU rileva il movimento con un **interrupt
hardware** sul pin `D2` e notifica il lato Linux tramite Bridge; lo script
Python registra ogni evento su **SQLite**, lo pubblica sul broker **MQTT**
(mosquitto, in esecuzione sulla scheda) e invia una **email** di notifica via
SMTP.

È la versione essenziale del progetto. La variante con dashboard web,
modalità armato/disarmato e lettura stato PIR in tempo reale si trova nella
cartella `SicurezzaWebUI` dello stesso capitolo.

## Architettura Bridge

- **MCU** (`sketch/sketch.ino`): possiede il sensore PIR (`PIN_PIR = 2`, cioè
  `D2`, mappato su PB3 / EXTI3 dell'STM32U585).
  - Configura un interrupt sul **fronte di salita** (`RISING`) con
    `attachInterrupt(digitalPinToInterrupt(PIN_PIR), pir_isr, RISING)`.
  - La ISR `pir_isr()` imposta solo un flag `volatile`; tutta la logica
    (debounce 5 s + notifica) è nel `loop()`.
  - Quando scatta un evento valido chiama `Bridge.notify("motion_detected")`
    e scrive `[MCU] Evento PIR inviato a Linux` sul Serial Monitor
    (`Monitor.println()`).
  - Espone con `Bridge.provide()` il servizio sincrono `pir_stato` →
    `pir_leggi_stato()`, che restituisce `0`/`1` (stato istantaneo del pin).
    In questa versione lo script Python non lo usa: lo interroga la
    dashboard di `SicurezzaWebUI`.

- **Linux** (`python/main.py`): `init_db()` crea la tabella `eventi` in
  `allarme.db`, poi lo script registra
  `Bridge.provide("motion_detected", motion_detected)`. A ogni invocazione
  `motion_detected()` calcola il timestamp, scrive l'evento su `allarme.db`,
  pubblica il payload JSON `{"evento":"movimento","timestamp":"..."}` sul
  topic `casa/allarme/pir` e invia la email. `App.run()` chiude il file e
  tiene vivo il Bridge.
  - MQTT: il client è creato con
    `mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)`, la forma richiesta da
    paho-mqtt 2.x, e si collega al broker `msgpack-rpc-router` sulla porta
    1883: è il nome con cui lo script, che gira in un container, raggiunge il
    Linux della scheda.
  - Email: `smtplib.SMTP` sulla porta 587 con `starttls()` (impostazione per
    Gmail).

Il nome del servizio `motion_detected` coincide tra sketch MCU e codice
Python.

## Componenti e cablaggio

Sensore PIR (Futura **2846-PIRMOD**, modulo tipo HC-SR501), uscita TTL già
a livello logico 3,3 V: nessun convertitore di livello, nessun pull-up.

| Pin PIR | Arduino UNO Q   | Nota                                  |
|---------|-----------------|---------------------------------------|
| VCC     | 5V              | Alimentazione modulo                  |
| GND     | GND             | Massa comune                          |
| OUT     | **D2** (PB3)    | Uscita evento, interrupt EXTI3        |

Sul retro del modulo due trimmer regolano sensibilità e tempo di ritardo.
Lasciare il PIR alimentato ~30 s per il warm-up del piroelettrico prima
del test, per evitare falsi positivi all'avvio.

## Broker MQTT sulla scheda (mosquitto)

Installazione una tantum da un terminale sulla scheda (per esempio via SSH):

```bash
sudo apt-get install -y mosquitto mosquitto-clients
sudo systemctl enable mosquitto
sudo systemctl start mosquitto
```

Senza configurazione mosquitto accetta solo connessioni dalla scheda stessa,
mentre lo script arriva dal container come `msgpack-rpc-router`. Creare
quindi il file `/etc/mosquitto/conf.d/lan.conf` con le due righe:

```
listener 1883
allow_anonymous true
```

e riavviare il broker con `sudo systemctl restart mosquitto`. L'accesso
anonimo va bene per le prove sulla rete di casa; per un impianto definitivo
conviene creare un utente con `mosquitto_passwd`.

Verifica rapida sulla scheda (due terminali separati):

```bash
mosquitto_sub -h localhost -t "casa/allarme/#" -v
mosquitto_pub -h localhost -t "casa/allarme/test" -m '{"prova":true}'
```

## Configurazione email

Per Gmail usare una **Password per le app** (Account Google → Sicurezza →
Password per le app), non la password normale, e impostarla in `EMAIL_PASS`
insieme a `EMAIL_DA`/`EMAIL_A`. Il codice usa `smtplib.SMTP` con
`starttls()` sulla porta 587: con i provider che lavorano in SSL sulla porta
465 (per esempio Libero `smtp.libero.it`, Aruba `smtps.aruba.it`) occorre
impostare `EMAIL_SMTP` ed `EMAIL_PORT`, sostituire `smtplib.SMTP` con
`smtplib.SMTP_SSL` e togliere la riga `smtp.starttls()`. Se non si vuole
configurare l'email, commentare la riga `invia_email(timestamp)` in
`motion_detected()`: log SQLite e MQTT continuano a funzionare.

## Come eseguire

1. Installare e configurare il broker mosquitto (vedi sopra).
2. Importare la cartella in Arduino App Lab (anche via zip) e premere Run:
   App Lab installa `paho-mqtt` da `python/requirements.txt`, compila lo
   sketch e avvia `main.py`.
3. Muoversi davanti al sensore: nel tab Python della Console compaiono i
   messaggi `[ALLARME]`, `[LOG]`, `[MQTT]` e `[EMAIL]`; il record viene
   inserito in `allarme.db` nella cartella dell'App
   (`~/ArduinoApps/sicurezzabase/allarme.db`: lo script gira in un container
   e vede solo la propria cartella).

Codice del Capitolo 7 (Listato 7.1 per lo sketch, Listato 7.2 per `main.py`).
