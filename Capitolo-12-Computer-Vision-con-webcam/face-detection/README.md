# Face detection con Haar Cascade

Capitolo 12 - Arduino UNO Q. Rileva volti frontali dalla webcam USB del bundle
con i classificatori Haar Cascade **inclusi in OpenCV** (nessun download) e,
a ogni cambio di presenza, notifica l'MCU via Bridge. L'MCU accende il LED RGB
verde della scheda quando c'e' almeno un volto nel campo visivo.

Gli sketch e gli script di questo capitolo sono app App Lab pronte da importare
(vedi Cap. 2); sono nel repository GitHub del libro.

## Cosa fa

1. Python apre la webcam su `/dev/video0` e carica il classificatore Haar per
   volti frontali (`haarcascade_frontalface_default.xml`).
2. Ogni ciclo (~10 fps) converte il frame in scala di grigi, applica
   `equalizeHist` e chiama `detectMultiScale`.
3. Quando il numero di volti **cambia**, Python invia all'MCU la notifica
   one-way `Bridge.notify("presenza_rilevata", oggetto, confidenza)`.
4. L'MCU riceve la notifica su `Bridge.provide_safe("presenza_rilevata", ...)`
   e accende (LOW, active-low) o spegne il LED RGB verde.

Il Bridge e' usato **one-way** (Linux -> MCU): l'MCU non risponde, quindi lato
Python si usa `Bridge.notify` (fire-and-forget) e non `Bridge.call`.

## Componenti e cablaggio

- Arduino UNO Q
- Hub USB-C del bundle
- Webcam USB 1080p del bundle (standard UVC)

Nessun cablaggio esterno: il feedback usa il LED RGB integrato (canale verde,
pin `PH11`, active-low). La webcam si collega a una porta USB-A dell'hub e Linux
crea `/dev/video0`.

## Parametri di detection

- `scaleFactor=1.1` - scansione a scale crescenti del 10% (equilibrio
  precisione/velocita').
- `minNeighbors=5` - filtro anti-falsi-positivi. Aumentatelo a 8-10 in scene con
  motivi ripetitivi (scaffali, grate, tessuti a pattern).
- `minSize=(60, 60)` - dimensione minima del volto in pixel.

## Librerie

### Sketch MCU (`sketch/sketch.yaml`)

- `Arduino_RouterBridge` - comunicazione Bridge MCU/Linux.

### Python (`python/requirements.txt`)

- Nessuna dipendenza da installare: OpenCV (`opencv-python-headless`) e numpy
  sono gia' presenti nell'immagine Python di App Lab. Non elencare
  `opencv-python` (l'import fallirebbe per la mancanza di `libGL.so.1`) ne'
  `opencv-python-headless` (uv rifiuta l'installazione). I classificatori Haar
  sono inclusi nel pacchetto: il percorso si ottiene con
  `cv2.data.haarcascades`. `time` e `threading` sono nella libreria standard;
  `arduino.app_utils` e' fornito da App Lab.

## Servizi Bridge

| Servizio            | Fornito da | Chiamato da | Significato                                   |
|---------------------|------------|-------------|-----------------------------------------------|
| `presenza_rilevata` | MCU        | Python      | one-way: `(oggetto: str, confidenza: int)`; confidenza 0 = nessuna presenza |

## Come eseguire

1. In Arduino App Lab importate questa cartella (anche via zip) come nuova App.
2. Caricate lo sketch MCU e avviate l'App.
3. Inquadratevi con la webcam: in console compare "Rilevati N volto/i" e il LED
   RGB verde si accende. Uscendo dal campo visivo il LED si spegne.

## Fix applicati rispetto al testo del capitolo

- **`exit(1)` -> `raise SystemExit(1)`**: `exit()` (di `site`) puo' non essere
  disponibile in un'App Lab; `raise SystemExit(1)` e' equivalente e affidabile.
- **`Bridge.call` -> `Bridge.notify`**: il testo usa `Bridge.call` per una
  notifica che non attende risposta. `presenza_rilevata` e' one-way, quindi si
  usa la primitiva fire-and-forget `Bridge.notify`, che non blocca il loop di
  visione.
- **MCU con `provide_safe`**: la callback tocca l'hardware (digitalWrite/Serial)
  e va eseguita nel contesto del `loop()`, non nel thread RPC.
- Lo sketch MCU (assente nel frammento del capitolo, che mostra solo la parte
  Python) e' fornito qui per completezza.
