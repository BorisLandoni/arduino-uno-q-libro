# Allarme PIR base (Cap. 7)

Sistema di allarme minimale basato su un **sensore PIR** collegato
all'Arduino UNO Q. Lo sketch MCU rileva il movimento con un **interrupt
hardware** sul pin `D2` e notifica il lato Linux tramite Bridge; lo script
Python registra ogni evento su **SQLite**, lo pubblica sul broker **MQTT**
locale (mosquitto) e invia una **email** di notifica via SMTP.

È la versione essenziale del progetto. La variante con dashboard web,
modalità armato/disarmato e lettura stato PIR in tempo reale si trova nella
cartella `SicurezzaWebUI` dello stesso capitolo.

## Architettura Bridge

- **MCU** (`sketch/sketch.ino`): possiede il sensore PIR (pin `D2`).
  - Configura un interrupt sul **fronte di salita** (`RISING`) con
    `attachInterrupt(digitalPinToInterrupt(PIN_PIR), pir_isr, RISING)`.
  - La ISR `pir_isr()` imposta solo un flag `volatile`; tutta la logica
    (debounce 5 s + notifica) è nel `loop()`.
  - Quando scatta un evento valido chiama `Bridge.notify("motion_detected")`.
  - Espone il servizio sincrono `pir_stato` → `pir_leggi_stato()` che
    restituisce `0`/`1` (stato istantaneo del pin), usato in questa
    versione solo per il debug.

- **Linux** (`python/main.py`): registra
  `Bridge.provide("motion_detected", motion_detected)`. Ad ogni invocazione
  calcola il timestamp, scrive su `allarme.db`, pubblica il payload JSON su
  `casa/allarme/pir` e invia la email. `App.run()` chiude il file e tiene
  vivo il Bridge.

I nomi dei servizi Bridge (`motion_detected`, `pir_stato`) coincidono tra
sketch MCU e codice Python.

## Fix di revisione applicati

- **Payload MQTT — f-string corretta**: il payload usa
  `f'...,"timestamp":"{timestamp}"}}'` con l'apice di chiusura **fuori**
  dalla graffa. (La regressione `"{ts"}` segnalata in revisione riguardava
  la versione completa; qui si applica la forma corretta in entrambe le
  app per coerenza — rif. `cap7_code.md`, voce CRITICO payload MQTT.)
- **paho-mqtt 2.x**: il costruttore è
  `mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)`. Con paho-mqtt ≥ 2.0
  `mqtt.Client()` senza versione di callback è deprecato/errore; poiché
  `requirements.txt` installa la 2.x via pip, si esplicita la
  `CallbackAPIVersion` (rif. `cap7_code.md`, voce paho-mqtt).
- **Pin coerente D2**: codice, cablaggio e documentazione usano `D2`
  (l'STM32U585 mappa D2 su **PB3 / EXTI3**). I box redazione del libro
  che citavano "D3" vanno uniformati a D2; lo sketch usa `PIN_PIR = 2`.

## Componenti e cablaggio

Sensore PIR (Futura **2846-PIRMOD**, modulo tipo HC-SR501), uscita TTL già
a livello logico 3,3 V — nessun convertitore di livello, nessun pull-up:

| Pin PIR | Arduino UNO Q   | Nota                                  |
|---------|-----------------|---------------------------------------|
| VCC     | 5V              | Alimentazione modulo                  |
| GND     | GND             | Massa comune                          |
| OUT     | **D2** (PB3)    | Uscita evento — interrupt EXTI3       |

Sul retro del modulo due trimmer regolano sensibilità e tempo di ritardo.
Lasciare il PIR alimentato ~30 s per il warm-up del piroelettrico prima
del test, per evitare falsi positivi all'avvio.

## Broker MQTT locale (mosquitto)

Installazione una tantum dalla Console Linux di App Lab:

```bash
sudo apt-get install -y mosquitto mosquitto-clients
sudo systemctl enable mosquitto
sudo systemctl start mosquitto
```

Verifica rapida (due tab separati):

```bash
mosquitto_sub -h localhost -t "casa/allarme/#" -v
mosquitto_pub -h localhost -t "casa/allarme/test" -m '{"prova":true}'
```

## Configurazione email

Per Gmail usare una **Password per le app** (Account Google → Sicurezza →
Password per le app), non la password normale, e impostarla in `EMAIL_PASS`
insieme a `EMAIL_DA`/`EMAIL_A`. Provider alternativi: Libero
`smtp.libero.it:465` (SSL), Aruba `smtps.aruba.it:465`. Se non si vuole
configurare l'email, commentare la riga `invia_email(timestamp)` in
`motion_detected()`: log SQLite e MQTT continuano a funzionare.

## Come eseguire

1. Avviare il broker mosquitto (vedi sopra).
2. Importare la cartella in Arduino App Lab (anche via zip) e premere Run:
   App Lab installa `paho-mqtt` da `requirements.txt`, compila lo sketch e
   avvia `main.py`.
3. Muoversi davanti al sensore: in Console Linux compaiono i messaggi
   `[ALLARME]`, `[LOG]`, `[MQTT]` e `[EMAIL]`; il record viene inserito in
   `allarme.db` nella cartella dell'App (`~/ArduinoApps/<app>/allarme.db`: l'app gira in un container e vede solo la propria cartella).

Codice tratto dal Capitolo 7 (sezione "Script Python base — gestione
dell'evento").
