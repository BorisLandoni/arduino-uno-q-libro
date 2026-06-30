# Script Python (Linux): gestisce la notifica di movimento dall'MCU
# Capitolo 3 — Arduino Bridge, notifiche asincrone.
#
# L'MCU rileva il movimento con un sensore PIR e invia una notifica
# unidirezionale (fire-and-forget) 'motion_detected' passando il
# timestamp millis() dell'MCU. La funzione registrata viene eseguita
# in un thread separato non appena il messaggio arriva.

from arduino.app_utils import App, Bridge
import datetime


def motion_detected(timestamp_ms):
    now = datetime.datetime.now().strftime('%H:%M:%S')
    print(f'[{now}] Movimento rilevato (MCU: {timestamp_ms}ms)')


# Il servizio 'motion_detected' e' lo stesso nome usato dall'MCU.
Bridge.provide('motion_detected', motion_detected)

App.run()
