#!/usr/bin/env python3
# main.py — App Lab entry point per l'App "gpu_visualizer" (Cap. 10)
#
# App Lab avvia questo file sull'MPU (Debian Linux). Il compito e' solo
# lanciare la dashboard OpenGL ES + OpenCL come processo separato, cosi'
# App Lab gestisce il ciclo di vita dell'applicazione e i log OpenCL/Mesa
# restano visibili nella Console.
#
# La dashboard richiede un display attivo (SBC mode con monitor HDMI, oppure
# SSH con X forwarding). Impostiamo DISPLAY=:0 per il display locale della
# scheda in modalita' SBC. Gli altri script del capitolo (hello_gpu.py,
# statistiche_gpu.py, grafico_temperatura.py) si lanciano a mano dal
# Terminal e non passano da qui.

import os
import subprocess

from arduino.app_utils import App

# Cartella dell'App (dove App Lab installa gli script Python di questa App).
QUI = os.path.dirname(os.path.abspath(__file__))
DASHBOARD = os.path.join(QUI, "dashboard_gpu.py")

# Ambiente con il display locale della scheda (SBC mode, :0 gia' attivo).
ambiente = dict(os.environ)
ambiente.setdefault("DISPLAY", ":0")

# Processo figlio NON bloccante: Popen ritorna subito, quindi App.run()
# viene raggiunto e App Lab resta in controllo (a differenza di un run()
# bloccante lanciato in linea).
subprocess.Popen(["python3", DASHBOARD], env=ambiente)

App.run()
