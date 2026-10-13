"""
Cap. 12 - Arduino UNO Q - Face detection con Haar Cascade.
Rileva volti frontali dalla webcam USB del bundle con i classificatori Haar
inclusi in OpenCV e notifica l'MCU via Bridge a ogni cambio di presenza.
L'MCU accende il LED RGB (verde) quando c'e' almeno un volto nel campo visivo.
"""
from arduino.app_utils import App, Bridge
import cv2
import time
import threading

# Classificatore Haar per volti frontali (incluso in OpenCV, nessun download)
# I classificatori Haar sono inclusi nel pacchetto OpenCV dell'app:
# cv2.data.haarcascades ne restituisce la cartella
CASCADE = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
face_cascade = cv2.CascadeClassifier(CASCADE)
if face_cascade.empty():
    print("ERRORE: file cascade non trovato")
    print(f"Verificate il percorso: {CASCADE}")
    raise SystemExit(1)

cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

print("Face detection attiva (App in esecuzione)")

volti_precedenti = 0


def loop_face():
    global volti_precedenti
    while True:
        ret, frame = cap.read()
        if not ret:
            time.sleep(0.5)
            continue

        # Haar lavora in scala di grigi: piu' veloce e preciso
        grigio = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        grigio = cv2.equalizeHist(grigio)  # migliora il contrasto

        # scaleFactor=1.1: scansione a scale crescenti del 10%
        # minNeighbors=5: filtro anti-falsi-positivi
        volti = face_cascade.detectMultiScale(
            grigio, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60)
        )
        n = len(volti)

        if n != volti_precedenti:
            volti_precedenti = n
            if n > 0:
                print(f"Rilevati {n} volto/i nel campo visivo")
                # Notifica one-way all'MCU: oggetto + confidenza indicativa
                Bridge.notify("presenza_rilevata", "volto", 95)
            else:
                print("Nessun volto rilevato")
                Bridge.notify("presenza_rilevata", "nessuno", 0)

        time.sleep(0.1)  # ~10 fps


# Il worker parte PRIMA di App.run() (bloccante)
threading.Thread(target=loop_face, daemon=True).start()

App.run()
