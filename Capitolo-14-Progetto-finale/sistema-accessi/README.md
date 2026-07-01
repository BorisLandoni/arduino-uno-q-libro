# Sistema di accesso integrato (progetto finale)

Capitolo 14 - Arduino UNO Q. E' il progetto conclusivo del libro: mette insieme
**tutti** i componenti del kit e le tecnologie viste nei capitoli precedenti in
un unico sistema di controllo accessi smart.

Una persona si avvicina, il PIR rileva il movimento e attiva la webcam
(YOLOv5n) per confermare la presenza; il sistema invita a passare la tessera,
legge l'UID via RFID, lo verifica su SQLite e, se autorizzato, apre la porta
(rele), saluta sul display OLED, illumina l'anello NeoPixel in verde e registra
l'evento su una dashboard web. Il BME280 monitora l'ambiente in background.

Integra i mattoni dei capitoli precedenti: Bridge bidirezionale (**Cap. 3**),
BME280 su I2C (**Cap. 4** e **Cap. 5**), accessi RFID (**Cap. 8**), MQTT verso
Home Assistant (**Cap. 9**), visione YOLOv5n (**Cap. 12**).

## Cosa fa (flusso di un accesso)

1. **PIR** (D2, interrupt) rileva movimento -> l'MCU notifica Linux con
   `movimento_rilevato` (one-way).
2. Linux attiva la **webcam** e con **YOLOv5n** (OpenCV DNN, GPU Adreno 702 via
   OpenCL) conferma la presenza di una persona; poi ordina all'MCU di scrivere
   "Avvicina tessera" sull'OLED e mettere l'anello in giallo.
3. L'utente avvicina la tessera: l'MCU legge l'**UID** via SPI (RC522) e lo
   invia a Linux con `verifica_uid`.
4. Python interroga **SQLite** (`SELECT nome FROM utenti WHERE uid=? AND
   attivo=1`): se l'UID e' autorizzato risponde all'MCU con `risposta_accesso`
   (nome, ok=1), altrimenti (nome vuoto, ok=0).
5. L'MCU, alla risposta: se **ok** abbassa il rele per 3 s (porta aperta),
   scrive "Benvenuto, <nome>", anello verde; se **negato** scrive "Accesso
   NEGATO", anello rosso, rele fermo.
6. In ogni caso Python registra l'accesso nel log SQLite, pubblica su **MQTT**
   (Mosquitto) e la **dashboard Flask** (porta **5004**) si aggiorna al
   prossimo ciclo di fetch (ogni 5 s).
7. In parallelo il **BME280** viene letto ogni 30 s (`dati_ambiente`) e i valori
   finiscono nella tabella `log_ambiente` e su MQTT.

Il sistema e' **event-driven**: nessun polling attivo, la webcam gira solo
quando serve. Nessuna attesa bloccante nel `loop()`: i `delay()` stanno solo
dentro i servizi Bridge, non nel ciclo principale.

## Componenti e cablaggio

Tutti i componenti del kit, usati insieme per la prima volta.

| Periferica          | Bus / pin                                   | Note                                   |
|---------------------|---------------------------------------------|----------------------------------------|
| BME280              | I2C - D20 (SDA), D21 (SCL), addr **0x76**   | MODE_FORCED, lettura ogni 30 s         |
| OLED SSD1306 128x64 | I2C - D20 (SDA), D21 (SCL), addr **0x3C**   | stesso bus del BME280, zero conflitti  |
| NeoPixel WS2812 (12)| **D6** (PB1)                                | dati 3,3 V, alimentazione 5 V          |
| Rele                | **D8** (PB4)                                | attivo-basso: `HIGH` = chiuso (fail-safe)|
| PIR                 | **D2** (PB3)                                | interrupt RISING, debounce 5 s         |
| RFID RC522 (SPI)    | SS=**D10**, RST=**D9**, MOSI=D11, MISO=D12, SCK=D13 | alimentazione **3,3 V**        |
| Webcam USB 1080p    | hub USB-C -> `/dev/video0`                  | riconosciuta senza driver              |

Nota fail-safe: allo `setup()` e a ogni reset dell'MCU il rele parte a `HIGH`
(porta chiusa). Il segnale dati del NeoPixel e' a 3,3 V ma il modulo va
alimentato a 5 V.

## Servizi Bridge (7 interazioni)

| Servizio             | Fornito da | Direzione   | Parametri                    | Azione                                   |
|----------------------|------------|-------------|------------------------------|------------------------------------------|
| `movimento_rilevato` | Python     | MCU -> Linux | nessuno                      | Attiva analisi webcam YOLOv5n            |
| `verifica_uid`       | Python     | MCU -> Linux | `uid: str`                   | Verifica SQLite, risponde all'MCU        |
| `dati_ambiente`      | Python     | MCU -> Linux | `temp, umid, press: float`   | Logga su SQLite + MQTT                    |
| `risposta_accesso`   | MCU        | Linux -> MCU | `nome: str, ok: int`         | Attiva rele + aggiorna OLED/NeoPixel     |
| `scrivi_oled`        | MCU        | Linux -> MCU | `riga1, riga2: str`          | Scrive 2 righe sull'OLED                 |
| `imposta_neopixel`   | MCU        | Linux -> MCU | `stato: str`                 | Colore anello (pronto/attesa/ok/ko/scan) |
| `aggiorna_dashboard` | Flask (JS) | HTTP fetch  | ogni 5 s                     | Refresh automatico della dashboard       |

Tre chiamate partono dall'MCU (eventi hardware real-time), quattro azioni
partono da Linux. Le chiamate MCU -> Linux usano `Bridge.notify` (one-way,
fire-and-forget); le azioni Linux -> MCU usano `Bridge.call`. Gli argomenti sono
**posizionali e tipizzati** su entrambi i lati: es. `risposta_accesso(String
nome, int ok)` lato MCU corrisponde a `Bridge.call("risposta_accesso", nome,
ok)` lato Python.

## API web (Flask, porta 5004)

| Metodo | Endpoint         | Funzione                                    |
|--------|------------------|---------------------------------------------|
| GET    | `/`              | Pagina dashboard (`templates/dashboard.html`)|
| GET    | `/api/log`       | Ultimi 20 accessi (ts, uid, nome, esito)    |
| GET    | `/api/ambiente`  | Ultima lettura BME280 (temp, umid, press)   |

## Librerie

### Sketch MCU (`sketch/sketch.yaml`)

- `Arduino_RouterBridge` - comunicazione Bridge MCU/Linux
- `Adafruit SSD1306` + `Adafruit GFX Library` - display OLED
- `Adafruit NeoPixel` - anello WS2812
- `MFRC522` - lettore RFID RC522 (di Miguel Balboa, `#include <MFRC522.h>`)
- `Adafruit BME280 Library` - sensore ambientale

`Wire` e `SPI` fanno parte del core Arduino.

### Python (`python/requirements.txt`)

- `flask` - dashboard web
- `paho-mqtt` - pubblicazione su MQTT (Mosquitto). **Opzionale**: se il broker
  o la libreria mancano, il sistema prosegue senza notifiche MQTT.
- `opencv-python` + `numpy` - visione YOLOv5n. **Opzionale**: se il modello
  `/home/arduino/yolov5n.onnx` o OpenCV mancano, la visione viene disattivata e
  il sistema funziona lo stesso (accessi RFID + ambiente).

`sqlite3`, `os`, `threading`, `datetime` sono nella libreria standard.
`arduino.app_utils` e' fornito da App Lab.

## Popolare il database e testare

Prima del primo avvio, aggiungere gli UID autorizzati (in maiuscolo, senza
separatori) dal terminale Linux di App Lab:

```bash
sqlite3 accessi.db
INSERT INTO utenti VALUES('A3B9C12D', 'Marco Rossi', 1);
INSERT INTO utenti VALUES('F1E204A8', 'Sara Bianchi', 1);
INSERT INTO utenti VALUES('7C882B3F', 'Luca Verdi', 1);
SELECT * FROM utenti;                       -- verifica
UPDATE utenti SET attivo=0 WHERE uid='7C882B3F';  -- disattiva senza cancellare
.quit
```

Per l'UID di una tessera sconosciuta: avvicinarla al lettore con il sistema in
funzione; l'UID appare nella Console App Lab (colonna Main). Non serve
riavviare: SQLite viene interrogato a ogni accesso.

## Come eseguire

1. In Arduino App Lab create una nuova App (es. "sistema_accessi") e importate
   questa cartella (anche via zip).
2. Installate le librerie Python dal terminale Linux di App Lab:
   ```bash
   pip3 install flask paho-mqtt opencv-python numpy --break-system-packages
   ```
3. (Opzionale, per la visione) copiate il modello YOLOv5n esportato nel Cap. 12
   in `/home/arduino/yolov5n.onnx`.
4. (Opzionale, per MQTT) assicuratevi che Mosquitto sia attivo (Cap. 7):
   `sudo systemctl status mosquitto`.
5. Popolate la tabella `utenti` (vedi sopra), caricate lo sketch MCU e avviate
   l'App: il database `accessi.db` viene creato automaticamente da `init_db()`.
6. Aprite la dashboard dal browser sulla stessa rete:
   `http://<ip-arduino>:5004`.

### Avvio automatico al boot

Per far partire il sistema a ogni accensione, usate **Run at Startup** in App
Lab (selezionate l'App `sistema_accessi`, abilitate il toggle, Save). Da quel
momento basta collegare l'alimentatore 5 V/3 A del bundle.

## Database (`accessi.db`, SQLite)

- **utenti**: `uid` (PK), `nome`, `attivo` (default 1)
- **log**: `id`, `ts`, `uid`, `nome`, `esito` (OK/NEGATO) - per la dashboard
- **log_ambiente**: `id`, `ts`, `temp`, `umid`, `press` - letture BME280

## Note sulle correzioni rispetto ai frammenti del capitolo

- **Verifica UID reale**: nel testo il `main.py` mostrato era una versione di
  debug che accettava qualunque tessera (commento "ACCETTA TUTTO", `print`
  "FORZO ACCESSO OK", utente fittizio "TEST_MATTEO", risposta sempre "Matteo/
  true"). Qui e' implementata la verifica reale su SQLite con rami OK/NEGATO;
  il bypass di debug e' stato rimosso.
- **Servizi Bridge completi**: Python ora fornisce tutti e tre i servizi
  MCU -> Linux (`movimento_rilevato`, `verifica_uid`, `dati_ambiente`) e chiama
  quelli Linux -> MCU (`risposta_accesso`, `scrivi_oled`, `imposta_neopixel`),
  coerenti con lo sketch.
- **Porta 5004**: uniformata al testo (i frammenti usavano 8080).
- **Route Flask e tabelle**: aggiunte le route `/`, `/api/log`, `/api/ambiente`
  e le tabelle `log` e `log_ambiente` che nei frammenti mancavano.
- **Convenzione Bridge**: argomenti posizionali tipizzati su entrambi i lati
  (i frammenti mescolavano lettura per chiave lato MCU e chiamate posizionali
  lato Python).
- **`dashboard.html`** e' in `python/templates/` perche' servito con
  `render_template`.
