# Script Python (Linux) minimo per Boot Status LED
# Capitolo 3 — Arduino Bridge, pattern "LED di stato durante il boot".
#
# Questo esempio e' incentrato sullo sketch MCU: il LED_BUILTIN segnala
# quando Bridge.begin() ha completato l'handshake col router Linux.
# Lo script Python non espone ne' chiama servizi Bridge; serve solo a
# mantenere l'app viva e a confermare nella Console che Linux e' attivo.

from arduino.app_utils import App


def avvia(app):
    print('Linux pronto: il Bridge puo accettare connessioni dall MCU.')


App.on_start(avvia)
App.run()
