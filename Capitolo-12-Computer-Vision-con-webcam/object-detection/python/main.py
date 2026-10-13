"""
Cap. 12 - Arduino UNO Q - Object detection con il Brick Video Object Detection.

Il Brick (dichiarato in app.yaml) prende i frame dalla webcam USB e li passa al
modello YoloX-Nano (dataset COCO, 80 classi), che gira nel container del model
runner Edge Impulse. Per ogni frame restituisce etichetta, confidenza e
riquadro degli oggetti riconosciuti: qui li stampiamo nel tab Python.
"""
from arduino.app_utils import App
from arduino.app_bricks.video_objectdetection import VideoObjectDetection

SOGLIA = 0.5  # confidenza minima, da 0.0 a 1.0

# Senza il parametro camera il Brick usa la prima webcam USB collegata.
# Per sceglierne una precisa:
#   from arduino.app_peripherals.camera import Camera
#   webcam = Camera("usb:/dev/video2", resolution=(640, 480), fps=10)
#   rilevatore = VideoObjectDetection(camera=webcam, confidence=SOGLIA)
rilevatore = VideoObjectDetection(confidence=SOGLIA, debounce_sec=1.0)


def stampa_rilevamenti(rilevamenti: dict):
    # rilevamenti = {"person": [{"confidence": 0.87,
    #                            "bounding_box_xyxy": (x1, y1, x2, y2)}, ...], ...}
    for etichetta, oggetti in rilevamenti.items():
        for oggetto in oggetti:
            x1, y1, x2, y2 = oggetto["bounding_box_xyxy"]
            print(f"{etichetta}: {oggetto['confidence'] * 100:.0f}% "
                  f"riquadro ({x1:.0f}, {y1:.0f}) - ({x2:.0f}, {y2:.0f})")


rilevatore.on_detect_all(stampa_rilevamenti)

print(f"Object detection avviata, soglia {SOGLIA * 100:.0f}%")
App.run()
