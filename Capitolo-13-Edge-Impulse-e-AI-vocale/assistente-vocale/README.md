# Assistente vocale (Edge Impulse + Bridge)

Capitolo 13 - Arduino UNO Q. Assistente vocale locale con **keyword spotting**:
il microfono della webcam USB del bundle cattura l'audio, un modello Edge
Impulse **personalizzato** riconosce le parole "accendi"/"spegni" e, via Bridge,
l'MCU attiva un **rele' su D8** (active-low) e aggiorna un **OLED SSD1306**.
Tutto in locale: nessun cloud, nessuna latenza di rete, nessun dato audio che
lascia la scheda.

Gli sketch e gli script di questo capitolo sono app App Lab pronte da importare
(vedi Cap. 2); sono nel repository GitHub del libro.

## Modello: custom, non pre-addestrato

Questo progetto usa un modello **PERSONALIZZATO** addestrato su Edge Impulse con
almeno le classi `noise`, `accendi`, `spegni` (e opzionalmente `hey_arduino`).
Il modello Arduino pre-addestrato "Hey Arduino" riconosce **solo** la wake word
"hey arduino" e non puo' classificare "accendi"/"spegni": per quello vedere
l'app `hey-arduino`. Qui il file modello si chiama **`assistente_v1.eim`** per
distinguerlo dal built-in.

### Addestramento e deploy (sintesi)

1. Su [edgeimpulse.com](https://edgeimpulse.com) creare un progetto e caricare
   i campioni audio delle parole (Data Acquisition), a 16 kHz mono.
2. Impulse Design: blocco **MFCC** (13 coefficienti) + blocco **NN Classifier**.
3. Training in cloud, poi Testing su dati non visti.
4. Deployment -> **Linux (AARCH64)** -> Build: si ottiene il file `.eim`.
5. Copiarlo sull'Arduino UNO Q e rinominarlo/salvarlo come
   `/home/arduino/assistente_v1.eim`:

   ```bash
   scp assistente_v1.eim arduino@192.168.1.xxx:/home/arduino/
   chmod +x /home/arduino/assistente_v1.eim
   ```

## Cosa fa

1. `main.py` (Linux) avvia un thread daemon con l'`AudioImpulseRunner` che legge
   dal microfono (`device_id`) ed esegue l'inferenza ogni ~100 ms su una
   finestra scorrevole di 1000 ms.
2. Quando la classe con confidenza massima supera la **soglia 0.75** e non e'
   `noise`, e se e' passato il **cooldown** (2 s):
   - `accendi` (o `hey_arduino`) -> `Bridge.call("rele_accendi", label)`;
   - `spegni` -> `Bridge.call("rele_spegni", label)`.
3. L'MCU (`sketch/sketch.ino`) esegue la callback corrispondente
   (`Bridge.provide_safe`), pilota il **rele' su D8** (active-low: `LOW`=attivo,
   `HIGH`=disattivo) e aggiorna l'**OLED SSD1306** con l'ultima parola e lo
   stato del rele'.

Lo script `kws_base.py` e' una versione di **prova senza Bridge**: stampa solo
le predizioni in console, utile per verificare modello e microfono prima
dell'integrazione.

## Componenti e cablaggio

- Arduino UNO Q
- Hub USB-C del bundle + webcam USB 1080p (UVC, microfono UAC integrato)
- Modulo rele' su **D8** (PB4), logica **attiva-bassa** (`LOW` = rele' attivo)
- Display **OLED SSD1306** 128x64 su I2C **0x3C** (SDA=D20, SCL=D21)

Il microfono UAC della webcam viene gestito automaticamente da ALSA. Verificare
con `arecord -l` (compare come `card 1, device 0`).

## Preparazione del sistema

Da shell sull'Arduino UNO Q (Console App Lab -> Main tab, oppure SSH):

```bash
sudo apt-get update
sudo apt-get install -y python3-pyaudio portaudio19-dev libsndfile1
pip3 install edge_impulse_linux --break-system-packages
```

### Verifica del microfono e dell'indice audio

```bash
arecord -l                                   # deve elencare la webcam (card 1)
arecord -D hw:1,0 -f S16_LE -r 16000 -c 1 -d 3 test.wav && aplay test.wav
```

L'indice PortAudio usato da `main.py`/`kws_base.py` (`device_id`) puo' NON
coincidere con la card ALSA. Elencare i dispositivi PortAudio e, se serve,
esportare `KWS_DEVICE_ID`:

```bash
python3 -c "import pyaudio; p=pyaudio.PyAudio(); \
    [print(i, p.get_device_info_by_index(i)['name']) \
     for i in range(p.get_device_count())]"
export KWS_DEVICE_ID=1     # indice corretto secondo l'output sopra
```

## Come si esegue

In App Lab, apri l'app "Assistente vocale", collega la webcam USB e premi
**Run**. App Lab compila lo sketch MCU, avvia `main.py` su Linux e inizia ad
ascoltare. Pronuncia "accendi"/"spegni" a ~30 cm dalla webcam: il rele' scatta e
l'OLED mostra parola e stato.

### Avvio automatico

Per far partire l'assistente a ogni accensione, usa **Run at Startup** dal menu
dell'App (tre puntini). In alternativa, da riga di comando:

```bash
arduino-app-cli properties set default assistente-vocale
arduino-app-cli start assistente-vocale
```

## Librerie

### Sketch MCU (`sketch/sketch.yaml`)

- `Arduino_RouterBridge` - comunicazione Bridge MCU/Linux.
- `Adafruit SSD1306` + `Adafruit GFX Library` - display OLED.

### Python (`python/requirements.txt`)

- `edge_impulse_linux` - runtime Edge Impulse per Linux ARM (`AudioImpulseRunner`).
- `pyaudio` - acquisizione audio via ALSA (richiede i pacchetti di sistema
  `python3-pyaudio` / `portaudio19-dev` / `libsndfile1`).
- `time`, `threading`, `os` sono nella libreria standard; `arduino.app_utils` e'
  fornito da App Lab.

## Servizi Bridge

| Servizio        | Fornito da | Chiamato da | Significato                                   |
|-----------------|------------|-------------|-----------------------------------------------|
| `rele_accendi`  | MCU        | Linux       | Attiva il rele' (D8, LOW) e aggiorna l'OLED   |
| `rele_spegni`   | MCU        | Linux       | Disattiva il rele' (D8, HIGH) e aggiorna l'OLED |
| `stato`         | MCU        | Linux       | Ritorna lo stato del rele' ("on"/"off")       |

Le callback MCU sono registrate con `Bridge.provide_safe` perche' toccano
l'hardware (rele' + OLED su I2C): App Lab le esegue nel contesto del `loop()`.
Lato Python si usa `Bridge.call` (attende la conferma `ctx.success()`).

## Parametri del sistema (Tab. 13.1)

| Parametro               | Valore                          | Note                              |
|-------------------------|---------------------------------|-----------------------------------|
| Modello keyword         | `assistente_v1.eim`             | Custom (Edge Impulse)             |
| Parole attive           | "accendi", "spegni" (+ "hey arduino") | 2-3 classi + noise          |
| Frequenza campionamento | 16000 Hz (16 kHz)               | Standard per speech               |
| Finestra analisi        | 1000 ms, hop 100 ms             | Sliding window (DSP)              |
| Feature extraction      | MFCC (13 coefficienti)          | Mel-Frequency Cepstral Coeff.     |
| Soglia confidenza       | 0.75 (75%)                      | Bilanciamento falsi positivi      |
| Cooldown                | 2,0 s                           | Evita comandi duplicati           |
| Microfono               | Webcam USB UVC (UAC)            | `/dev/snd/*`, ALSA                |
| Risposta MCU            | Rele' D8 + OLED SSD1306         | Via `Bridge.call()`               |
