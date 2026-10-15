# IoT ambientale — BME280, SQLite e dashboard Flask (Cap. 4)

Sistema di monitoraggio ambientale completo e **self-contained** su Arduino UNO Q.
L'MCU (STM32U585) legge il sensore **BME280** via I2C e trasmette via **Bridge**
temperatura, umidità e pressione a Linux; il lato Linux (Python) persiste le
misurazioni in un database **SQLite** e le pubblica su una **dashboard Flask**
con grafici live (Chart.js), accessibile da qualsiasi browser della rete locale
sulla porta 5000. Nessun cloud, nessuna dipendenza da internet.

Il capitolo costruisce lo script Python in due passi: una versione base
(Bridge + SQLite) e la versione finale espansa con la dashboard Flask. In questa
app la versione **finale** è `python/main.py`; la versione **base** (Listato 4.2)
è in `python/main_base.py`, con in più le righe dell'ora italiana come in
`main.py`. App Lab avvia sempre `main.py`: per provare la versione base se ne
copia il contenuto in `main.py`.

## Architettura

```
BME280 --I2C--> MCU (sketch.ino) --Bridge.call("dati_sensore")--> Linux (main.py)
                                                                    |
                                                          SQLite (ambiente.db)
                                                                    |
                                                       Flask + Chart.js (porta 5000)
```

- **MCU** (`sketch/sketch.ino`): `Bridge.begin()`; `bme.begin(0x76)`: se il
  sensore non risponde lo sketch si ferma in un ciclo infinito (`while (1)`);
  `setSampling(MODE_FORCED, X1, X1, X1, FILTER_OFF)`; nel `loop()`
  `takeForcedMeasurement()`, lettura dei tre valori (`readPressure()/100.0F`
  per gli hPa) e `Bridge.call("dati_sensore", temperatura, umidita, pressione)`
  ogni 10 secondi (`delay(10000)`).
- **Linux** (`python/main.py`): `init_db()` crea la tabella `misurazioni` se non
  esiste; `Bridge.provide("dati_sensore", dati_sensore)` registra la funzione,
  che salva ogni campione in SQLite (`INSERT` parametrizzato) e ne stampa il
  log. Flask gira in un thread daemon separato (`avvia_flask`) avviato **prima**
  di `App.run()`, così non blocca il Bridge; serve `/` (dashboard HTML) e
  `/api/dati` (ultime 50 misurazioni in ordine cronologico, in JSON). La pagina
  aggiorna i grafici ogni 30 secondi.

I nomi del servizio Bridge combaciano tra MCU e Python: `dati_sensore`.

## Chart.js in locale

La dashboard carica Chart.js dalla scheda (`<script src="/static/chart.umd.min.js">`),
così funziona anche senza Internet. Flask serve la cartella
`python/static/`, che contiene già `chart.umd.min.js` (Chart.js 4.5.1,
licenza MIT, avviso di copyright in testa al file). Per aggiornarlo basta
sostituire il file con quello di una versione 4.x più recente, scaricato da
npm o da jsdelivr (`https://cdn.jsdelivr.net/npm/chart.js@4/dist/chart.umd.min.js`).

## Percorso del database

Lo script Python gira in un container che vede solo la cartella dell'app: un
file scritto altrove (per esempio in `/home/arduino/ambiente.db`) resterebbe
chiuso nel container e andrebbe perso a ogni riavvio. Il DB si crea quindi
nella cartella dell'app (`DB_PATH` calcolato da `__file__`, un livello sopra
`python/`), che sulla scheda corrisponde a
`~/ArduinoApps/iotambientale/ambiente.db` (l'import in App Lab mette il nome
dell'app in minuscolo). Da Linux il file resta leggibile: è il percorso usato
dagli script del Cap. 10.

## Componenti e cablaggio

Modulo **GY-BME280** (pull-up I2C e regolatore già a bordo) su Arduino UNO Q,
bus I2C principale **Wire** (D20 = SDA / PB11, D21 = SCL / PB10):

| Pin BME280 | Pin Arduino UNO Q | Funzione               |
|------------|-------------------|------------------------|
| VCC        | 3.3V              | Alimentazione 3,3 V    |
| GND        | GND               | Massa comune           |
| SDA        | D20 (SDA)         | Dato I2C (PB11 / Wire) |
| SCL        | D21 (SCL)         | Clock I2C (PB10 / Wire)|

Indirizzo I2C: **0x76** (SDO a GND). Con un secondo modulo sullo stesso bus,
impostare **0x77** collegando SDO a VCC (e aggiornare `bme.begin(0x77)`).

> Librerie MCU (vedi `sketch/sketch.yaml`): **Adafruit BME280 Library** con le
> dipendenze **Adafruit Unified Sensor** e **Adafruit BusIO**, tutte con la
> versione tra parentesi: App Lab non risolve le dipendenze da solo.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere **Run**: App Lab compila e
   carica lo sketch sull'MCU e avvia `main.py` su Linux, installando in automatico
   `flask` (elencato in `python/requirements.txt`) alla prima esecuzione.
2. Nella Console → tab **Python** scorrono i log:
   `[timestamp] T=..°C U=..% P=.. hPa`.
3. Per l'indirizzo IP del dispositivo digitare `hostname -I` in un terminale
   Linux della scheda, poi aprire da browser `http://<IP-scheda>:5000` per la
   dashboard.
4. Ispezione diretta del DB (opzionale):
   `sqlite3 ~/ArduinoApps/iotambientale/ambiente.db "SELECT * FROM misurazioni ORDER BY id DESC LIMIT 10;"`
   (la CLI `sqlite3` non e' preinstallata sulla scheda: `sudo apt install sqlite3`).

Codice del Capitolo 4 (Listato 4.1 per lo sketch, Listato 4.2 per `main_base.py`, Listato 4.3 per `main.py`).
