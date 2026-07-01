"""
Cap. 12 - Arduino UNO Q - Object detection con YOLOv5n (OpenCV DNN).
Rileva le 80 classi COCO dalla webcam USB del bundle con il modello YOLOv5n in
formato ONNX, eseguito dal modulo OpenCV DNN con target OpenCL (GPU Adreno 702,
con fallback automatico su CPU). A ogni rilevamento significativo notifica l'MCU
via Bridge, rispettando un intervallo minimo tra alert consecutivi.

Modello: /home/arduino/yolov5n.onnx (vedi README per l'esportazione da .pt).
"""
from arduino.app_utils import App, Bridge
import cv2
import numpy as np
import time
import threading

# ---- Configurazione ------------------------------------------------
MODELLO = "/home/arduino/yolov5n.onnx"
SOGLIA_CONF = 0.50      # 50% confidenza minima
SOGLIA_NMS = 0.40       # Non-Maximum Suppression
INTERVALLO_ALERT = 8    # secondi minimi tra alert consecutivi

# Tutte le 80 classi COCO: YOLOv5n usa gli indici per il riconoscimento
CLASSI_COCO = [
    "person", "bicycle", "car", "motorcycle", "airplane",
    "bus", "train", "truck", "boat", "traffic light",
    "fire hydrant", "stop sign", "parking meter", "bench", "bird",
    "cat", "dog", "horse", "sheep", "cow",
    "elephant", "bear", "zebra", "giraffe", "backpack",
    "umbrella", "handbag", "tie", "suitcase", "frisbee",
    "skis", "snowboard", "sports ball", "kite", "baseball bat",
    "baseball glove", "skateboard", "surfboard", "tennis racket", "bottle",
    "wine glass", "cup", "fork", "knife", "spoon",
    "bowl", "banana", "apple", "sandwich", "orange",
    "broccoli", "carrot", "hot dog", "pizza", "donut",
    "cake", "chair", "couch", "potted plant", "bed",
    "dining table", "toilet", "tv", "laptop", "mouse",
    "remote", "keyboard", "cell phone", "microwave", "oven",
    "toaster", "sink", "refrigerator", "book", "clock",
    "vase", "scissors", "teddy bear", "hair drier", "toothbrush",
]

# ---- Caricamento modello -------------------------------------------
print("Caricamento YOLOv5n (OpenCV DNN, target OpenCL Adreno 702)...")
net = cv2.dnn.readNetFromONNX(MODELLO)
net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
# Target OpenCL per sfruttare la GPU Adreno 702; se OpenCL non e' disponibile
# OpenCV effettua automaticamente il fallback su CPU.
if cv2.ocl.haveOpenCL():
    net.setPreferableTarget(cv2.dnn.DNN_TARGET_OPENCL)
    print("OpenCL disponibile: inferenza su GPU Adreno 702")
else:
    net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
    print("OpenCL non disponibile: inferenza su CPU Cortex-A53")
print("Modello pronto")


def rileva_oggetti(frame, soglia=SOGLIA_CONF, nms_soglia=SOGLIA_NMS):
    """Ritorna la lista di (classe, confidenza) rilevati nel frame."""
    h, w = frame.shape[:2]
    # Preprocessing: blob 640x640, normalizzazione [0,1], BGR -> RGB
    blob = cv2.dnn.blobFromImage(frame, 1 / 255.0, (640, 640),
                                 swapRB=True, crop=False)
    net.setInput(blob)
    output = net.forward()  # shape: (1, 25200, 85)

    riquadri, confidenze, classi = [], [], []
    for det in output[0]:
        conf_obj = float(det[4])
        if conf_obj < soglia:
            continue
        punteggi = det[5:5 + len(CLASSI_COCO)]
        id_cl = int(np.argmax(punteggi))
        conf = float(punteggi[id_cl]) * conf_obj
        if conf < soglia:
            continue
        cx, cy, bw, bh = det[:4]
        x = int((cx - bw / 2) * w / 640)
        y = int((cy - bh / 2) * h / 640)
        riquadri.append([x, y, int(bw * w / 640), int(bh * h / 640)])
        confidenze.append(conf)
        classi.append(id_cl)

    # NMS: elimina i riquadri sovrapposti
    indici = cv2.dnn.NMSBoxes(riquadri, confidenze, soglia, nms_soglia)
    # NMSBoxes ritorna un array 1-D (OpenCV >= 4.5.4) o 2-D (versioni piu'
    # vecchie): flatten() rende l'iterazione robusta a entrambe.
    indici = np.array(indici).flatten()
    return [
        (CLASSI_COCO[classi[i]] if classi[i] < len(CLASSI_COCO) else "?",
         confidenze[i])
        for i in indici
    ]


ultimo_alert = 0


def loop_visione():
    global ultimo_alert
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    print(f"Webcam: {int(cap.get(3))}x{int(cap.get(4))} - object detection attiva")

    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            time.sleep(1)
            cap = cv2.VideoCapture(0)
            continue

        frame_count += 1
        # Elabora 1 frame su 3 (~10 fps) per bilanciare il carico CPU/GPU
        if frame_count % 3 != 0:
            time.sleep(0.033)
            continue

        rilevamenti = rileva_oggetti(frame)
        ora = time.time()
        if rilevamenti and (ora - ultimo_alert) > INTERVALLO_ALERT:
            ultimo_alert = ora
            nome, conf = rilevamenti[0]  # oggetto con confidenza piu' alta
            perc = int(conf * 100)
            print(f"[{time.strftime('%H:%M:%S')}] Alert Bridge: {nome} ({perc}%)")
            # Notifica one-way all'MCU (l'MCU non risponde)
            Bridge.notify("presenza_rilevata", nome, perc)

        time.sleep(0.05)


# Il worker parte PRIMA di App.run() (bloccante)
threading.Thread(target=loop_visione, daemon=True).start()

App.run()
