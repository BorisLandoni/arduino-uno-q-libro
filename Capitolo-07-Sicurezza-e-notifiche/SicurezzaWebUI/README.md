# Allarme PIR con web UI (Cap. 7)

Versione completa del sistema di allarme PIR del Capitolo 7. Estende la
[versione base](../SicurezzaBase/README.md) con una **dashboard web Flask**
(porta 5002), la **modalità armato/disarmato** e la lettura in **tempo
reale** dello stato del sensore tramite il servizio `pir_stato` esposto
dall'MCU.

Lo sketch MCU è identico a quello della versione base: interrupt hardware
sul fronte di salita di `D2`, debounce software di 5 s e notifica via
`Bridge.notify("motion_detected")`.

## Architettura Bridge

- **MCU** (`sketch/sketch.ino`): possiede il PIR su `D2`. Interrupt
  `RISING`, ISR minimale con flag `volatile`, notifica
  `Bridge.notify("motion_detected")` nel `loop()` con debounce 5 s. Espone
  `pir_stato` → `pir_leggi_stato()` (`0`/`1`).

- **Linux** (`python/main.py`):
  - registra `Bridge.provide("motion_detected", motion_detected)`: ogni
    evento viene **sempre** loggato su SQLite; le notifiche MQTT ed email
    partono solo se `stato_armato` è `True`;
  - serve la dashboard Flask in un **thread daemon** (porta 5002) con
    toggle Arma/Disarma e tabella degli ultimi eventi (auto-refresh 15 s);
  - la pagina legge lo stato istantaneo del PIR con
    `Bridge.call("pir_stato")` e lo mappa a `fermo`/`movimento`;
  - `App.run()` resta nel thread principale per mantenere vivo il Bridge.

Endpoint Flask: `/` (dashboard), `POST /arma/on`, `POST /arma/off`,
`GET /api/eventi`, `GET /api/stato`.

I nomi dei servizi Bridge (`motion_detected`, `pir_stato`) coincidono tra
sketch MCU e codice Python.

## Fix di revisione applicati

- **Payload MQTT — SyntaxError corretto** (CRITICO): il listato del libro
  aveva `f'{{"evento":"movimento","ts":"{ts"}}'`, con l'apice di chiusura
  **dentro** la graffa del campo f-string. È una f-string non valida che
  blocca l'avvio dell'intero modulo con `SyntaxError`. Corretto in
  `f'{{"evento":"movimento","ts":"{ts}"}}'` — apice **fuori** dalla graffa
  (rif. `cap7_code.md`, voce CRITICO payload MQTT, riga 271).
- **paho-mqtt 2.x**: costruttore
  `mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)`, perché `requirements.txt`
  installa paho-mqtt ≥ 2.0 via pip e `mqtt.Client()` senza versione di
  callback è deprecato/errore (rif. `cap7_code.md`, voce paho-mqtt).
- **Stato PIR leggibile**: il valore `0`/`1` restituito da
  `Bridge.call("pir_stato")` viene mappato a `"fermo"`/`"movimento"` prima
  del render, invece di mostrare il numero grezzo (rif. `cap7_code.md`,
  voce minore web UI).
- **Pin coerente D2**: codice, cablaggio e documentazione usano `D2`
  (STM32U585 → **PB3 / EXTI3**); i box redazione del libro che citavano
  "D3" vanno uniformati a D2.

## Componenti e cablaggio

Sensore PIR (Futura **2846-PIRMOD**, modulo tipo HC-SR501), uscita TTL già
a 3,3 V — nessun convertitore di livello, nessun pull-up:

| Pin PIR | Arduino UNO Q   | Nota                                  |
|---------|-----------------|---------------------------------------|
| VCC     | 5V              | Alimentazione modulo                  |
| GND     | GND             | Massa comune                          |
| OUT     | **D2** (PB3)    | Uscita evento — interrupt EXTI3       |

Lasciare il PIR alimentato ~30 s (warm-up del piroelettrico) prima del
test, per evitare falsi positivi all'avvio.

## Broker MQTT locale (mosquitto)

```bash
sudo apt-get install -y mosquitto mosquitto-clients
sudo systemctl enable mosquitto
sudo systemctl start mosquitto
```

## Configurazione email

Per Gmail usare una **Password per le app** in `EMAIL_PASS` (Account Google
→ Sicurezza → Password per le app), non la password normale. Provider
alternativi: Libero `smtp.libero.it:465` (SSL), Aruba `smtps.aruba.it:465`.

## Come eseguire

1. Avviare il broker mosquitto (vedi sopra).
2. Importare la cartella in Arduino App Lab (anche via zip) e premere Run:
   App Lab installa `paho-mqtt` e `flask` da `requirements.txt`, compila lo
   sketch e avvia `main.py`.
3. Aprire `http://localhost:5002` (o `http://arduino.local:5002` da un
   altro dispositivo in rete): la dashboard mostra lo stato PIR, il toggle
   Arma/Disarma e gli ultimi eventi, con auto-refresh ogni 15 s.

## Modalità armato/disarmato e avvio automatico

Disarmare **non** ferma il log su SQLite: sospende solo le notifiche
MQTT/email. Esempio crontab per armare di notte e disarmare di giorno
(`crontab -e`):

```cron
0 22 * * * curl -s -X POST http://localhost:5002/arma/on  > /dev/null
0  7 * * * curl -s -X POST http://localhost:5002/arma/off > /dev/null
```

Per avviare l'App ad ogni accensione della scheda:

```bash
arduino-app-cli properties set default user:sicurezza
arduino-app-cli properties get default
```

Codice tratto dal Capitolo 7 (sezione "Progetto completo — sistema di
allarme con web UI").
