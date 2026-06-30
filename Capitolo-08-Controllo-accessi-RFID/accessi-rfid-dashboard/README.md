# Controllo accessi RFID (progetto completo con dashboard web)

Capitolo 8 - Arduino UNO Q. Versione completa del sistema di controllo accessi
RFID: estende la versione base (`accessi-rfid-base`) con una **dashboard web
Flask** accessibile da qualsiasi browser della rete locale. Lo sketch MCU e' lo
stesso; cambia solo il lato Python.

## Cosa fa

Stesso flusso della versione base (lettura UID via MFRC522 -> verifica su SQLite
via Bridge -> rele + OLED + log), con in piu' una pagina web da cui:

- aggiungere e rimuovere utenti autorizzati inserendo UID e nome, senza toccare
  il database a mano;
- consultare gli ultimi 20 accessi, con esito in verde (ok) o rosso (negato).

La tabella si aggiorna automaticamente ogni 5 secondi. Il web server e' in
ascolto su tutte le interfacce (`0.0.0.0`) alla porta **5003**.

Il Bridge viene usato in **entrambe le direzioni**: l'MCU chiama Python con
`verifica_uid` e Python risponde all'MCU con `risposta_accesso`.

## Componenti e cablaggio

- Arduino UNO Q
- Modulo RFID MFRC522 (codice Futura 2846-VMA405N), chip NXP MFRC522 a 13,56 MHz
- Display OLED SSD1306 128x64 (I2C)
- Modulo rele (logica attiva-bassa)
- Tessere / portachiavi RFID ISO 14443-A

Il modulo MFRC522 si alimenta a **3,3 V** (non 5 V): collegamento diretto
all'UNO Q, senza adattatori di livello.

### Lettore MFRC522 -> Arduino UNO Q (bus SPI, header JDIGITAL)

| Pin MFRC522 | Arduino UNO Q | Descrizione                          |
|-------------|---------------|--------------------------------------|
| 3.3V (VCC)  | 3.3V          | Alimentazione modulo                 |
| GND         | GND           | Massa comune                         |
| RST         | D9 (PB8)      | Reset del modulo RFID                |
| IRQ         | non collegato | Interrupt (non usato, si usa polling)|
| MISO        | D12 (PB14)    | SPI: Master-In Slave-Out             |
| MOSI        | D11 (PB15)    | SPI: Master-Out Slave-In             |
| SCK         | D13 (PB13)    | SPI: Clock                           |
| SDA (SS)    | D10 (PB9)     | SPI: Chip Select / Slave Select      |

### Altri collegamenti

- Rele: pin di comando su **D8** (logica attiva-bassa: `HIGH` = spento,
  `LOW` = eccitato/porta aperta). Fail-safe: in mancanza di alimentazione il pin
  torna `HIGH` per il pull-up interno e la porta si chiude.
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

- `flask` - dashboard web. Da installare nel terminale Linux dell'App Lab:
  `pip3 install flask --break-system-packages`.

`sqlite3`, `os`, `threading` e `datetime` sono nella libreria standard.
`arduino.app_utils` e' fornito da App Lab.

## Servizi Bridge

| Servizio            | Fornito da | Chiamato da | Significato                        |
|---------------------|------------|-------------|------------------------------------|
| `verifica_uid`      | Python     | MCU         | Invia l'UID letto da verificare    |
| `risposta_accesso`  | MCU        | Python      | Esito: 1 = autorizzato, 0 = negato |

## API web (Flask, porta 5003)

| Metodo | Endpoint              | Funzione                          |
|--------|-----------------------|-----------------------------------|
| GET    | `/`                   | Pagina dashboard                  |
| GET    | `/api/utenti`         | Elenco utenti                     |
| POST   | `/api/utenti`         | Aggiunge un utente (JSON uid/nome)|
| DELETE | `/api/utenti/<id>`    | Rimuove un utente                 |
| GET    | `/api/log`            | Ultimi 20 accessi                 |

## Come eseguire

1. In Arduino App Lab create una nuova App (es. "accessi") e importate questa
   cartella (anche via zip).
2. Installate Flask dal terminale Linux dell'App Lab:
   ```bash
   pip3 install flask --break-system-packages
   ```
3. Caricate lo sketch MCU e avviate l'App. Il database `accessi.db` viene creato
   automaticamente alla prima esecuzione da `init_db()`.
4. Trovate l'indirizzo IP dell'UNO Q (tab Start-up della Console App Lab oppure
   `ip addr show` nel terminale) e aprite dal browser del PC, sulla stessa rete:
   `http://indirizzo-ip-arduino:5003`.
5. Avvicinate una tessera al modulo MFRC522: l'esito compare sull'OLED, il log si
   aggiorna nella dashboard e, se autorizzato, si attiva il rele.

### Avvio automatico al boot

Per far partire il sistema a ogni accensione, usate il pulsante "Run at Startup"
in App Lab oppure:

```bash
arduino-app-cli properties set default user:accessi
```

## Database

`accessi.db` (SQLite, creato automaticamente in `~/ArduinoApps/accessi/`):

- **utenti**: `id`, `uid` (univoco), `nome`, `attivo` (default 1)
- **log_accessi**: `id`, `uid`, `timestamp`, `esito`

Il flag `attivo` permette di disabilitare temporaneamente un utente senza
cancellarne i dati. La colonna "Attivo" della dashboard ne mostra lo stato
(✅/❌); un eventuale pulsante "Disabilita" (che imposta `attivo = 0` invece di
eliminare il record) e' lasciato come estensione, come indicato nel capitolo.

## Note

- Il web server Flask gira in un thread daemon separato, cosi' non blocca il
  thread principale del Bridge. `App.run()` (bloccante) e' l'ultima istruzione.
- La variabile `risultato` nello sketch e' `volatile` (modificata dal callback
  `Bridge.provide()`); il `loop()` usa un timeout di 3 secondi con `millis()`.
- Rispetto al testo del capitolo, lo sketch include esplicitamente `Wire.h`,
  `Adafruit_GFX.h` e i prototipi delle funzioni, necessari alla compilazione ma
  omessi nei frammenti stampati.
