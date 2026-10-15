# Face detection con Haar Cascade

Capitolo 12 - Arduino UNO Q. Rileva volti frontali da una webcam USB
con i classificatori Haar Cascade **inclusi in OpenCV** (nessun download) e,
a ogni cambio di presenza, notifica l'MCU via Bridge. L'MCU accende il LED RGB
verde della scheda quando c'e' almeno un volto nel campo visivo.

Gli sketch e gli script di questo capitolo sono app App Lab pronte da importare
(vedi Cap. 2); sono nel repository GitHub del libro.

## Cosa fa

1. Python carica il classificatore Haar per volti frontali
   (`haarcascade_frontalface_default.xml`, percorso da `cv2.data.haarcascades`);
   se il file non si carica stampa un errore e termina con
   `raise SystemExit(1)`. Poi apre la webcam con `cv2.VideoCapture(0)`
   (`/dev/video0`) a 1280x720.
2. Il ciclo di visione gira in un thread daemon avviato prima di `App.run()`.
3. Ogni ciclo (~10 fps) converte il frame in scala di grigi, applica
   `equalizeHist` e chiama `detectMultiScale`.
4. Quando il numero di volti **cambia**, Python invia all'MCU la notifica
   one-way `Bridge.notify("presenza_rilevata", oggetto, confidenza)`:
   `("volto", 95)` se c'e' almeno un volto (confidenza indicativa),
   `("nessuno", 0)` quando il campo visivo torna vuoto.
5. L'MCU riceve la notifica nella funzione registrata con
   `Bridge.provide_safe("presenza_rilevata", ...)`, che la esegue nel contesto
   del `loop()` perche' usa `digitalWrite()` e `Serial`: accende (LOW,
   active-low) o spegne il canale verde del LED RGB 3 e scrive
   `Presenza: <oggetto> (<confidenza>%)` sul Serial Monitor.

Il Bridge e' usato **one-way** (Linux -> MCU): l'MCU non risponde, quindi lato
Python si usa `Bridge.notify` (fire-and-forget) e non `Bridge.call`.

## Componenti e cablaggio

- Arduino UNO Q
- Hub USB-C del bundle
- Webcam USB standard UVC (non fa parte del kit)

Nessun cablaggio esterno: il feedback usa il LED RGB 3 integrato (canale verde
`LED3_G`, pin `PH11`, active-low).
La webcam si collega a una porta USB-A dell'hub prima di accendere la scheda:
cosi' diventa `/dev/video0`. Se si collega a scheda accesa, i primi nodi sono
gia' del codec video Venus e la webcam diventa `/dev/video2`. Lo script apre l'indice 0 (`/dev/video0`): se
`v4l2-ctl --list-devices` mostra la webcam su un altro nodo, cambiare l'indice
in `cv2.VideoCapture()`.

## Parametri di detection

- `scaleFactor=1.1` - scansione a scale crescenti del 10% (equilibrio
  precisione/velocita').
- `minNeighbors=5` - filtro anti-falsi-positivi. Aumentarlo a 8-10 in scene con
  motivi ripetitivi (scaffali, grate, tessuti a pattern).
- `minSize=(60, 60)` - dimensione minima del volto in pixel.

## Librerie

### Sketch MCU (`sketch/sketch.yaml`)

Nessuna libreria da elencare: `Arduino_RouterBridge` (comunicazione Bridge
MCU/Linux) fa parte della piattaforma.

### Python (`python/requirements.txt`)

- Nessuna dipendenza da installare: OpenCV (`opencv-python-headless`) e numpy
  sono gia' presenti nell'immagine Python di App Lab. Non elencare
  `opencv-python` (l'import fallirebbe per la mancanza di `libGL.so.1`) ne'
  `opencv-python-headless` (uv rifiuta l'installazione). I classificatori Haar
  sono inclusi nel pacchetto: il percorso si ottiene con
  `cv2.data.haarcascades`. `time` e `threading` sono nella libreria standard;
  `arduino.app_utils` e' fornito da App Lab.

## Servizi Bridge

| Servizio            | Fornito da | Notificato da | Significato                                 |
|---------------------|------------|---------------|---------------------------------------------|
| `presenza_rilevata` | MCU        | Python        | one-way: `(oggetto: str, confidenza: int)`; confidenza 0 = nessuna presenza |

## Come eseguire

1. In Arduino App Lab importare questa cartella (anche via zip) come nuova App.
2. Premere Run: App Lab compila e carica lo sketch sull'MCU e avvia `main.py`.
3. Inquadrarsi con la webcam: nel tab Python della Console compare
   "Rilevati N volto/i nel campo visivo" e il LED RGB verde si accende. Uscendo
   dal campo visivo compare "Nessun volto rilevato" e il LED si spegne.

## Nota

Il capitolo mostra solo la parte Python di questo esempio; lo sketch MCU che
riceve la notifica e pilota il LED e' incluso nell'app.

Codice del Capitolo 12.
