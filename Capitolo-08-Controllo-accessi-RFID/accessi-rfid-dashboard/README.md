# Controllo accessi RFID (progetto completo con dashboard web)

Capitolo 8 - Arduino UNO Q. Versione completa del sistema di controllo accessi
RFID: estende la versione base (`accessi-rfid-base`) con una **dashboard web
Flask** accessibile da qualsiasi browser della rete locale. Lo sketch MCU e' lo
stesso; cambia solo il lato Python.

Il codice e' identico ai listati del capitolo: `sketch/sketch.ino` e' il
Listato 8.1, `python/main.py` il Listato 8.5, `python/requirements.txt` il
Listato 8.2; la struttura dell'App e' quella del Listato 8.6 e il comando per
l'avvio automatico quello del Listato 8.7.

## Cosa fa

Stesso flusso della versione base (lettura UID via MFRC522 -> verifica su SQLite
via Bridge -> rele + OLED + log), con in piu' una pagina web da cui:

- aggiungere e rimuovere utenti autorizzati inserendo UID e nome, senza toccare
  il database a mano;
- consultare gli ultimi 20 accessi, con esito in verde (ok) o rosso (negato).

La tabella si aggiorna automaticamente ogni 5 secondi. Il web server e' in
ascolto su tutte le interfacce (`0.0.0.0`) alla porta **5003**.

Il Bridge viene usato in **entrambe le direzioni**, sempre con notifiche: l'MCU
invia l'UID con `Bridge.notify("verifica_uid", uid)` e Python risponde con
`Bridge.notify("risposta_accesso", 1)` oppure `0`. Dentro una funzione registrata
con `Bridge.provide()` Python non puo' eseguire `Bridge.call()` (le chiamate
annidate non sono ammesse), e sull'MCU `Bridge.call()` resterebbe in attesa senza
un tempo massimo; con `Bridge.notify()` il timeout lo gestisce il `loop()`.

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

- `flask` - dashboard web. Basta questa riga in `requirements.txt`: al primo
  avvio App Lab la installa nell'ambiente Python dell'App. Lo script gira in un
  container separato dal sistema Linux della scheda, quindi Flask **non** va
  installato dal terminale della scheda (dove `pip3` non c'e').

`sqlite3`, `os`, `threading` e `datetime` sono nella libreria standard.
`arduino.app_utils` e' fornito da App Lab.

## Servizi Bridge

| Servizio            | Fornito da | Notificato da | Significato                        |
|---------------------|------------|---------------|------------------------------------|
| `verifica_uid`      | Python     | MCU           | UID letto, da verificare           |
| `risposta_accesso`  | MCU        | Python        | Esito: 1 = autorizzato, 0 = negato |

## API web (Flask, porta 5003)

| Metodo | Endpoint              | Funzione                          |
|--------|-----------------------|-----------------------------------|
| GET    | `/`                   | Pagina dashboard                  |
| GET    | `/api/utenti`         | Elenco utenti                     |
| POST   | `/api/utenti`         | Aggiunge un utente (JSON uid/nome)|
| DELETE | `/api/utenti/<id>`    | Rimuove un utente                 |
| GET    | `/api/log`            | Ultimi 20 accessi                 |

Perche' la porta sia raggiungibile dal PC, `app.yaml` la dichiara nella sezione
`ports` (`- 5003`): senza questa dichiarazione il server resta chiuso dentro il
container.

## Come eseguire

1. In Arduino App Lab importate questa cartella (anche come zip): l'App e'
   `accessi-rfid-dashboard`.
2. Avviate l'App con il pulsante Run, che compila e carica anche lo sketch. Al
   primo avvio App Lab installa Flask da `requirements.txt` (il log compare nel
   tab Python della Console). Il database `accessi.db` viene creato
   automaticamente da `init_db()`.
3. Trovate l'indirizzo IP della scheda con `hostname -I` in un terminale sulla
   scheda (via SSH o adb): e' quello della rete Wi-Fi (per esempio 192.168.x.x),
   mentre gli indirizzi che iniziano con 172 sono le reti interne dei container.
   Dal browser del PC, sulla stessa rete, aprite `http://indirizzo-ip-arduino:5003`.
4. Avvicinate una tessera al modulo MFRC522: l'esito compare sull'OLED, il log si
   aggiorna nella dashboard e, se autorizzato, si attiva il rele.

### Avvio automatico al boot

Per far partire il sistema a ogni accensione attivate l'interruttore "Run at
startup" di App Lab (nel menu che si apre con la freccia a destra del nome
dell'App, oppure nel menu a tre puntini dell'App nell'elenco Apps), oppure da un
terminale sulla scheda:

```bash
arduino-app-cli properties set default user:accessi-rfid-dashboard
```

## Struttura dell'App

```
~/ArduinoApps/accessi-rfid-dashboard/
|-- app.yaml              # Nome e descrizione dell'App
|-- accessi.db            # Database SQLite (creato automaticamente)
|-- python/
|   |-- main.py           # Script Python con Bridge + Flask
|   `-- requirements.txt  # Dipendenze Python (flask)
`-- sketch/
    |-- sketch.ino        # Sketch MCU (RFID + OLED + rele)
    `-- sketch.yaml       # Librerie dello sketch
```

(piu' questo `README.md`).

## Database

`accessi.db` (SQLite) sta nella cartella dell'App, accanto ad `app.yaml`. Lo
script Python dell'App gira in un container: il percorso costruito da
`__file__` (`DB_PATH` in `main.py`) fa si' che il file sia visibile anche dalla
scheda, in `~/ArduinoApps/accessi-rfid-dashboard/accessi.db`.

- **utenti**: `id`, `uid` (univoco), `nome`, `attivo` (default 1)
- **log_accessi**: `id`, `uid`, `timestamp`, `esito`

Il flag `attivo` permette di disabilitare temporaneamente un utente senza
cancellarne i dati. La colonna "Attivo" della dashboard ne mostra lo stato
("si"/"no"); un eventuale pulsante "Disabilita" (che imposta `attivo = 0` invece
di eliminare il record) e' lasciato come estensione, come indicato nel capitolo.

## Note

- Il web server Flask gira in un thread daemon separato, cosi' non blocca il
  thread principale del Bridge. `App.run()` (bloccante) e' l'ultima istruzione.
- La variabile `risultato` nello sketch e' `volatile` (modificata dal callback
  `Bridge.provide()`); il `loop()` usa un timeout di 3 secondi con `millis()`.
- Come nel listato del libro, lo sketch non dichiara i prototipi di
  `mostraOLED()` e `attivaRele()`: li genera la compilazione degli sketch `.ino`.
