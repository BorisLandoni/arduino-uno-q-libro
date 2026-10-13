# Dashboard kiosk fullscreen — BME280 su monitor HDMI (Cap. 11)

Trasforma Arduino UNO Q in un **appliance autonomo con display**. L'MCU (STM32U585)
legge il sensore **BME280** via I2C e trasmette via **Bridge** temperatura, umidità
e pressione a Linux; il lato Linux (Python) ospita un server **Flask** con una pagina
HTML a schermo intero e apre **Chromium in modalità kiosk** sul monitor HDMI collegato
all'hub USB-C. Tutto parte all'accensione: nessun computer esterno.

Questo è il progetto finale del capitolo, l'app **`kiosk_dashboard`**.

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

- **MCU** (`sketch/sketch.ino`, Listato 11.4): `Bridge.begin()`, `Wire.begin()`,
  `bme.begin(0x76)`; nel `loop()` lettura dei tre valori (`readPressure()/100.0F` per
  gli hPa) e `Bridge.notify("aggiorna_dati", temp, umid, press)` ogni 5 secondi.
- **Linux** (`python/main.py`, Listato 11.5): `Bridge.provide("aggiorna_dati", aggiorna_dati)`
  registrato prima di `App.run()`. Flask gira in un thread daemon separato (non blocca
  il Bridge) e serve `/` (dashboard) e `/api/dati` (JSON). **Non avvia il browser**:
  lo script gira in un container senza Chromium e senza accesso al display.
- **Browser** (`kiosk.desktop`, Listato 11.7): file di avvio automatico del desktop
  XFCE da copiare in `~/.config/autostart/`. Aspetta che Flask risponda e apre
  `chromium --kiosk` su `http://localhost:5000`.
- **Template** (`python/templates/dashboard.html`): tre card fullscreen (temperatura,
  umidità, pressione) su sfondo viola Qualcomm; JavaScript fa `fetch('/api/dati')` ogni
  5 secondi e aggiorna i valori senza ricaricare la pagina.

I nomi del servizio Bridge combaciano tra MCU e Python: **`aggiorna_dati`**
(3 argomenti posizionali: `temp`, `umid`, `press`).

## Fix di revisione applicati

Dai rilievi in `findings/cap11_code.md`:

1. **`#include <Wire.h>` esplicito** nello sketch. Il listato del libro includeva solo
   `Arduino_RouterBridge.h` e `Adafruit_BME280.h` (che tira dentro `Wire.h`
   indirettamente); aggiunto per coerenza con gli altri capitoli (Cap. 4/9).
2. **`Bridge.call` → `Bridge.notify`** (MCU). Il flusso MCU → Linux è a senso unico e
   non attende un valore di ritorno: `notify()` (fire-and-forget) è la primitiva
   corretta, evita l'attesa sincrona inutile del `loop()`.
3. **Controllo esito `bme.begin()`** con fallback `0x76` → `0x77` (come nel Cap. 9),
   invece della `begin(0x76)` senza verifica del listato originale.
4. **Allineamento al Cap. 4**: aggiunti `setSampling(MODE_FORCED, ...)` +
   `takeForcedMeasurement()`. La prosa dichiara lo sketch "identico al Cap. 4", ma il
   listato del libro usava letture in modalità NORMAL; ora è davvero allineato al Cap. 4
   (modalità FORCED, meno auto-riscaldamento).
5. **Poll su Flask invece del `time.sleep(4)` fisso** (`attendi_flask()`): Chromium parte
   solo quando il server risponde, così non apre una pagina di errore se Flask impiega
   qualche secondo in più.
6. **Comando kiosk allineato alla tabella**: aggiunti `--disable-translate` e
   `--noerrdialogs` al `subprocess.Popen`, così i flag consigliati nella tabella del
   capitolo compaiono anche nel comando effettivo.

Confermato in revisione e mantenuto: Flask in thread daemon con `App.run()` nel thread
principale (il bug bloccante di Cap. 5/6 **non** è presente qui).

## Componenti e cablaggio

Modulo **GY-BME280** (pull-up I2C a bordo) su Arduino UNO Q, bus I2C principale **Wire**
(D20 = SDA / PB11, D21 = SCL / PB10):

| Pin BME280 | Pin UNO Q  | Funzione               |
|------------|------------|------------------------|
| VCC        | 3.3V       | Alimentazione 3,3 V    |
| GND        | GND        | Massa comune           |
| SDA        | D20 (SDA)  | Dato I2C (PB11 / Wire) |
| SCL        | D21 (SCL)  | Clock I2C (PB10 / Wire)|

Indirizzo I2C: **0x76** (SDO a GND), con fallback automatico su **0x77** (SDO a VCC).

Catena video e alimentazione (bundle del libro):

- Hub USB-C **8-in-1** collegato alla porta USB-C del Q; cavo **HDMI** dall'hub al monitor.
- Alimentatore **5 V / 3 A** all'ingresso dell'hub, che alimenta anche il Q via USB-C
  (non serve alimentare il Q separatamente). Con meno di 3 A il sistema è instabile
  sotto carico.
- Il segnale video esce come **DisplayPort Alt-Mode** sul connettore USB-C (chip
  **ANX7625**, U3001, che converte il MIPI-DSI a 4 canali del SoC) e l'hub lo riconverte
  in HDMI. Con DisplayPort attivo la banda USB scende da **USB 3.1 a USB 2.0** (limite
  fisico dell'Alt-Mode): sufficiente per tastiera, mouse e webcam.
- Risoluzione massima **1920×1080**; consigliata **1280×720** per fluidità sulla GPU
  Adreno 702.

> Libreria MCU: installare **Adafruit BME280 Library** con la dipendenza **Adafruit
> Unified Sensor** (vedi `sketch/sketch.yaml`).

## Come eseguire

1. Collegare l'hardware come sopra (hub USB-C, HDMI al monitor, tastiera/mouse,
   alimentatore 5 V/3 A) e il modulo BME280 al bus I2C.
2. Importare la cartella in Arduino App Lab e premere **Run**: App Lab compila e carica
   lo sketch sull'MCU, avvia `main.py` su Linux e installa in automatico `flask`.
3. Per una prova, da un terminale sul desktop della scheda:
   `DISPLAY=:0 chromium --kiosk --disable-infobars --disable-session-crashed-bubble http://localhost:5000`
   (Listato 11.2). In alternativa, da qualsiasi browser della rete: `http://<IP-scheda>:5000`.
4. **Avvio automatico** (Listato 11.7): `arduino-app-cli properties set default user:kioskdashboard`
   (o **Run at startup** dal menu dell'App), poi `kiosk.desktop` in `~/.config/autostart/`
   e login automatico dell'utente `arduino` in `/etc/lightdm/lightdm.conf`
   (`autologin-user=arduino` nella sezione `[Seat:*]`).

Se Chromium non si apre, verificare che la variabile **`DISPLAY=:0`** sia presente nel
comando (è l'errore più comune quando si lancia il browser da un processo in background).
Test manuale: aprire un terminale sul desktop del Q e lanciare il comando da shell.

Codice tratto dal Capitolo 11 (sketch MCU + `main.py` Flask + `dashboard.html`), con i
fix di `findings/cap11_code.md` applicati.
