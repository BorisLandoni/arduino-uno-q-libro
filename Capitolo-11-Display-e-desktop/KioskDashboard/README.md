# Dashboard kiosk fullscreen — BME280 su monitor HDMI (Cap. 11)

Trasforma Arduino UNO Q in un **appliance autonomo con display**. L'MCU (STM32U585)
legge il sensore **BME280** via I2C e trasmette via **Bridge** temperatura, umidità
e pressione a Linux; il lato Linux (Python) ospita un server **Flask** con una pagina
HTML a schermo intero, che **Chromium in modalità kiosk** mostra sul monitor HDMI
collegato all'hub USB-C. Chromium lo avvia il desktop della scheda tramite il file
`kiosk.desktop`. Tutto parte all'accensione: nessun computer esterno.

Questo è il progetto finale del capitolo, l'app **`KioskDashboard`**.

## Architettura

```
BME280 --I2C--> MCU (sketch.ino) --Bridge.notify("aggiorna_dati")--> Linux (main.py)
                                                                       |
                                                             Flask (porta 5000)
                                                          /  (dashboard.html)  \
                                                    Chromium --kiosk        /api/dati (JSON)
                                                         |
                                                    monitor HDMI (hub USB-C)
```

- **MCU** (`sketch/sketch.ino`): `Bridge.begin()`, `Wire.begin()`,
  `bme.begin(0x76)`; nel `loop()` lettura dei tre valori (`readPressure()/100.0F` per
  gli hPa) e `Bridge.notify("aggiorna_dati", temp, umid, press)` ogni 5 secondi.
  `notify()` invia i dati senza attendere risposta: il flusso MCU → Linux è a
  senso unico.
- **Linux** (`python/main.py`): `Bridge.provide("aggiorna_dati", aggiorna_dati)`
  registrato prima di `App.run()`; la funzione arrotonda i valori a un decimale,
  li salva nel dizionario `dati` e stampa una riga `BME280: {...}` nel log. Flask
  gira in un thread daemon separato (non blocca il Bridge) e serve `/` (dashboard)
  e `/api/dati` (JSON); `App.run()` è l'ultima istruzione. **Non avvia il
  browser**: lo script gira in un container senza Chromium e senza accesso al
  display.
- **Template** (`python/templates/dashboard.html`): tre card fullscreen (temperatura,
  umidità, pressione) su sfondo viola Qualcomm; JavaScript fa `fetch('/api/dati')` ogni
  5 secondi, aggiorna i valori senza ricaricare la pagina e mostra in basso l'ora
  dell'ultimo aggiornamento.
- **Browser** (`kiosk.desktop`): file di avvio automatico del desktop da copiare in
  `~/.config/autostart/`. Aspetta che Flask risponda (`until curl -s localhost:5000`,
  un tentativo ogni 2 s) e poi apre `chromium --kiosk --no-first-run` su
  `http://localhost:5000`.

I nomi del servizio Bridge combaciano tra MCU e Python: **`aggiorna_dati`**
(3 argomenti posizionali: `temp`, `umid`, `press`).

## Componenti e cablaggio

Modulo **GY-BME280** (pull-up I2C a bordo) su Arduino UNO Q, bus I2C principale **Wire**
(D20 = SDA / PB11, D21 = SCL / PB10):

| Pin BME280 | Pin Arduino UNO Q | Funzione               |
|------------|-------------------|------------------------|
| VCC        | 3.3V              | Alimentazione 3,3 V    |
| GND        | GND               | Massa comune           |
| SDA        | D20 (SDA)         | Dato I2C (PB11 / Wire) |
| SCL        | D21 (SCL)         | Clock I2C (PB10 / Wire)|

Indirizzo I2C: **0x76** (SDO a GND). Lo sketch non controlla l'esito di
`bme.begin()`: con un modulo impostato a **0x77** (SDO a VCC) va modificato
l'indirizzo nello sketch.

Catena video e alimentazione (bundle del libro):

- Hub USB-C **8-in-1** collegato alla porta USB-C di Arduino UNO Q; cavo **HDMI**
  dall'hub al monitor.
- Alimentatore **5 V / 3 A** all'ingresso dell'hub, che alimenta anche la scheda via
  USB-C (non serve alimentarla separatamente). Con meno di 3 A il sistema è instabile
  sotto carico.
- Il segnale video esce come **DisplayPort Alt-Mode** sul connettore USB-C (chip
  **ANX7625**, U3001, che converte il MIPI-DSI a 4 canali del SoC) e l'hub lo riconverte
  in HDMI. Con DisplayPort attivo la banda USB scende da **USB 3.1 a USB 2.0** (limite
  fisico dell'Alt-Mode): sufficiente per tastiera, mouse e webcam.
- Risoluzione massima **1920×1080**; consigliata **1280×720** per fluidità sulla GPU
  Adreno 702.

> Librerie MCU (vedi `sketch/sketch.yaml`): **Adafruit BME280 Library** con le
> dipendenze **Adafruit Unified Sensor** e **Adafruit BusIO**, tutte con la
> versione tra parentesi.

## Come eseguire

1. Collegare l'hardware come sopra (hub USB-C, HDMI al monitor, tastiera/mouse,
   alimentatore 5 V/3 A) e il modulo BME280 al bus I2C.
2. Importare la cartella in Arduino App Lab e premere **Run**: App Lab compila e carica
   lo sketch sull'MCU, avvia `main.py` su Linux e installa in automatico `flask`.
   La porta 5000 è dichiarata in `app.yaml`.
3. Per una prova, da un terminale sul desktop della scheda:
   `DISPLAY=:0 chromium --kiosk --disable-infobars --disable-session-crashed-bubble http://localhost:5000`.
   In alternativa, da qualsiasi browser della rete: `http://<IP-scheda>:5000`.
4. **Avvio automatico**: impostare l'App come predefinita con
   `arduino-app-cli properties set default user:kioskdashboard`
   (o **Run at startup** dal menu dell'App), copiare `kiosk.desktop` in
   `~/.config/autostart/` (sulla scheda il file è in `~/ArduinoApps/kioskdashboard/`)
   e attivare il login automatico dell'utente `arduino` in `/etc/lightdm/lightdm.conf`
   (`autologin-user=arduino` nella sezione `[Seat:*]`).

Se Chromium non si apre quando lo si lancia da un terminale SSH o da un processo in
background, verificare che la variabile **`DISPLAY=:0`** sia presente nel comando.
Test manuale: aprire un terminale sul desktop della scheda e lanciare il comando da
shell.

Codice del Capitolo 11 (Listato 11.4 per lo sketch, 11.5 per `main.py`, 11.6 per
`dashboard.html`, 11.7 per `kiosk.desktop`).
