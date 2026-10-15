# Test webcam - acquisizione frame

Capitolo 12 - Arduino UNO Q. Prima app del capitolo: verifica che la webcam
USB funzioni catturando un singolo frame e salvandolo su disco.
E' una app **solo Python** (nessuno sketch MCU, nessun Bridge): serve a
collaudare la webcam UVC prima di passare a face detection e object detection.

Gli sketch e gli script di questo capitolo sono app App Lab pronte da importare
(vedi Cap. 2); sono nel repository GitHub del libro.

## Cosa fa

1. Apre la webcam con `cv2.VideoCapture(0)`, cioe' il dispositivo `/dev/video0`.
2. Imposta la risoluzione a 1280x720 (720p) e attende 1 secondo che il sensore
   si stabilizzi.
3. Cattura un frame in formato BGR e lo salva come
   `test_webcam.jpg` nella cartella `python` dell'app (sulla scheda:
   `~/ArduinoApps/webcam-test/python/test_webcam.jpg`).
4. Stampa nel tab Python della Console risoluzione, numero di canali e percorso
   del file. Se la lettura fallisce stampa
   `ERRORE: impossibile leggere dalla webcam`.

## Componenti

- Arduino UNO Q
- Hub USB-C del bundle
- Webcam USB standard UVC / USB Video Class (non fa parte del kit)

Nessun cablaggio elettronico: Linux riconosce la webcam come dispositivo V4L2
senza driver aggiuntivi, con un nodo `/dev/videoN`.
La webcam si collega a una porta USB-A dell'hub prima di accendere la scheda:
cosi' diventa `/dev/video0`. Se si collega a scheda accesa, i primi nodi sono
gia' del codec video Venus e la webcam diventa `/dev/video2`. Lo script apre l'indice 0 (`/dev/video0`): se
`v4l2-ctl --list-devices` mostra la webcam su un altro nodo, cambiare l'indice
in `cv2.VideoCapture()`. Molte webcam USB arrivano a 1920x1080
(Full HD); qui usiamo 1280x720.

## Verifica preliminare della webcam

Da un terminale sulla scheda (per esempio via SSH):

```bash
# Verifica del nodo V4L2
ls /dev/video*

# Elenco dispositivi con nome completo
v4l2-ctl --list-devices

# Formati / risoluzioni / frame rate supportati
v4l2-ctl -d /dev/video0 --list-formats-ext
```

Se `v4l2-ctl` manca, installare il pacchetto: `sudo apt install v4l-utils`.

## Librerie

### Python (`python/requirements.txt`)

- Nessuna dipendenza da installare: OpenCV (`opencv-python-headless`) e numpy
  sono gia' presenti nell'immagine Python di App Lab. Non elencare
  `opencv-python`: l'import fallirebbe per la mancanza di `libGL.so.1`.
  `time` e' nella libreria standard.

### Sketch MCU

Nessuno: questa app non usa l'MCU. La cartella `sketch/` non e' inclusa.

## Come eseguire

1. In Arduino App Lab importare questa cartella (anche via zip) come nuova App.
2. Avviare l'App con Run. Nel tab Python della Console compare "Frame acquisito
   con successo!" con la risoluzione effettiva.
3. Aprire `~/ArduinoApps/webcam-test/python/test_webcam.jpg` dal desktop Debian oppure
   copiarlo sul PC con SCP:

```bash
scp arduino@<nome-scheda>.local:ArduinoApps/webcam-test/python/test_webcam.jpg .
```

## Note

- Se la lettura fallisce (`ret` falso), verificare che la webcam sia collegata
  a una porta dell'hub USB-C e su quale nodo `/dev/videoN` compare
  (`v4l2-ctl --list-devices`), poi usare quell'indice in `cv2.VideoCapture()`.

Codice del Capitolo 12.
