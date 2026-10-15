# main.py — Assistente vocale con Edge Impulse + Bridge
import time, threading
from arduino.app_utils import App, Bridge
from edge_impulse_linux.audio import AudioImpulseRunner

MODELLO = "/app/python/assistente_v1.eim"
SOGLIA = 0.75
COOLDOWN = 2.0        # secondi tra un comando e il successivo

ultimo_cmd = 0

def loop_ascolto():
    global ultimo_cmd
    with AudioImpulseRunner(MODELLO) as runner:
        runner.init()
        print("Edge Impulse pronto — in ascolto...")
        for res, _ in runner.classifier(device_id=0):   # indice PortAudio del microfono (README)
            if "classification" not in res["result"]:
                continue
            pred = res["result"]["classification"]
            label = max(pred, key=pred.get)
            conf = pred[label]
            if conf < SOGLIA or label in ("noise", "unknown"):   # non sono comandi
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

threading.Thread(target=loop_ascolto, daemon=True).start()
print("Assistente vocale attivo. Diciamo: accendi / spegni")
App.run()
