"""
Cap. 13 - Arduino UNO Q - Progetto Assistente vocale (Edge Impulse + Bridge).

Keyword spotting locale con modello Edge Impulse PERSONALIZZATO: il microfono
della webcam USB cattura l'audio, l'AudioImpulseRunner esegue l'inferenza sui
core ARM Cortex-A53 e, a ogni parola riconosciuta, chiama via Bridge i servizi
MCU che pilotano il rele' (D8) e l'OLED SSD1306.

Parole chiave:
  - "accendi" (e "hey_arduino") -> Bridge.call("rele_accendi") -> rele' ON
  - "spegni"                    -> Bridge.call("rele_spegni")  -> rele' OFF

Il riconoscimento gira su un thread daemon separato per non bloccare App.run().

Modello: /home/arduino/assistente_v1.eim  (custom Edge Impulse, formato Linux
AARCH64). Vedere il README per l'addestramento e il deploy del .eim.
"""
import os
import time
import threading

from arduino.app_utils import App, Bridge
from edge_impulse_linux.audio import AudioImpulseRunner

# ---- Configurazione ------------------------------------------------
MODELLO = "/home/arduino/assistente_v1.eim"
SOGLIA = 0.75          # confidenza minima per accettare una parola
COOLDOWN = 2.0         # secondi tra un comando e il successivo

# Indice del dispositivo audio PortAudio del microfono webcam. Corrisponde di
# norma alla card ALSA 1 (arecord -l), ma l'enumerazione PortAudio puo'
# differire: verificare con lo snippet nel README e, se serve, esportare la
# variabile d'ambiente KWS_DEVICE_ID.
DEVICE_ID = int(os.environ.get("KWS_DEVICE_ID", "1"))

ultimo_cmd = 0.0


def loop_ascolto():
    global ultimo_cmd
    with AudioImpulseRunner(MODELLO) as runner:
        model_info = runner.init()
        labels = model_info["model_parameters"]["labels"]
        print(f"Edge Impulse pronto - in ascolto... Classi: {labels}")

        for res, _ in runner.classifier(device_id=DEVICE_ID):
            if "classification" not in res:
                continue
            pred = res["classification"]
            label = max(pred, key=pred.get)
            conf = pred[label]
            if conf < SOGLIA or label == "noise":
                continue

            ora = time.time()
            if ora - ultimo_cmd < COOLDOWN:
                continue
            ultimo_cmd = ora

            print(f"Comando: {label} ({conf:.2f})")
            if label in ("accendi", "hey_arduino"):
                Bridge.call("rele_accendi", label)
            elif label == "spegni":
                Bridge.call("rele_spegni", label)


# Il worker parte PRIMA di App.run() (bloccante).
threading.Thread(target=loop_ascolto, daemon=True).start()
print("Assistente vocale attivo. Dite: accendi / spegni")

App.run()
