# Test webcam - acquisizione frame

Capitolo 12 - Arduino UNO Q. Prima app del capitolo: verifica che la webcam
USB del bundle funzioni catturando un singolo frame e salvandolo su disco.
E' una app **solo Python** (nessuno sketch MCU, nessun Bridge): serve a
collaudare la webcam UVC prima di passare a face detection e object detection.

Gli sketch e gli script di questo capitolo sono app App Lab pronte da importare
(vedi Cap. 2); sono nel repository GitHub del libro.

## Cosa fa

1. Apre la webcam su `/dev/video0` con `cv2.VideoCapture(0)`.
2. Imposta la risoluzione a 1280x720 (720p) e attende 1 secondo che il sensore
   si stabilizzi.
3. Cattura un frame in formato BGR e lo salva come
   `test_webcam.jpg` nella cartella dell'app (sulla scheda:
   `~/ArduinoApps/webcam-test/test_webcam.jpg`).
4. Stampa in console risoluzione, numero di canali e percorso del file.

## Componenti

- Arduino UNO Q
- Hub USB-C del bundle
- Webcam USB 1080p del bundle (standard UVC / USB Video Class)

Nessun cablaggio elettronico: la webcam si collega a una porta USB-A dell'hub e
Linux la riconosce come dispositivo V4L2 senza driver aggiuntivi. Il nodo
`/dev/video0` compare automaticamente. La webcam del bundle offre fino a
1920x1080 a 30 fps (Full HD) e 1280x720 a 60 fps; qui usiamo 720p.

## Verifica preliminare della webcam

Dalla console Linux di App Lab (o via SSH):

```bash
# Verifica del nodo V4L2
ls /dev/video*

# Elenco dispositivi con nome completo
v4l2-ctl --list-devices

# Formati / risoluzioni / frame rate supportati
v4l2-ctl -d /dev/video0 --list-formats-ext
```

Se `v4l2-ctl` manca, installate il pacchetto: `sudo apt install v4l-utils`.

## Librerie

### Python (`python/requirements.txt`)

- Nessuna dipendenza da installare: OpenCV (`opencv-python-headless`) e numpy
  sono gia' presenti nell'immagine Python di App Lab. Non elencare
  `opencv-python`: l'import fallirebbe per la mancanza di `libGL.so.1`.
  `time` e' nella libreria standard.

### Sketch MCU

Nessuno: questa app non usa l'MCU. La cartella `sketch/` non e' inclusa.

## Come eseguire

1. In Arduino App Lab importate questa cartella (anche via zip) come nuova App.
2. Avviate l'App. In console compare "Frame acquisito con successo!" con la
   risoluzione effettiva.
3. Aprite `~/ArduinoApps/webcam-test/test_webcam.jpg` dal desktop Debian oppure copiatelo
   sul PC con SCP:

```bash
scp arduino@arduinoq.local:ArduinoApps/webcam-test/test_webcam.jpg .
```

## Note

- Se la lettura fallisce (`ret` falso), verificate che `/dev/video0` esista e
  che la webcam sia collegata a una porta dell'hub USB-C.
- Con due dispositivi video collegati, la seconda webcam sarebbe
  `cv2.VideoCapture(1)` (`/dev/video1`).
