# Object detection con YOLOv5n

Capitolo 12 - Arduino UNO Q. Rileva le 80 classi del dataset COCO dalla webcam
USB del bundle con il modello **YOLOv5n** (Nano) in formato ONNX, eseguito dal
modulo **OpenCV DNN** con target OpenCL (GPU Adreno 702, con fallback automatico
su CPU). A ogni rilevamento significativo notifica l'MCU via Bridge, rispettando
un intervallo minimo tra alert consecutivi. L'MCU da' un feedback visivo con il
LED RGB.

Gli sketch e gli script di questo capitolo sono app App Lab pronte da importare
(vedi Cap. 2); sono nel repository GitHub del libro.

## Cosa fa

1. Python carica `yolov5n.onnx` con `cv2.dnn.readNetFromONNX` e imposta il
   backend OpenCV con target OpenCL (o CPU se OpenCL non e' disponibile).
2. Legge i frame dalla webcam (`/dev/video0`, 720p) ed elabora 1 frame su 3.
3. Preprocessing con `blobFromImage` (640x640, normalizzazione [0,1], BGR->RGB),
   inferenza `net.forward()` (output `(1, 25200, 85)`), post-processing con
   filtro sulla confidenza e NMS.
4. Quando trova un oggetto sopra la soglia (50%) e sono passati almeno 8 secondi
   dall'ultimo alert, invia all'MCU `Bridge.notify("presenza_rilevata", nome,
   percentuale)`.
5. L'MCU riceve la notifica su `Bridge.provide_safe(...)` e lampeggia il LED RGB
   blu.

Il Bridge e' usato **one-way** (Linux -> MCU): lato Python si usa `Bridge.notify`
(fire-and-forget), non `Bridge.call`.

## Preparazione del modello YOLOv5n (ONNX)

Le release ufficiali YOLOv5 pubblicano i pesi in formato `.pt`, non `.onnx`:
il modello va **esportato** in ONNX. Dalla console Linux di App Lab (o via SSH):

```bash
# 1. Ambiente di esportazione (una tantum)
pip3 install --break-system-packages ultralytics onnx

# 2. Esportazione da yolov5n.pt a yolov5n.onnx (input 640x640)
#    Scarica automaticamente yolov5n.pt alla prima esecuzione.
yolo export model=yolov5n.pt format=onnx imgsz=640

# 3. Sposta il modello nel percorso atteso dallo script
mv yolov5n.onnx /home/arduino/yolov5n.onnx
```

In alternativa, con il repository ufficiale:

```bash
git clone https://github.com/ultralytics/yolov5
cd yolov5 && pip3 install --break-system-packages -r requirements.txt
python3 export.py --weights yolov5n.pt --include onnx --imgsz 640
mv yolov5n.onnx /home/arduino/yolov5n.onnx
```

Il file ONNX risultante pesa circa 7-8 MB (il modello ha ~1,9 milioni di
parametri).

## Componenti e cablaggio

- Arduino UNO Q
- Hub USB-C del bundle
- Webcam USB 1080p del bundle (standard UVC)

Nessun cablaggio esterno: il feedback usa il LED RGB integrato (canale blu, pin
`PH12`, active-low).

## Prestazioni e accelerazione

- **CPU (Cortex-A53)**: ~800 ms/frame.
- **GPU (Adreno 702 via OpenCL)**: nel caso migliore ~150-200 ms/frame (~5-6
  fps). L'accelerazione OpenCL nel modulo OpenCV DNN **non e' garantita** su
  tutti i build: se il target OpenCL non e' realmente attivo, OpenCV ricade su
  CPU. Lo script verifica `cv2.ocl.haveOpenCL()` e stampa il target scelto.

## Librerie

### Sketch MCU (`sketch/sketch.yaml`)

- `Arduino_RouterBridge` - comunicazione Bridge MCU/Linux.

### Python (`python/requirements.txt`)

- `opencv-python` - modulo DNN e acquisizione (in alternativa `python3-opencv`
  da apt, come nel capitolo).
- `numpy` - post-processing (argmax, NMS).

`time`, `threading` sono nella libreria standard; `arduino.app_utils` e' fornito
da App Lab.

## Servizi Bridge

| Servizio            | Fornito da | Chiamato da | Significato                                   |
|---------------------|------------|-------------|-----------------------------------------------|
| `presenza_rilevata` | MCU        | Python      | one-way: `(oggetto: str, confidenza: int %)`  |

## Come eseguire

1. Esportate il modello ONNX come sopra (`/home/arduino/yolov5n.onnx`).
2. In Arduino App Lab importate questa cartella (anche via zip) come nuova App.
3. Caricate lo sketch MCU e avviate l'App. In console compaiono gli alert con
   orario, classe e confidenza; il LED RGB blu lampeggia a ogni alert.

Per limitare le classi (per esempio solo `person`), filtrate `rilevamenti` sul
nome, come nel progetto `guardiano-visivo`.

## Fix applicati rispetto al testo del capitolo

- **URL del modello**: il capitolo scaricava
  `.../yolov5/releases/download/v7.0/yolov5n.onnx`, che non esiste (le release
  pubblicano `.pt`, non `.onnx`; `wget` fallirebbe con 404). Qui il README
  documenta l'esportazione da `yolov5n.pt` a ONNX.
- **NMSBoxes robusto**: `np.array(indici).flatten()` gestisce sia il ritorno
  1-D (OpenCV >= 4.5.4) sia quello 2-D delle versioni piu' vecchie.
- **`Bridge.call` -> `Bridge.notify`**: la notifica e' one-way, quindi non deve
  bloccare il loop di visione.
- **OpenCV DNN, non ONNX Runtime**: tutto il codice del capitolo usa `cv2.dnn`.
  L'installazione di `onnxruntime` citata nel testo non serve per questo codice
  e qui non e' inclusa nei requirements.
- **Fallback CPU esplicito**: si controlla `cv2.ocl.haveOpenCL()` prima di
  impostare `DNN_TARGET_OPENCL`, cosi' su build senza OpenCL si usa la CPU senza
  errori.
