# Assistente vocale (Edge Impulse + Bridge)

Capitolo 13 - Arduino UNO Q. Assistente vocale locale con **keyword spotting**:
il microfono della webcam USB cattura l'audio, un modello Edge
Impulse **personalizzato** riconosce le parole "accendi"/"spegni" e, via Bridge,
l'MCU attiva un **rele' su D8** (attivo alto) e aggiorna un **OLED SSD1306**.
Tutto in locale: nessun cloud, nessuna latenza di rete, nessun dato audio che
lascia la scheda.

Gli sketch e gli script di questo capitolo sono app App Lab pronte da importare
(vedi Cap. 2); sono nel repository GitHub del libro.

## Modello: custom, non pre-addestrato

Questo progetto usa un modello **PERSONALIZZATO** addestrato su Edge Impulse con
almeno le classi `noise`, `accendi`, `spegni` (e opzionalmente `hey_arduino`).
Il modello Arduino pre-addestrato dell'esempio "Hey Arduino!" riconosce **solo**
la wake word "hey arduino" e non puo' classificare "accendi"/"spegni": per
quello vedere l'app `hey-arduino`. Qui il file modello si chiama
**`assistente_v1.eim`** per distinguerlo dal built-in.

Nella cartella `python` c'e' gia' un `assistente_v1.eim` di esempio, con le
classi `accendi`, `spegni`, `noise` e `unknown` (parole e suoni che non sono
comandi). E' stato addestrato con la voce dell'autore e meno di un minuto di
registrazioni per classe: serve per provare subito l'App, ma ogni tanto non
sente una parola o scatta da solo. Con la propria voce, il proprio ambiente e
qualche minuto di registrazioni per classe il riconoscimento migliora molto:
conviene addestrare un modello nuovo e sostituire il file.

### Addestramento e deploy (sintesi)

1. Su [edgeimpulse.com](https://edgeimpulse.com) creare un progetto e caricare
   i campioni audio delle parole (Data Acquisition), a 16 kHz mono.
2. Impulse Design: blocco **MFCC** (13 coefficienti) + blocco **NN Classifier**.
3. Training in cloud, poi Testing su dati non visti.
4. Deployment -> **Linux (AARCH64)** -> Build: si ottiene il file `.eim`.
5. Copiarlo su Arduino UNO Q e renderlo eseguibile:

   ```bash
   scp assistente_v1.eim arduino@192.168.1.xxx:/home/arduino/
   chmod +x /home/arduino/assistente_v1.eim
   ```

6. Copiarlo anche nella cartella `python` dell'App: l'App gira in un container
   che vede solo la propria cartella (montata come `/app`), non la home
   dell'utente. `main.py` lo cerca in `/app/python/assistente_v1.eim`, mentre
   `kws_base.py`, lanciato da terminale, usa `/home/arduino/assistente_v1.eim`.

   ```bash
   cp /home/arduino/assistente_v1.eim /home/arduino/ArduinoApps/assistente-vocale/python/
   ```

## Cosa fa

1. `main.py` (Linux) avvia un thread daemon con l'`AudioImpulseRunner` che legge
   dal microfono (`device_id=0`) e, su una finestra scorrevole di 1000 ms che
   avanza di 250 ms (un quarto della finestra), ripete l'inferenza a ogni passo.
   Sull'Arduino UNO Q ogni inferenza richiede circa 12 ms (11 ms di MFCC e
   meno di 1 ms di rete neurale, misurati con il modello di esempio).
2. Quando la classe con confidenza massima raggiunge la **soglia 0.75** e non e'
   `noise` o `unknown` (che non sono comandi e non devono far partire il
   cooldown), e se e' passato il **cooldown** (2 s):
   - `accendi` (o `hey_arduino`) -> `Bridge.call("rele_accendi", label)`;
   - `spegni` -> `Bridge.call("rele_spegni", label)`.

   Ogni comando riconosciuto compare nel tab Python della Console come
   `Comando: <parola> (<confidenza>)`.
3. L'MCU (`sketch/sketch.ino`) esegue la funzione corrispondente
   (`Bridge.provide_safe`), pilota il **rele' su D8** (attivo alto: `HIGH` =
   attivo, `LOW` = disattivo, `LOW` all'avvio) e aggiorna l'**OLED SSD1306**
   con l'ultima parola e lo stato del rele'. All'avvio l'OLED mostra
   `Parola: in ascolto` e `Rele: SPENTO`.

Lo script `kws_base.py` e' una versione di **prova senza Bridge**: stampa solo
le predizioni, utile per verificare modello e microfono prima
dell'integrazione. Si lancia da un terminale sulla scheda (non dalla Console di
App Lab, che non e' una shell):

```bash
cd /home/arduino/ArduinoApps/assistente-vocale/python
python3 kws_base.py
```

## Componenti e cablaggio

- Arduino UNO Q
- Hub USB-C del bundle + webcam USB (UVC, microfono UAC integrato; non fa parte del kit)
- Modulo rele' su **D8** (PB4), logica **attiva-alta** (`HIGH` = rele' attivo)
- Display **OLED SSD1306** 128x64 su I2C **0x3C** (SDA=D20, SCL=D21)

Il microfono UAC della webcam viene gestito automaticamente da ALSA. Con la
webcam collegata all'hub prima di accendere la scheda, la webcam compare come
`card 0, device 0` e l'audio integrato della scheda (`ArduinoImolaHPH`) come
card 1. Se la webcam si collega a scheda accesa i numeri possono cambiare:
verificare sempre con `arecord -l`.

## Preparazione del sistema

Servono solo per provare il modello da terminale con `kws_base.py`: dentro
l'App le dipendenze Python le installa App Lab da `requirements.txt` al primo
Run. Da un terminale su Arduino UNO Q (SSH, `adb shell` oppure, in modalita'
SBC, il terminale del desktop):

```bash
sudo apt-get update
sudo apt-get install -y python3-pip python3-pyaudio portaudio19-dev libsndfile1
pip3 install edge_impulse_linux numpy six opencv-python-headless --break-system-packages
```

Durante `apt-get install` puo' comparire la finestra "Daemons using outdated
libraries" (needrestart): confermare con Invio. `numpy`, `six` e
`opencv-python-headless` vanno installati insieme a `edge_impulse_linux`
perche' il pacchetto non li dichiara come dipendenze, ma li importa all'avvio
(anche per l'audio).

### Verifica del microfono e dell'indice audio

```bash
arecord -l
arecord -D hw:0,0 -f S16_LE -r 16000 -c 1 -d 3 test.wav
```

L'indice PortAudio usato da `main.py` e `kws_base.py` (`device_id=0`) puo' NON
coincidere con la card ALSA. Elencare i dispositivi PortAudio e,
se il microfono ha un altro indice, cambiare `device_id=0` nei due file:

```bash
python3 -c "import pyaudio; p=pyaudio.PyAudio(); [print(i, p.get_device_info_by_index(i)['name']) for i in range(p.get_device_count())]"
```

## Come si esegue

In App Lab aprire l'app "Assistente vocale", collegare la webcam a una porta
USB-A dell'hub e premere **Run**. L'unica porta USB-C della scheda e' occupata dall'hub
(alimentato con l'alimentatore 5 V / 3 A del kit), quindi App Lab deve
raggiungere la scheda via rete (modalita' Network) oppure si lavora sulla scheda
in modalita' SBC. App Lab compila lo sketch MCU, avvia `main.py` su Linux e
inizia ad ascoltare (nel tab Python compaiono `Assistente vocale attivo...` e
`Edge Impulse pronto — in ascolto...`). Pronunciare "accendi"/"spegni" a
~30 cm dalla webcam: il rele' scatta e l'OLED mostra parola e stato.

### Avvio automatico

Per far partire l'assistente a ogni accensione, attivare **Run at startup** dal
menu a freccia accanto al pulsante Run (in alcune versioni di App Lab la voce si
chiama "Run As Startup" ed e' nel menu dell'App, tre puntini). In alternativa,
da riga di comando:

```bash
arduino-app-cli properties set default user:assistente-vocale
arduino-app-cli app start user:assistente-vocale
```

## Librerie

### Sketch MCU (`sketch/sketch.yaml`)

- `U8g2 (2.36.19)` - display OLED SSD1306 (`U8G2_SSD1306_128X64_NONAME_F_HW_I2C`,
  indirizzo I2C predefinito 0x3C). Adafruit SSD1306 non compila con il core
  `arduino:zephyr` dell'Arduino UNO Q. Con `setCursor()` + `print()` la
  coordinata y e' la linea di base del testo, non il bordo superiore.
- `Arduino_RouterBridge` (comunicazione Bridge MCU/Linux) fa parte della
  piattaforma: si include nello sketch ma non va elencata in `sketch.yaml`.

### Python (`python/requirements.txt`)

- `edge_impulse_linux` - runtime Edge Impulse per Linux ARM (`AudioImpulseRunner`).
- PyAudio (acquisizione audio, basata su PortAudio e ALSA) e' gia' presente
  nell'immagine del container di App Lab e **non va elencato**: se compare in
  `requirements.txt`, `uv` prova a compilarlo dai sorgenti, nel container manca
  `gcc` e l'intera installazione fallisce.
- `time` e `threading` sono nella libreria standard; `arduino.app_utils` e'
  fornito da App Lab.

## Servizi Bridge

| Servizio        | Fornito da | Chiamato da | Significato                                   |
|-----------------|------------|-------------|-----------------------------------------------|
| `rele_accendi`  | MCU        | Linux       | Attiva il rele' (D8, HIGH) e aggiorna l'OLED  |
| `rele_spegni`   | MCU        | Linux       | Disattiva il rele' (D8, LOW) e aggiorna l'OLED |
| `stato`         | MCU        | Linux       | Ritorna lo stato del rele' ("on"/"off"); `main.py` non lo usa |

Le funzioni MCU (`void rele_accendi(String parola)`, `void rele_spegni(String
parola)`, `String leggi_stato()`) sono registrate con `Bridge.provide_safe`
perche' toccano l'hardware (rele' + OLED su I2C): vengono eseguite nel contesto
del `loop()`, che resta vuoto. Lato Python `Bridge.call` attende la fine della
funzione MCU e ne riceve l'eventuale valore di ritorno.

## Parametri del sistema

| Parametro               | Valore                          | Note                              |
|-------------------------|---------------------------------|-----------------------------------|
| Modello keyword         | `assistente_v1.eim`             | Custom (Edge Impulse)             |
| Parole attive           | "accendi", "spegni" (+ "hey arduino") | 2-3 classi + noise e unknown |
| Frequenza campionamento | 16000 Hz (16 kHz)               | Standard per speech               |
| Finestra analisi        | 1000 ms, passo 250 ms           | Sliding window (DSP)              |
| Feature extraction      | MFCC (13 coefficienti)          | Mel-Frequency Cepstral Coeff.     |
| Soglia confidenza       | `SOGLIA = 0.75` (75%)           | Bilanciamento falsi positivi      |
| Cooldown                | 2,0 s                           | Evita comandi duplicati           |
| Microfono               | Webcam USB UVC (UAC)            | `/dev/snd/*`, ALSA                |
| Risposta MCU            | Rele' D8 + OLED SSD1306         | Via `Bridge.call()`               |

Codice del Capitolo 13.
