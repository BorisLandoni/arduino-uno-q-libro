"""
Cap. 13 - Arduino UNO Q - kws_base.py

Script di PROVA (senza Bridge): legge continuamente dal microfono della webcam
USB e stampa in console le predizioni del modello Edge Impulse. Serve a
verificare che il modello e il microfono funzionino PRIMA di integrarli con il
Bridge in main.py.

Uso (dalla Console App Lab o via SSH sull'Arduino UNO Q):
    python3 kws_base.py

Se il microfono non risponde, verificare l'indice del dispositivo con:
    python3 -c "import pyaudio; p=pyaudio.PyAudio(); \
        [print(i, p.get_device_info_by_index(i)['name']) \
         for i in range(p.get_device_count())]"
e, se necessario, esportare KWS_DEVICE_ID con l'indice corretto.
"""
import os
import time

from edge_impulse_linux.audio import AudioImpulseRunner

MODELLO = "/home/arduino/assistente_v1.eim"
SOGLIA = 0.75
# Indice PortAudio del microfono (default: card ALSA 1). Vedi nota sopra.
DEVICE_ID = int(os.environ.get("KWS_DEVICE_ID", "1"))


def main():
    with AudioImpulseRunner(MODELLO) as runner:
        model_info = runner.init()
        labels = model_info["model_parameters"]["labels"]
        print(f"Modello caricato. Classi: {labels}")
        print("In ascolto... (Ctrl+C per uscire)")

        for res, audio in runner.classifier(device_id=DEVICE_ID):
            if "classification" not in res:
                continue
            pred = res["classification"]
            # Classe con confidenza massima.
            top_label = max(pred, key=pred.get)
            top_conf = pred[top_label]
            if top_conf >= SOGLIA and top_label != "noise":
                print(f">>> {top_label} ({top_conf:.2f})")


if __name__ == "__main__":
    main()
