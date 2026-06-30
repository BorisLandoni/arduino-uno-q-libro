# Script Python (Linux): controlla il LED RGB sull'MCU
# Capitolo 3 — Arduino Bridge, pattern Linux -> MCU.
#
# Qui e' il loop Python a guidare il timing: scorre una sequenza di
# colori e per ciascuno chiama il servizio 'set_led' esposto dall'MCU.
# L'MCU attende passivamente nel suo loop() ed esegue il comando hardware.

import time
from arduino.app_utils import App, Bridge

colori = [
    (255, 0, 0, 'rosso'),
    (0, 255, 0, 'verde'),
    (0, 0, 255, 'blu'),
    (0, 0, 0, 'spento'),
]


def avvia(app):
    # Loop dei colori eseguito nella callback di start: non e' bloccante
    # per il Bridge, perche' App.run() resta comunque in coda.
    while True:
        for r, g, b, nome in colori:
            print(f'LED: {nome}')
            Bridge.call('set_led', r, g, b)  # chiama la funzione MCU
            time.sleep(1)


# avvia() viene eseguita all'avvio dell'app; App.run() mantiene attivo il Bridge.
App.on_start(avvia)
App.run()
