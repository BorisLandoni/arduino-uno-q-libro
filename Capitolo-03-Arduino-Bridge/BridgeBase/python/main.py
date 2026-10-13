from arduino.app_utils import App, Bridge

def leggi_sensore(valore):
    print(f'Ricevuto dall\'MCU: {valore}')

Bridge.provide('leggi_sensore', leggi_sensore)
App.run()
