"""
Cap. 12 - Arduino UNO Q - Computer Vision con webcam.
Test di acquisizione: cattura un singolo frame dalla webcam USB 1080p del
bundle (/dev/video0) e lo salva su disco. App solo Python, senza MCU/Bridge:
serve a collaudare la webcam UVC prima di passare alla face/object detection.
"""
import os
import cv2
import time

# Apertura della webcam su /dev/video0 (indice 0)
cap = cv2.VideoCapture(0)

# Configurazione risoluzione 1280x720 (720p)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

# Attendiamo che il sensore della webcam si stabilizzi
time.sleep(1)

ret, frame = cap.read()
if ret:
    # Salviamo nella cartella dell'app (sulla scheda:
    # ~/ArduinoApps/webcam-test/test_webcam.jpg): /home/arduino scritto
    # dall'app resterebbe chiuso dentro il container
    percorso = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "test_webcam.jpg")
    percorso = os.path.normpath(percorso)
    cv2.imwrite(percorso, frame)
    print("Frame acquisito con successo!")
    print(f"Risoluzione: {frame.shape[1]}x{frame.shape[0]} px")
    print(f"Canali: {frame.shape[2]} (BGR)")
    print(f"Immagine salvata in: {percorso}")
else:
    print("ERRORE: impossibile leggere dalla webcam")
    print("Verificate che /dev/video0 esista e la webcam sia collegata")

cap.release()
