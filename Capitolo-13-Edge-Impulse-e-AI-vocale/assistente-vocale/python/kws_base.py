# kws_base.py — Keyword spotting base senza Bridge
import time
from edge_impulse_linux.audio import AudioImpulseRunner

MODELLO = "/home/arduino/assistente_v1.eim"
SOGLIA = 0.75

def main():
    with AudioImpulseRunner(MODELLO) as runner:
        model_info = runner.init()
        labels = model_info["model_parameters"]["labels"]
        print(f"Modello caricato. Classi: {labels}")
        print("In ascolto... (Ctrl+C per uscire)")
        for res, audio in runner.classifier(device_id=0):   # indice PortAudio del microfono (README)
            if "classification" in res["result"]:
                pred = res["result"]["classification"]
                # Trova la classe con confidenza massima
                top_label = max(pred, key=pred.get)
                top_conf = pred[top_label]
                if top_conf >= SOGLIA and top_label != "noise":
                    print(f">>> {top_label} ({top_conf:.2f})")

if __name__ == "__main__":
    main()
