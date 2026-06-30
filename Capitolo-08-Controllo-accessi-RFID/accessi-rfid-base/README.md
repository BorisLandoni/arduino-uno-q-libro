# Controllo accessi RFID (versione base)

Capitolo 8 - Arduino UNO Q. Sistema di controllo accessi RFID che sfrutta
l'architettura duale dell'UNO Q: l'MCU (STM32U585) gestisce il modulo RFID
MFRC522 via SPI, mentre Linux (MPU) verifica gli UID su un database SQLite e
registra il log degli accessi. Questa e' la versione base, senza dashboard web:
serve a collaudare il flusso completo prima di aggiungere l'interfaccia Flask
(vedi l'app `accessi-rfid-dashboard`).

## Cosa fa

1. L'MCU esegue il polling del modulo MFRC522 e, quando una tessera viene
   avvicinata, legge l'UID in pochi millisecondi.
2. L'MCU invia l'UID a Linux con `Bridge.call("verifica_uid", uid)`.
3. Python interroga la tabella `utenti` del database SQLite e risponde all'MCU
   con `Bridge.call("risposta_accesso", 1)` (autorizzato) oppure `0` (negato).
4. L'MCU riceve l'esito su `Bridge.provide("risposta_accesso", ...)`: se OK
   attiva il rele su D8 per 3 secondi (apertura porta) e mostra "ACCESSO OK"
   sull'OLED; altrimenti mostra "ACCESSO NEGATO" per 2 secondi.
5. Python registra ogni tentativo nella tabella `log_accessi` con timestamp ed
   esito.

Il Bridge viene usato in **entrambe le direzioni**: l'MCU chiama Python e Python
risponde all'MCU.

## Componenti e cablaggio

- Arduino UNO Q
- Modulo RFID MFRC522 (codice Futura 2846-VMA405N), chip NXP MFRC522 a 13,56 MHz
- Display OLED SSD1306 128x64 (I2C)
- Modulo rele (logica attiva-bassa)
- Tessere / portachiavi RFID ISO 14443-A

Il modulo MFRC522 si alimenta a **3,3 V** (non 5 V): collegamento diretto
all'UNO Q, senza adattatori di livello.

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

- Rele: pin di comando su **D8** (logica attiva-bassa: `HIGH` = spento,
  `LOW` = eccitato/porta aperta). Comportamento fail-safe: in mancanza di
  alimentazione il pin torna `HIGH` per il pull-up interno e la porta si chiude.
- OLED SSD1306: I2C su D20 (SDA) e D21 (SCL), indirizzo `0x3C`.

## Librerie

### Sketch MCU (`sketch/sketch.yaml`)

- `Arduino_RouterBridge` - comunicazione Bridge MCU/Linux
- `MFRC522` - lettore RFID (libreria "MFRC522 by GithubCommunity", di Miguel
  Balboa). In Arduino App Lab: menu Sketch -> Gestione librerie, cercare
  **MFRC522** e installare. NB: il nome corretto e' MFRC522 (coerente con
  `#include <MFRC522.h>`).
- `Adafruit SSD1306` - display OLED
- `Adafruit GFX Library` - dipendenza di SSD1306 (installata automaticamente)

### Python (`python/requirements.txt`)

Nessuna dipendenza esterna: `sqlite3`, `os` e `datetime` sono nella libreria
standard. `arduino.app_utils` e' fornito da App Lab.

## Servizi Bridge

| Servizio            | Fornito da | Chiamato da | Significato                    |
|---------------------|------------|-------------|--------------------------------|
| `verifica_uid`      | Python     | MCU         | Invia l'UID letto da verificare|
| `risposta_accesso`  | MCU        | Python      | Esito: 1 = autorizzato, 0 = negato |

## Come eseguire

1. In Arduino App Lab create una nuova App (es. "accessi"), importate questa
   cartella (anche via zip).
2. Caricate lo sketch MCU e avviate l'App. Il database `accessi.db` viene creato
   automaticamente alla prima esecuzione da `init_db()`, insieme a un utente di
   test con UID `A3:4F:1C:B2`.
3. Avvicinate una tessera al modulo MFRC522. Nella Console (tab Main) compare il
   log con timestamp, UID ed esito. L'OLED mostra "ACCESSO OK" o "ACCESSO
   NEGATO"; nel primo caso si sente il click del rele.

### Aggiungere utenti autorizzati

Leggete prima l'UID di una tessera dal log, poi inseritelo nel database dal
terminale Linux dell'App Lab:

```bash
sqlite3 ~/ArduinoApps/accessi/accessi.db
INSERT INTO utenti (uid, nome) VALUES ("A3:4F:1C:B2", "Mario Rossi");
.quit
```

## Database

`accessi.db` (SQLite, creato automaticamente in `~/ArduinoApps/accessi/`):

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
- Rispetto al testo del capitolo, lo sketch include esplicitamente
  `Wire.h`, `Adafruit_GFX.h` e i prototipi delle funzioni, necessari alla
  compilazione ma omessi nei frammenti stampati.
