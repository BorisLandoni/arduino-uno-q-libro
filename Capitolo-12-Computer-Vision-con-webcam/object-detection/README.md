# Object detection con il Brick Video Object Detection

Capitolo 12 - Arduino UNO Q. Riconosce gli oggetti nel flusso della webcam USB
del bundle con il **Brick `video_object_detection`** di App Lab e stampa nel tab
**Python** della Console etichetta, confidenza e riquadro di ogni rilevamento.

Gli sketch e gli script di questo capitolo sono app App Lab pronte da importare
(vedi Cap. 2); sono nel repository GitHub del libro.

## Come funziona

- `app.yaml` dichiara il Brick `arduino:video_object_detection`. All'avvio App
  Lab mette in esecuzione, accanto al container dell'app, il **model runner
  Edge Impulse** (`ei-models-runner`) con il modello **YoloX-Nano**, addestrato
  sul dataset COCO (80 classi, tra cui `person`, `cup`, `cell phone`, `chair`).
- In Python `VideoObjectDetection(confidence=0.5, debounce_sec=1.0)` apre la
  prima webcam USB collegata, invia i frame al model runner e scarta i
  rilevamenti sotto il 50%.
- `on_detect_all(callback)` riceve, per ogni frame con almeno un oggetto, un
  dizionario `{etichetta: [{"confidence": 0.87, "bounding_box_xyxy": (x1, y1, x2, y2)}, ...]}`.
  `debounce_sec=1.0` limita le chiamate a una al secondo.

Non c'e' sketch: l'MCU non serve. Non c'e' nulla da installare: il Brick
fornisce `arduino.app_bricks.video_objectdetection`.

## Componenti

- Arduino UNO Q
- Hub USB-C del bundle
- Webcam USB 1080p del bundle

Senza webcam App Lab non avvia l'app: `No Camera Device Found`.

## Scegliere una webcam precisa

```python
from arduino.app_peripherals.camera import Camera
webcam = Camera("usb:/dev/video2", resolution=(640, 480), fps=10)
rilevatore = VideoObjectDetection(camera=webcam, confidence=0.5)
```

Sulla scheda `/dev/video0` e `/dev/video1` sono il decoder e l'encoder video
Venus: senza il parametro `camera` il Brick li salta e sceglie da solo la prima
webcam USB.

## Esempi ufficiali di riferimento

- `examples:core-and-foundational/09-computer-vision/02-video-object-detection`
- `examples:bricks/arduino/video_objectdetection/01_basic_usage`,
  `02_count_objects`, `03_get_image`
- `examples:inspirational/video-generic-object-detection` (con pagina web)
