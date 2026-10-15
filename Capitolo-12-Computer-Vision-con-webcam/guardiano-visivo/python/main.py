"""
Cap. 12 - Arduino UNO Q - Progetto Guardiano Visivo.

Il Brick Video Object Detection analizza il flusso della webcam USB con il
modello YoloX-Nano (COCO). Quando nell'inquadratura compare una persona con
confidenza almeno del 50%, Python notifica l'MCU via Bridge: lo sketch eccita
il rele' su D8 per 3 secondi e aggiorna il display OLED.
"""
import time
from arduino.app_utils import App, Bridge
from arduino.app_bricks.video_objectdetection import VideoObjectDetection
import os

# ora italiana (la scheda usa il fuso UTC)
os.environ["TZ"] = "Europe/Rome"
time.tzset()

SOGLIA = 0.5             # confidenza minima (50%)
INTERVALLO_ALLARME = 8   # secondi minimi tra due allarmi

rilevatore = VideoObjectDetection(confidence=SOGLIA)
ultimo_allarme = 0.0


def controlla_persone(rilevamenti: dict):
    global ultimo_allarme
    persone = rilevamenti.get("person", [])
    if not persone:
        return
    ora = time.time()
    if ora - ultimo_allarme < INTERVALLO_ALLARME:
        return
    ultimo_allarme = ora
    percentuale = int(max(p["confidence"] for p in persone) * 100)
    print(f"[{time.strftime('%H:%M:%S')}] persona rilevata ({percentuale}%)")
    # Notifica one-way: l'MCU non restituisce nulla
    Bridge.notify("presenza_rilevata", "person", percentuale)


rilevatore.on_detect_all(controlla_persone)

print("Guardiano visivo attivo")
App.run()
