# Script Python (Linux): riceve i valori dei due assi dall'MCU
# Capitolo 3 — Arduino Bridge, esempio "axis" (template ufficiale App Lab).
#
# L'MCU campiona A0 (x) e A1 (y) del joystick e chiama 'axis(x, y)'.
# Qui i valori vengono stampati in tempo reale sulla Console (tab Main).

from arduino.app_utils import App, Bridge


def axis(x, y):
    print(f'x:\t{x}\ty:\t{y}')


# Registra il servizio 'axis': il nome e la firma (due interi)
# combaciano con Bridge.call("axis", x, y) dell'MCU.
Bridge.provide('axis', axis)

App.run()
