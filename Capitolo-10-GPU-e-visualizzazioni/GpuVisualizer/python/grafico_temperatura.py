#!/usr/bin/env python3
# grafico_temperatura.py — grafico real-time con OpenGL ES + SQLite
#
# Grafico a linee delle ultime 60 misurazioni di temperatura, aggiornato ogni
# 5 secondi leggendo dal database SQLite del progetto ambientale. I valori sono
# normalizzati in coordinate grafiche e disegnati come linea continua viola
# (#340085) sull'Adreno 702. Se il DB non e' disponibile, genera dati simulati.
#
# Esecuzione (dal Terminal della scheda):
#   DISPLAY=:0 python3 grafico_temperatura.py

import glfw
from OpenGL.GL import *
import numpy as np
import sqlite3
import time
import os

DB_PATH = os.path.expanduser('~/ArduinoApps/iot_ambientale/dati.db')
W, H = 800, 480
N_PUNTI = 60
VIOLA_GL = (0.20, 0.00, 0.52, 1.0)  # #340085 normalizzato 0..1
BG = (0.05, 0.05, 0.10, 1.0)

VERT_SRC = """
#version 300 es
uniform vec2 scala;
uniform vec2 offset;
in vec2 xy;
void main() {
    vec2 p = (xy + offset) * scala * 2.0 - vec2(1.0);
    gl_Position = vec4(p, 0.0, 1.0);
}
"""

FRAG_SRC = """
#version 300 es
precision mediump float;
uniform vec4 colore;
out vec4 fc;
void main() { fc = colore; }
"""


def leggi_temp(n=N_PUNTI):
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "SELECT temperatura FROM misurazioni ORDER BY id DESC LIMIT ?", (n,))
        dati = [r[0] for r in reversed(cur.fetchall())]
        conn.close()
        return dati if dati else [20.0] * n
    except Exception:
        import random
        return [20.0 + random.gauss(0, 0.5) for _ in range(n)]


def compila(src, tipo):
    s = glCreateShader(tipo)
    glShaderSource(s, src)
    glCompileShader(s)
    return s


def main():
    glfw.init()
    # Fix revisione: contesto OpenGL ES esplicito (gli shader sono #version 300 es).
    glfw.window_hint(glfw.CLIENT_API, glfw.OPENGL_ES_API)
    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 0)
    win = glfw.create_window(W, H, "Temperatura - Arduino UNO Q", None, None)
    glfw.make_context_current(win)

    vs = compila(VERT_SRC, GL_VERTEX_SHADER)
    fs = compila(FRAG_SRC, GL_FRAGMENT_SHADER)
    prog = glCreateProgram()
    glAttachShader(prog, vs)
    glAttachShader(prog, fs)
    glLinkProgram(prog)
    glUseProgram(prog)

    # Fix revisione: le location di uniform/attribute si ricavano UNA volta
    # dopo il link, non a ogni frame (evita ricerche ripetute nel programma).
    loc_scala = glGetUniformLocation(prog, "scala")
    loc_offset = glGetUniformLocation(prog, "offset")
    loc_colore = glGetUniformLocation(prog, "colore")
    pos_loc = glGetAttribLocation(prog, "xy")

    vbo = glGenBuffers(1)
    ultimo_agg = 0.0
    temperature = leggi_temp()

    while not glfw.window_should_close(win):
        adesso = time.time()
        if adesso - ultimo_agg > 5.0:
            temperature = leggi_temp()
            ultimo_agg = adesso

        n = len(temperature)
        t_min = min(temperature) - 1
        t_max = max(temperature) + 1
        x_vals = np.linspace(0.0, 1.0, n)
        y_vals = np.array([(t - t_min) / (t_max - t_min)
                           for t in temperature])

        vertici = np.column_stack([x_vals, y_vals]).astype(np.float32)

        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        glBufferData(GL_ARRAY_BUFFER, vertici.nbytes,
                     vertici, GL_DYNAMIC_DRAW)

        glClearColor(*BG)
        glClear(GL_COLOR_BUFFER_BIT)

        # Margine 10% su tutti i lati
        glUniform2f(loc_scala, 0.80, 0.80)
        glUniform2f(loc_offset, 0.10, 0.10)
        glUniform4f(loc_colore, *VIOLA_GL)

        glEnableVertexAttribArray(pos_loc)
        glVertexAttribPointer(pos_loc, 2, GL_FLOAT, GL_FALSE, 0, None)
        glLineWidth(2.0)
        glDrawArrays(GL_LINE_STRIP, 0, len(temperature))

        glfw.swap_buffers(win)
        glfw.poll_events()

    glfw.terminate()


if __name__ == "__main__":
    main()
