# Guardiano Visivo (progetto completo)

Capitolo 12 - Arduino UNO Q. Progetto finale del capitolo: un sistema di
sorveglianza che usa la webcam USB del bundle per rilevare la presenza di
**persone** con YOLOv5n, notifica l'MCU via Bridge, attiva il **rele' su D8**
per 3 secondi e aggiorna il **display OLED** con l'orario, l'oggetto rilevato,
la confidenza e il contatore degli eventi.

Riunisce i pezzi visti nel capitolo: acquisizione webcam (V4L2/UVC), object
detection YOLOv5n (OpenCV DNN + OpenCL) e integrazione Bridge con azione fisica.

Gli sketch e gli script di questo capitolo sono app App Lab pronte da importare
(vedi Cap. 2); sono nel repository GitHub del libro.

## Cosa fa

1. Python carica `yolov5n.onnx` (OpenCV DNN, target OpenCL o CPU) e legge i
   frame dalla webcam a 720p, elaborandone 1 su 3 (~10 fps).
2. Filtra i rilevamenti sulla classe `person` (`CLASSI_TARGET`).
3. Alla prima persona con confidenza > 50%, e trascorsi almeno 8 secondi
   dall'ultimo alert, invia all'MCU `Bridge.notify("presenza_rilevata", nome,
   percentuale)`.
4. L'MCU (callback `provide_safe`) incrementa il contatore, **avvia** il rele'
   su D8 (attiva-bassa) e imposta i dati dell'OLED. Lo **spegnimento del rele'
   dopo 3 s** e l'**aggiornamento dell'OLED** avvengono nel `loop()`, fuori
   dalla callback RPC.

## Componenti e cablaggio

- Arduino UNO Q
- Hub USB-C del bundle
- Webcam USB 1080p del bundle (standard UVC)
- Modulo rele' (logica attiva-bassa)
- Display OLED SSD1306 128x64 (I2C)

### Collegamenti

- **Rele'**: pin di comando su **D8**. Logica attiva-bassa: `LOW` = eccitato
  (contatto chiuso), `HIGH` = a riposo. Fail-safe: all'avvio `HIGH` (rele' OFF).
- **OLED SSD1306**: I2C su D20 (SDA) e D21 (SCL), indirizzo `0x3C`.
- **Webcam**: porta USB-A dell'hub USB-C; Linux crea `/dev/video0`.

## Parametri del sistema (Tabella 12.1 del capitolo)

| Parametro                    | Valore / Descrizione                          |
|------------------------------|-----------------------------------------------|
| Risoluzione acquisizione     | 1280x720 px (720p)                            |
| Frame rate elaborazione      | ~10 fps (1 frame su 3 acquisiti)              |
| Modello AI                   | YOLOv5n, COCO 80 classi, ~1,9 M parametri     |
| Soglia confidenza            | 50% (`SOGLIA_CONF = 0.50`)                     |
| Accelerazione GPU            | Adreno 702 via OpenCL (`DNN_TARGET_OPENCL`)   |
| Latenza inferenza (CPU)      | ~800 ms/frame (Cortex-A53 quad-core)          |
| Latenza inferenza (GPU)      | ~150-200 ms/frame (Adreno 702)                |
| Intervallo alert Bridge      | 8 s tra un alert e il successivo              |
| Rele' attivazione            | D8, logica attiva-bassa, 3 s                  |
| OLED aggiornamento           | Oggetto, confidenza, contatore eventi         |

## Preparazione del modello YOLOv5n (ONNX)

Le release YOLOv5 pubblicano i pesi in `.pt`: il modello va esportato in ONNX.

```bash
pip3 install --break-system-packages ultralytics onnx
yolo export model=yolov5n.pt format=onnx imgsz=640
mv yolov5n.onnx /home/arduino/yolov5n.onnx
```

(Vedi l'app `object-detection` per l'alternativa con il repository ufficiale e
`export.py`.) Il file ONNX pesa circa 7-8 MB.

## Librerie

### Sketch MCU (`sketch/sketch.yaml`)

- `Arduino_RouterBridge` - comunicazione Bridge MCU/Linux.
- `Adafruit SSD1306` - display OLED.
- `Adafruit GFX Library` - dipendenza di SSD1306 (grafica).

Lo sketch include esplicitamente `Wire.h` e `Adafruit_GFX.h`, necessari alla
compilazione ma omessi nel frammento stampato nel capitolo.

### Python (`python/requirements.txt`)

- `opencv-python` - modulo DNN e acquisizione (in alternativa `python3-opencv`
  da apt).
- `numpy` - post-processing.

`time`, `threading` sono nella libreria standard; `arduino.app_utils` e' fornito
da App Lab.

## Servizi Bridge

| Servizio            | Fornito da | Chiamato da | Significato                                   |
|---------------------|------------|-------------|-----------------------------------------------|
| `presenza_rilevata` | MCU        | Python      | one-way: `(oggetto: str, confidenza: int %)`  |

La firma combacia: l'MCU registra `presenza_rilevata(String, int)`; Python invia
sempre 2 argomenti (stringa + intero).

## Come eseguire

1. Esportate il modello ONNX in `/home/arduino/yolov5n.onnx`.
2. Cablate rele' (D8) e OLED (I2C, 0x3C).
3. In Arduino App Lab importate questa cartella (anche via zip) come nuova App.
4. Caricate lo sketch MCU e avviate l'App. Ogni persona inquadrata con
   confidenza > 50% attiva il rele' per 3 secondi e aggiorna l'OLED con orario,
   oggetto, confidenza e contatore eventi.

## Fix applicati rispetto al testo del capitolo

- **Rele' non bloccante (fix chiave)**: il capitolo attivava il rele' con
  `digitalWrite(LOW); delay(3000); digitalWrite(HIGH)` **dentro** la callback
  Bridge. Un `delay(3000)` in una funzione RPC blocca il Bridge per 3 s e puo'
  far accodare/timeout-are le chiamate successive. Qui la callback salva
  `t_on = millis()` e lo spegnimento avviene nel `loop()`: la callback ritorna
  subito.
- **OLED aggiornato nel loop()**: il disegno OLED (relativamente lento) e'
  spostato fuori dalla callback RPC tramite un flag, coerente con la best
  practice `provide_safe`.
- **`Bridge.call` -> `Bridge.notify`**: la notifica e' one-way; `notify` non
  blocca il loop di visione in attesa di una risposta inesistente.
- **`provide` -> `provide_safe`** sull'MCU: la callback tocca l'hardware
  (rele'/OLED/Serial) e deve girare nel contesto del `loop()`.
- **URL modello**: esportazione da `.pt` a ONNX invece del download di un
  `yolov5n.onnx` inesistente nelle release (404).
- **NMSBoxes robusto**: `np.array(idx).flatten()` gestisce ritorno 1-D e 2-D.
- **OpenCV DNN, non ONNX Runtime**: tutto il codice usa `cv2.dnn`; l'install di
  `onnxruntime` citata nel testo non serve e non e' nei requirements. Fallback
  CPU esplicito via `cv2.ocl.haveOpenCL()`.
- Include MCU espliciti (`Wire.h`, `Adafruit_GFX.h`) e prototipi necessari alla
  compilazione.
