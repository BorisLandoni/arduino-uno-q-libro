# Script Python: riceve i valori degli assi dall'MCU
from arduino.app_utils import App, Bridge

def axis(x, y):
    print(f'x:\t{x}\ty:\t{y}')

Bridge.provide('axis', axis)
App.run()
