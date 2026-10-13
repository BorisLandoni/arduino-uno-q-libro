# Python controlla il LED RGB sull'MCU
import time
from arduino.app_utils import App, Bridge

colori = [
    (255, 0, 0, 'rosso'),
    (0, 255, 0, 'verde'),
    (0, 0, 255, 'blu'),
    (0, 0, 0, 'spento'),
]

def loop():
    for r, g, b, nome in colori:
        print(f'LED: {nome}')
        Bridge.call('set_led', r, g, b)
        time.sleep(1)

App.run(user_loop=loop)
