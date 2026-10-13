# Sistema di accesso integrato (progetto finale)

Capitolo 14 - Arduino UNO Q. E' il progetto conclusivo del libro: mette insieme
la webcam del bundle e i componenti del kit (tranne il joystick del Cap. 3) in
un unico sistema di controllo accessi.

Una persona si avvicina, il PIR rileva il movimento e Linux controlla se il
Brick Video Object Detection ha appena visto una persona nella webcam; il
sistema invita a passare la tessera, legge l'UID via RFID, lo verifica su
SQLite e, se autorizzato, apre la porta (rele), saluta sul display OLED,
illumina l'anello NeoPixel in verde e registra l'evento sulla dashboard web.
Il BME280 misura l'ambiente in background.

Integra i mattoni dei capitoli precedenti: Bridge bidirezionale (**Cap. 3**),
BME280 e OLED sullo stesso bus I2C (**Cap. 4** e **Cap. 5**), accessi RFID
(**Cap. 8**), MQTT (**Cap. 7** e **Cap. 9**), Brick Video Object Detection
(presentato nel **Cap. 12**).

I file coincidono con i listati del libro: `sketch/sketch.ino` = Listato 14.1,
`python/main.py` = Listato 14.2 piu' le due funzioni di supporto
(`mqtt_pubblica()` e `persona_presente()`), `python/templates/dashboard.html` =
Listato 14.3; i comandi del database sono il Listato 14.4.

## Cosa fa (flusso di un accesso)

1. **PIR** (D2, interrupt) rileva movimento -> l'MCU notifica Linux con
   `movimento_rilevato`.
2. Linux controlla se il **Brick Video Object Detection**, che analizza di
   continuo la **webcam** con il modello YoloX-Nano, ha visto una persona negli
   ultimi 5 s (`persona_presente()`); se si', chiede all'MCU di scrivere
   "Avvicina tessera" sull'OLED e di accendere l'anello in giallo
   (`Bridge.notify`).
3. L'utente avvicina la tessera: l'MCU legge l'**UID** via SPI (RC522) e lo
   invia a Linux con `verifica_uid`.
4. Python interroga **SQLite** (`SELECT nome FROM utenti WHERE uid=? AND
   attivo=1`) e risponde all'MCU con `risposta_accesso` (nome, 1) se l'UID e'
   autorizzato, altrimenti ('', 0). Nella Console compare la riga
   `ACCESSO OK - <UID> (<nome>)` oppure `ACCESSO NEGATO - <UID>`.
5. L'MCU, alla risposta: se **ok** porta D8 a `HIGH` per 3 s (rele eccitato,
   porta aperta), scrive "BENVENUTO" e il nome, anello verde; se **negato**
   scrive "Accesso NEGATO", anello rosso, rele fermo.
6. In ogni caso Python registra l'accesso nel log SQLite, pubblica un JSON su
   **MQTT** (`accessi/log`) e la **dashboard Flask** (porta **5004**) si
   aggiorna al successivo fetch (ogni 5 s).
7. In parallelo il **BME280** viene letto ogni 30 s (`dati_ambiente`): i valori
   finiscono nella tabella `log_ambiente` e su MQTT (`accessi/ambiente`).

Il loop dell'MCU ha solo una pausa di 100 ms; le attese di 2-3 s stanno dentro
`risposta_accesso`, che con `provide_safe()` gira nel contesto del `loop()`.

## Componenti e cablaggio

| Periferica          | Bus / pin                                   | Note                                   |
|---------------------|---------------------------------------------|----------------------------------------|
| BME280              | I2C - D20 (SDA), D21 (SCL), addr **0x76**   | lettura ogni 30 s                      |
| OLED SSD1306 128x64 | I2C - D20 (SDA), D21 (SCL), addr **0x3C**   | libreria U8g2, stesso bus del BME280   |
| NeoPixel WS2812 (12)| **D6** (PB1)                                | dati 3,3 V, alimentazione 5 V          |
| Rele 2846-RELAY1CH  | **D8** (PB4), pin S                         | attivo alto: `HIGH` = porta aperta     |
| PIR                 | **D2** (PB3)                                | interrupt RISING, debounce 5 s         |
| RFID RC522 (SPI)    | SS=**D10**, RST=**D9**, MOSI=D11, MISO=D12, SCK=D13 | alimentazione **3,3 V**        |
| Webcam USB 1080p    | hub USB-C (di solito `/dev/video2`)         | la usa il Brick; **senza webcam l'App non parte** |

Fail-safe: il `setup()` porta subito D8 a `LOW`, quindi all'avvio e dopo ogni
reset dell'MCU la porta resta chiusa.

## Servizi Bridge (sei, piu' il fetch HTTP della dashboard)

| Servizio             | Registrato da | Direzione    | Parametri                  | Azione                                   |
|----------------------|---------------|--------------|----------------------------|------------------------------------------|
| `movimento_rilevato` | Python        | MCU -> Linux | nessuno                    | Consulta l'analisi webcam YoloX-Nano     |
| `verifica_uid`       | Python        | MCU -> Linux | `uid: str`                 | Verifica su SQLite, risponde all'MCU     |
| `dati_ambiente`      | Python        | MCU -> Linux | `temp, umid, press: float` | Registra su SQLite e MQTT                |
| `risposta_accesso`   | MCU           | Linux -> MCU | `nome: str, ok: int (1/0)` | Attiva il rele e aggiorna OLED/NeoPixel  |
| `scrivi_oled`        | MCU           | Linux -> MCU | `riga1, riga2: str`        | Scrive due righe sull'OLED               |
| `imposta_neopixel`   | MCU           | Linux -> MCU | `stato: str`               | Colore dell'anello (pronto/attesa/ok/ko/scan) |
| `aggiorna_dashboard` | browser       | HTTP fetch   | ogni 5 s                   | Refresh della dashboard (non e' Bridge)  |

Le chiamate in entrambe le direzioni sono notifiche (`Bridge.notify`): dentro
una funzione registrata con `Bridge.provide()` la libreria non ammette
`Bridge.call()`. Gli argomenti sono posizionali e tipizzati: `risposta_accesso
(String nome, int ok)` sull'MCU corrisponde a
`Bridge.notify('risposta_accesso', nome, 1)` in Python. Lo sketch registra i
suoi servizi con `Bridge.provide_safe()`, che li esegue nel contesto del
`loop()` perche' toccano l'hardware.

## API web (Flask, porta 5004)

| Metodo | Endpoint         | Funzione                                     |
|--------|------------------|----------------------------------------------|
| GET    | `/`              | Pagina dashboard (`templates/dashboard.html`)|
| GET    | `/api/log`       | Ultimi 20 accessi (ts, nome, uid, esito)     |
| GET    | `/api/ambiente`  | Ultima lettura BME280 (temp, umid, press)    |

La porta 5004 e' dichiarata in `app.yaml` (`ports`): senza, la dashboard non si
raggiunge dal PC.

## Librerie

### Sketch MCU (`sketch/sketch.yaml`)

- `U8g2 (2.36.19)` - display OLED SSD1306 (nessuna dipendenza). Adafruit
  SSD1306 non compila con il core `arduino:zephyr` di Arduino UNO Q.
- `Adafruit NeoPixel (1.15.5)` - anello WS2812
- `MFRC522 (1.4.12)` - lettore RFID RC522 (durante la compilazione App Lab
  avverte che la libreria non dichiara Zephyr: e' solo un avviso)
- `Adafruit BME280 Library (2.3.0)` con le dipendenze `Adafruit BusIO (1.17.4)`
  e `Adafruit Unified Sensor (1.1.15)`, da scrivere esplicitamente

`Arduino_RouterBridge` fa parte della piattaforma e non va elencata; `Wire` e
`SPI` sono del core.

### Python (`python/requirements.txt`)

- `flask` - dashboard web

paho-mqtt e' gia' presente nell'ambiente Python delle App, come OpenCV
(versione headless) e numpy, che questa App non usa: non vanno elencati.
Con `opencv-python` l'import di cv2
fallisce ("libGL.so.1").

## Popolare il database e testare (Listato 14.4)

Prima del primo avvio aggiungiamo gli UID autorizzati (in maiuscolo, senza
separatori) dal terminale della scheda (SSH o terminale di App Lab). Il
programma `sqlite3` non e' preinstallato: lo installiamo una volta con
`sudo apt install sqlite3`. Il database `accessi.db` sta nella cartella
dell'App, perche' la cartella di lavoro del container e' quella dell'App.

```
# Aprire il database nella cartella dell'App
cd ~/ArduinoApps/sistema-accessi
sqlite3 accessi.db

-- Aggiungere utenti autorizzati (UID in maiuscolo, senza separatori)
INSERT INTO utenti VALUES ('A3B9C12D', 'Marco Rossi', 1);
INSERT INTO utenti VALUES ('F1E204A8', 'Sara Bianchi', 1);
INSERT INTO utenti VALUES ('7C882B3F', 'Luca Verdi', 1);

-- Verificare gli utenti inseriti
SELECT * FROM utenti;

-- Disattivare un utente senza eliminarlo
UPDATE utenti SET attivo=0 WHERE uid='7C882B3F';

.quit

# Per ottenere l'UID di una tessera sconosciuta:
# avvicinarla al lettore con il sistema in funzione;
# l'UID compare nella Console di App Lab (tab Python),
# nella riga ACCESSO NEGATO - XXXXXXXX
```

Non serve riavviare: SQLite viene interrogato a ogni accesso.

## Come eseguire

1. In Arduino App Lab importiamo `sistema-accessi.zip` (Import App): l'App
   compare come `user:sistema-accessi`, nella cartella
   `~/ArduinoApps/sistema-accessi`.
2. Premiamo Run: App Lab scarica le librerie di `sketch.yaml`, compila e carica
   lo sketch e installa `flask` da `requirements.txt`; `init_db()` crea
   `accessi.db` nella cartella dell'App.
3. Popoliamo la tabella `utenti` (vedi sopra).
4. Apriamo la dashboard da un browser sulla stessa rete:
   `http://<ip-della-scheda>:5004`.
5. (Opzionale, MQTT) Mosquitto va installato sulla scheda (Cap. 7) e messo in
   ascolto in rete (listener del Cap. 9): dal container l'App lo raggiunge come
   `msgpack-rpc-router:1883`. Se il broker manca, il sistema funziona lo stesso
   e il client riprova a collegarsi in background.
6. La visione e' affidata al **Brick Video Object Detection**
   (`arduino:video_object_detection` in `app.yaml`): il modello YoloX-Nano
   (80 classi COCO) e' fornito da App Lab, quindi non ci sono modelli da
   scaricare. Il Brick usa da solo la prima webcam USB (esclude il codec Venus
   di `/dev/video0` e `/dev/video1`) e analizza le immagini di continuo;
   `persona_presente()` restituisce True se negli ultimi 5 s ha visto una
   persona con confidenza almeno del 50% (`SOGLIA_PERSONA`,
   `FINESTRA_PERSONA` in `main.py`). **Senza webcam collegata App Lab non
   avvia l'App** (`No Camera Device Found`).

### Avvio automatico al boot

Nel menu dell'App in App Lab attiviamo **Run at startup**: da quel momento
basta collegare l'alimentatore 5 V / 3 A del bundle e, finito il boot di Linux,
il sistema parte da solo.

## Database (`accessi.db`, SQLite)

- **utenti**: `uid` (PK), `nome`, `attivo` (default 1)
- **log**: `id`, `ts`, `nome`, `uid`, `esito` (OK/NEGATO) - per la dashboard
- **log_ambiente**: `id`, `ts`, `temp`, `umid`, `press` - letture BME280
