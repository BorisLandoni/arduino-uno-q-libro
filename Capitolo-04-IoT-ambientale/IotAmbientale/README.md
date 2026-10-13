# IoT ambientale — BME280, SQLite e dashboard Flask (Cap. 4)

Sistema di monitoraggio ambientale completo e **self-contained** su Arduino UNO Q.
L'MCU (STM32U585) legge il sensore **BME280** via I2C e trasmette via **Bridge**
temperatura, umidità e pressione a Linux; il lato Linux (Python) persiste le
misurazioni in un database **SQLite** e le pubblica su una **dashboard Flask**
con grafici live (Chart.js), accessibile da qualsiasi browser della rete locale
sulla porta 5000. Nessun cloud, nessuna dipendenza da internet.

Questa cartella riunisce in un'unica app i due listati che il capitolo costruisce
in sequenza: la versione base (Bridge + SQLite) e la versione finale espansa con
la dashboard Flask. Qui è inclusa la versione **finale** (`python/main.py`).

## Architettura

```
BME280 --I2C--> MCU (sketch.ino) --Bridge.call("dati_sensore")--> Linux (main.py)
                                                                    |
                                                          SQLite (ambiente.db)
                                                                    |
                                                       Flask + Chart.js (porta 5000)
```

- **MCU** (`sketch/sketch.ino`): `Bridge.begin()`; `bme.begin(0x76)` con fallback
  bloccante se il sensore non risponde; `setSampling(MODE_FORCED, X1, X1, X1, FILTER_OFF)`;
  nel `loop()` `takeForcedMeasurement()`, lettura dei tre valori
  (`readPressure()/100.0F` per gli hPa) e `Bridge.call("dati_sensore", temperatura, umidita, pressione)`
  ogni 10 secondi (`delay(10000)`).
- **Linux** (`python/main.py`): `Bridge.provide("dati_sensore", dati_sensore)`;
  la funzione salva ogni campione in SQLite (`INSERT` parametrizzato) e ne stampa
  il log. Flask gira in un thread daemon separato (`avvia_flask`) avviato **prima**
  di `App.run()`, così non blocca il Bridge; serve `/` (dashboard HTML) e
  `/api/dati` (ultime 50 misurazioni in ordine cronologico, in JSON).

I nomi del servizio Bridge combaciano tra MCU e Python: `dati_sensore`.

## Chart.js in locale

La dashboard carica Chart.js dalla scheda (`<script src="/static/chart.umd.min.js">`,
Listato 4.3), così funziona anche senza Internet. Flask serve la cartella
`python/static/`, che contiene già `chart.umd.min.js` (Chart.js 4.5.1,
licenza MIT, avviso di copyright in testa al file). Per aggiornarlo basta
sostituire il file con quello di una versione 4.x più recente, scaricato da
npm o da jsdelivr (`https://cdn.jsdelivr.net/npm/chart.js@4/dist/chart.umd.min.js`).

## Fix di revisione applicati

Dai rilievi in `findings/cap4_code.md`:

1. **CRITICO — `newChart` → `new Chart`** (JS `mkChart()` nella `DASHBOARD_HTML`).
   Il listato del libro scriveva `charts[id] = newChart(...)`, un identificatore
   inesistente che genera `ReferenceError: newChart is not defined` e impedisce
   il rendering dei grafici. Corretto nel costruttore Chart.js `new Chart(...)`.
2. **ERRORE — `returnrender_template_string` → `return render_template_string`**
   (endpoint `index()`). Mancava lo spazio tra `return` e la chiamata: era un
   `SyntaxError`. Corretto.
3. **Spaziatura tra token normalizzata** (artefatti tipografici dell'ODT, es.
   `umidita =bme.readHumidity()`, `conn =sqlite3.connect(...)`, `new Chart`,
   `legend: {labels`): tutti i frammenti sono stati ripuliti.
4. **`Adafruit_BME280 bme;`** mantenuta come riga di codice nel blocco dello
   sketch, tra gli `#include` e `void setup()` (nel libro era marcata come prosa).

Percorso del database: l'app Python gira in un container Docker, quindi un file
scritto in `/home/arduino/ambiente.db` resterebbe chiuso nel container e
andrebbe perso a ogni riavvio. Il DB si crea invece nella cartella dell'app
(`DB_PATH` calcolato da `__file__`), che sulla scheda corrisponde a
`~/ArduinoApps/iotambientale/ambiente.db` (l'import in App Lab mette il nome
dell'App in minuscolo). Da Linux il file resta leggibile: è il percorso usato
dagli script del Cap. 10.

## Componenti e cablaggio

Modulo **GY-BME280** (pull-up I2C e regolatore già a bordo) su Arduino UNO Q,
bus I2C principale **Wire** (D20 = SDA / PB11, D21 = SCL / PB10):

| Pin BME280 | Pin UNO Q  | Funzione               |
|------------|------------|------------------------|
| VCC        | 3.3V       | Alimentazione 3,3 V    |
| GND        | GND        | Massa comune           |
| SDA        | D20 (SDA)  | Dato I2C (PB11 / Wire) |
| SCL        | D21 (SCL)  | Clock I2C (PB10 / Wire)|

Indirizzo I2C: **0x76** (SDO a GND). Con un secondo modulo sullo stesso bus,
impostare **0x77** collegando SDO a VCC (e aggiornare `bme.begin(0x77)`).

> Librerie MCU (vedi `sketch/sketch.yaml`): **Adafruit BME280 Library** con le
> dipendenze **Adafruit Unified Sensor** e **Adafruit BusIO**, tutte con la
> versione tra parentesi: App Lab non risolve le dipendenze da solo.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere **Run**: App Lab compila e
   carica lo sketch sull'MCU e avvia `main.py` su Linux, installando in automatico
   `flask` dalla prima esecuzione.
2. Nella Console → tab **Main** scorrono i log:
   `[timestamp] T=..°C U=..% P=.. hPa`.
3. Per l'indirizzo IP del dispositivo, nella Console Linux digitare `hostname -I`,
   poi aprire da browser `http://<IP-scheda>:5000` per la dashboard.
4. Ispezione diretta del DB (opzionale):
   `sqlite3 ~/ArduinoApps/iotambientale/ambiente.db "SELECT * FROM misurazioni ORDER BY id DESC LIMIT 10;"`
   (la CLI `sqlite3` non e' preinstallata sulla scheda: `sudo apt install sqlite3`).

Codice tratto dal Capitolo 4 (sketch MCU + listato Python espanso con Flask), con
i fix di `findings/cap4_code.md` applicati.
