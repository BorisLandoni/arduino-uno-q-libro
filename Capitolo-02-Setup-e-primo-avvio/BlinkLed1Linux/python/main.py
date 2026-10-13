# main.py
# Python (Linux): Blink LED1 rosso via /dev/leds/builtin/
# LED1 è controllato dall'MPU Qualcomm QRB2210 (Linux), non dall'MCU
import time
import threading
from arduino.app_utils import App
LED_PATH = "/dev/leds/builtin/led1_r/brightness"
def blink_linux():
    while True:
        with open(LED_PATH, 'w') as f:
            f.write("1")   # Accende LED1 rosso
        time.sleep(0.5)
        with open(LED_PATH, 'w') as f:
            f.write("0")   # Spegne LED1 rosso
        time.sleep(0.5)
# Avvia il blink in un thread separato per non bloccare App.run()
t = threading.Thread(target=blink_linux, daemon=True)
t.start()
App.run()
