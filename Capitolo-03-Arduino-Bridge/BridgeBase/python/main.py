# Script Python (Linux): riceve un valore dall'MCU
# Esempio base di Bridge.provide() — Capitolo 3, Arduino Bridge.
#
# L'MCU campiona A0 e chiama la funzione remota 'leggi_sensore'
# passando il valore letto. Qui la funzione viene registrata con
# Bridge.provide() e si limita a stamparlo sulla Console (tab Main).

from arduino.app_utils import App, Bridge


def leggi_sensore(valore):
    print(f'Ricevuto dal MCU: {valore}')


# Il primo argomento e' il nome del servizio: deve coincidere
# esattamente con il nome usato dall'MCU in Bridge.call().
Bridge.provide('leggi_sensore', leggi_sensore)

# App.run() avvia il loop principale che mantiene attivo il Bridge.
# Va sempre come ultima riga.
App.run()
