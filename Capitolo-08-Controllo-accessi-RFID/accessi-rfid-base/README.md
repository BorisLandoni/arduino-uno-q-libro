# Controllo accessi RFID (versione base)

Capitolo 8 - Arduino UNO Q. Sistema di controllo accessi RFID che sfrutta
l'architettura duale di Arduino UNO Q: l'MCU (STM32U585) gestisce il modulo RFID
MFRC522 via SPI, mentre Linux (MPU) verifica gli UID su un database SQLite e
registra il log degli accessi. Questa e' la versione base, senza dashboard web:
serve a collaudare il flusso completo prima di aggiungere l'interfaccia Flask
(vedi l'app `accessi-rfid-dashboard`).

Il codice e' identico ai listati del capitolo: `sketch/sketch.ino` e' il
Listato 8.1, `python/main.py` il Listato 8.3; i comandi per aggiungere un utente
sono quelli del Listato 8.4.

## Cosa fa

1. L'MCU esegue il polling del modulo MFRC522 e, quando una tessera viene
   avvicinata, legge l'UID in pochi millisecondi.
2. L'MCU invia l'UID a Linux con una notifica, `Bridge.notify("verifica_uid", uid)`.
3. Python interroga la tabella `utenti` del database SQLite e risponde all'MCU
   con una notifica, `Bridge.notify("risposta_accesso", 1)` (autorizzato) oppure
   `0` (negato).
4. L'MCU riceve l'esito nella funzione registrata con
   `Bridge.provide("risposta_accesso", ...)`: se OK attiva il rele su D8 per 3
   secondi (apertura porta) e mostra "ACCESSO OK" sull'OLED; altrimenti mostra
   "ACCESSO NEGATO" per 2 secondi. Senza risposta entro 3 secondi l'accesso e'
   negato.
5. Python registra ogni tentativo nella tabella `log_accessi` con timestamp ed
   esito.

Il Bridge viene usato in **entrambe le direzioni**, sempre con notifiche. Dentro
una funzione registrata con `Bridge.provide()` Python non puo' eseguire
`Bridge.call()` (le chiamate annidate non sono ammesse e la libreria solleva un
errore), mentre l'invio di notifiche e' consentito. Sull'MCU, invece,
`Bridge.call()` resterebbe in attesa della risposta senza un tempo massimo; con
`Bridge.notify()` lo sketch prosegue e il timeout lo gestisce il `loop()`.

## Componenti e cablaggio

- Arduino UNO Q
- Modulo RFID MFRC522 (codice Futura 2846-VMA405N), chip NXP MFRC522 a 13,56 MHz
- Display OLED SSD1306 128x64 (I2C)
- Modulo rele del kit (2846-RELAY1CH, attivo alto)
- Tessere / portachiavi RFID ISO 14443-A

Il modulo MFRC522 si alimenta a **3,3 V** (non 5 V): collegamento diretto
ad Arduino UNO Q, senza adattatori di livello. Il connettore a 6 pin JSPI (l'ex
ICSP) non e' collegato in parallelo a D11-D13: il lettore va sull'header
JDIGITAL.

### Lettore MFRC522 -> Arduino UNO Q (bus SPI, header JDIGITAL)

| Pin MFRC522 | Arduino UNO Q | Descrizione                         |
|-------------|---------------|-------------------------------------|
| 3.3V (VCC)  | 3.3V          | Alimentazione modulo                |
| GND         | GND           | Massa comune                        |
| RST         | D9 (PB8)      | Reset del modulo RFID               |
| IRQ         | non collegato | Interrupt (non usato, si usa polling)|
| MISO        | D12 (PB14)    | SPI: Master-In Slave-Out            |
| MOSI        | D11 (PB15)    | SPI: Master-Out Slave-In            |
| SCK         | D13 (PB13)    | SPI: Clock                          |
| SDA (SS)    | D10 (PB9)     | SPI: Chip Select / Slave Select     |

### Altri collegamenti

- Rele: VCC a 5 V, GND e ingresso IN su **D8**. Il modulo e' attivo alto: `HIGH`
  eccita il rele (porta aperta), `LOW` lo lascia a riposo. Se manca
  l'alimentazione la bobina si diseccita e il rele torna a riposo; se poi la
  porta resti chiusa o si apra dipende dalla serratura (un incontro elettrico
  fail-secure resta bloccato, un'elettroserratura magnetica fail-safe si sblocca).
- OLED SSD1306: VCC a 3,3 V, GND, SDA su D20 e SCL su D21, indirizzo `0x3C`.

## Librerie

### Sketch MCU (`sketch/sketch.yaml`)

In `sketch.yaml` le librerie sono scritte con la versione: `MFRC522 (1.4.12)`,
`U8g2 (2.36.19)`. `Arduino_RouterBridge` (comunicazione Bridge MCU/Linux) fa
parte della piattaforma e non va elencata. Se si crea l'App da zero, le librerie
si aggiungono dal Library Manager nella barra laterale di App Lab (sezione
Sketch Libraries): appartengono alla singola App.

- `MFRC522` - lettore RFID (libreria "MFRC522 by GithubCommunity", basata sul
  lavoro di Miguel Balboa). Lo sviluppo e' congelato ma l'interfaccia e'
  stabile. In compilazione App Lab avverte che la libreria potrebbe non essere
  compatibile con Zephyr: e' solo un avviso.
- `U8g2` - display OLED SSD1306 128x64 su I2C (indirizzo 0x3C predefinito),
  senza altre dipendenze. Adafruit SSD1306 non si compila con il core
  arduino:zephyr di Arduino UNO Q.

### Python (`python/requirements.txt`)

Nessuna dipendenza esterna: `sqlite3`, `os` e `datetime` sono nella libreria
standard. `arduino.app_utils` e' fornito da App Lab.

## Servizi Bridge

| Servizio            | Fornito da | Notificato da | Significato                        |
|---------------------|------------|---------------|------------------------------------|
| `verifica_uid`      | Python     | MCU           | UID letto, da verificare           |
| `risposta_accesso`  | MCU        | Python        | Esito: 1 = autorizzato, 0 = negato |

## Come eseguire

1. In Arduino App Lab importate questa cartella (anche come zip): l'App e'
   `accessi-rfid-base`.
2. Avviate l'App con il pulsante Run, che compila e carica anche lo sketch. Il
   database `accessi.db` viene creato automaticamente alla prima esecuzione da
   `init_db()`, insieme a un utente di test con UID `A3:4F:1C:B2`.
3. Avvicinate una tessera al modulo MFRC522. Nella Console (tab Python) compare
   il log con timestamp, UID ed esito. L'OLED mostra "ACCESSO OK" o "ACCESSO
   NEGATO"; nel primo caso si sente il click del rele.

### Aggiungere utenti autorizzati

Leggete prima l'UID di una tessera dal log, poi inseritelo nel database da un
terminale sulla scheda (via SSH o adb). Il comando `sqlite3` non e'
preinstallato: la prima volta va installato con `sudo apt install sqlite3`.

```bash
# Aggiungere un utente autorizzato all'app accessi-rfid-base
sqlite3 ~/ArduinoApps/accessi-rfid-base/accessi.db
INSERT INTO utenti (uid, nome) VALUES ('B7:2C:9E:41', 'Mario Rossi');
.quit
```

In SQL le stringhe vanno tra apici singoli. L'UID deve essere diverso da quello
dell'utente di test, perche' la colonna `uid` e' UNIQUE.

## Database

`accessi.db` (SQLite) sta nella cartella dell'App, accanto ad `app.yaml`. Lo
script Python dell'App gira in un container: il percorso costruito da
`__file__` (`DB_PATH` in `main.py`) fa si' che il file sia visibile anche dalla
scheda, in `~/ArduinoApps/accessi-rfid-base/accessi.db`.

- **utenti**: `id`, `uid` (univoco), `nome`, `attivo` (default 1)
- **log_accessi**: `id`, `uid`, `timestamp`, `esito`

Il flag `attivo` permette di disabilitare temporaneamente un utente senza
cancellarne i dati.

## Note

- La variabile `risultato` nello sketch e' `volatile` perche' modificata dal
  callback `Bridge.provide()`, che gira in un contesto separato.
- Il ciclo di attesa nel `loop()` usa `millis()` per un timeout di 3 secondi: se
  Linux non risponde, l'MCU considera l'accesso negato e torna in attesa,
  evitando blocchi indefiniti.
- Come nel listato del libro, lo sketch non dichiara i prototipi di
  `mostraOLED()` e `attivaRele()`: li genera la compilazione degli sketch `.ino`.
