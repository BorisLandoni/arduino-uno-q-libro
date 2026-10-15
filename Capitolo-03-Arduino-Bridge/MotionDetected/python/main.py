# Python: gestisce la notifica
from arduino.app_utils import App, Bridge
import datetime
import os, time

# ora italiana (la scheda usa il fuso UTC)
os.environ["TZ"] = "Europe/Rome"
time.tzset()

def motion_detected(timestamp_ms):
    now = datetime.datetime.now().strftime('%H:%M:%S')
    print(f'[{now}] Movimento rilevato (MCU: {timestamp_ms} ms)')

Bridge.provide('motion_detected', motion_detected)
App.run()
