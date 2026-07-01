"""
Cap. 12 - Arduino UNO Q - Progetto Guardiano Visivo.
Sistema di sorveglianza: la webcam USB del bundle rileva la presenza di persone
con YOLOv5n (OpenCV DNN, target OpenCL Adreno 702 con fallback CPU). A ogni
rilevamento notifica l'MCU via Bridge, che attiva il rele' su D8 per 3 secondi
(non bloccante) e aggiorna il display OLED con oggetto, confidenza e contatore.

Modello: /home/arduino/yolov5n.onnx (vedi README per l'esportazione da .pt).
"""
from arduino.app_utils import App, Bridge
import cv2
import numpy as np
import time
import threading

# ---- Configurazione ------------------------------------------------
MODELLO = "/home/arduino/yolov5n.onnx"
SOGLIA_CONF = 0.50       # 50% confidenza minima
SOGLIA_NMS = 0.40        # Non-Maximum Suppression
INTERVALLO_ALERT = 8     # secondi tra alert consecutivi
CLASSI_TARGET = ["person"]  # aggiungere altre classi a piacere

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
# Target OpenCL per la GPU Adreno 702; fallback CPU se OpenCL non c'e'.
if cv2.ocl.haveOpenCL():
    net.setPreferableTarget(cv2.dnn.DNN_TARGET_OPENCL)
    print("OpenCL disponibile: inferenza su GPU Adreno 702")
else:
    net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
    print("OpenCL non disponibile: inferenza su CPU Cortex-A53")
print("Modello pronto")

# ---- Stato globale -------------------------------------------------
ultimo_alert = 0
lock = threading.Lock()
frame_count = 0


def loop_visione():
    global ultimo_alert, frame_count
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    print(f"Webcam: {int(cap.get(3))}x{int(cap.get(4))} - sorveglianza attiva")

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

        # Inferenza YOLOv5n
        blob = cv2.dnn.blobFromImage(frame, 1 / 255.0, (640, 640),
                                     swapRB=True, crop=False)
        net.setInput(blob)
        out = net.forward()

        # Post-processing
        h, w = frame.shape[:2]
        riquadri, confs, classi = [], [], []
        for det in out[0]:
            co = float(det[4])
            if co < SOGLIA_CONF:
                continue
            sc = det[5:5 + len(CLASSI_COCO)]
            ic = int(np.argmax(sc))
            cf = float(sc[ic]) * co
            if cf < SOGLIA_CONF:
                continue
            cx, cy, bw, bh = det[:4]
            riquadri.append([int((cx - bw / 2) * w / 640),
                             int((cy - bh / 2) * h / 640),
                             int(bw * w / 640), int(bh * h / 640)])
            confs.append(cf)
            classi.append(ic)

        idx = cv2.dnn.NMSBoxes(riquadri, confs, SOGLIA_CONF, SOGLIA_NMS)
        # NMSBoxes ritorna 1-D (OpenCV >= 4.5.4) o 2-D (versioni piu' vecchie):
        # flatten() rende l'iterazione robusta a entrambe.
        idx = np.array(idx).flatten()
        rilevamenti = [
            (CLASSI_COCO[classi[i]] if classi[i] < len(CLASSI_COCO) else "?",
             confs[i])
            for i in idx
            if (CLASSI_COCO[classi[i]] if classi[i] < len(CLASSI_COCO) else "?")
            in CLASSI_TARGET
        ]

        ora = time.time()
        with lock:
            if rilevamenti and (ora - ultimo_alert) > INTERVALLO_ALERT:
                ultimo_alert = ora
                nome, conf = rilevamenti[0]
                perc = int(conf * 100)
                print(f"[{time.strftime('%H:%M:%S')}] {nome} ({perc}%)")
                # Notifica one-way all'MCU (l'MCU non risponde)
                Bridge.notify("presenza_rilevata", nome, perc)

        time.sleep(0.05)


# Il worker parte PRIMA di App.run() (bloccante)
threading.Thread(target=loop_visione, daemon=True).start()

App.run()
