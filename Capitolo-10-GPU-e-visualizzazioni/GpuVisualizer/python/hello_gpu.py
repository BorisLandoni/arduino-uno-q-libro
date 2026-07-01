#!/usr/bin/env python3
# hello_gpu.py — primo rendering con OpenGL ES 3.1 su Adreno 702
#
# "Hello World" del rendering GPU: apre una finestra GLFW, compila due shader
# GLSL ES 3.00 e disegna un triangolo con i vertici colorati (rosso, verde,
# viola UNO Q). Il rasterizer dell'Adreno 702 interpola i colori per ogni
# pixel.
#
# Esecuzione (dal Terminal della scheda):
#   DISPLAY=:0 python3 hello_gpu.py                 # SBC mode, monitor HDMI
#   ssh -X arduino@<IP> "DISPLAY=:0 python3 ~/ArduinoApps/gpu_visualizer/hello_gpu.py"

import glfw
from OpenGL.GL import *
import numpy as np
import ctypes
import sys

VERTEX_SHADER = """
#version 300 es
in vec2 posizione;
in vec3 colore;
out vec3 v_colore;
void main() {
    gl_Position = vec4(posizione, 0.0, 1.0);
    v_colore = colore;
}
"""

FRAGMENT_SHADER = """
#version 300 es
precision mediump float;
in vec3 v_colore;
out vec4 fragColor;
void main() {
    fragColor = vec4(v_colore, 1.0);
}
"""


def compila_shader(sorgente, tipo):
    shader = glCreateShader(tipo)
    glShaderSource(shader, sorgente)
    glCompileShader(shader)
    if not glGetShaderiv(shader, GL_COMPILE_STATUS):
        log = glGetShaderInfoLog(shader).decode()
        raise RuntimeError(f"Errore shader: {log}")
    return shader


def main():
    if not glfw.init():
        sys.exit("Impossibile inizializzare GLFW")

    # Fix revisione: chiediamo esplicitamente un contesto OpenGL ES, non il
    # profilo desktop di default. Gli shader dichiarano "#version 300 es"
    # (GLSL ES 3.00): senza questo hint GLFW creerebbe un contesto desktop e
    # ci affideremmo a GL_ARB_ES3_compatibility, non garantito formalmente.
    glfw.window_hint(glfw.CLIENT_API, glfw.OPENGL_ES_API)
    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 0)

    finestra = glfw.create_window(
        640, 480, "Hello GPU - Arduino UNO Q", None, None)
    if not finestra:
        glfw.terminate()
        sys.exit("Impossibile creare la finestra")

    glfw.make_context_current(finestra)

    # Compila e collega gli shader
    vs = compila_shader(VERTEX_SHADER, GL_VERTEX_SHADER)
    fs = compila_shader(FRAGMENT_SHADER, GL_FRAGMENT_SHADER)
    prog = glCreateProgram()
    glAttachShader(prog, vs)
    glAttachShader(prog, fs)
    glLinkProgram(prog)

    # Vertici: (x, y, r, g, b) in coordinate normalizzate -1..+1
    vertici = np.array([
        -0.5, -0.5, 0.85, 0.15, 0.15,   # sinistra, rosso
         0.5, -0.5, 0.15, 0.85, 0.15,   # destra, verde
         0.0,  0.5, 0.20, 0.00, 0.52,   # cima, viola UNO Q (#340085)
    ], dtype=np.float32)

    vbo = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, vertici.nbytes, vertici, GL_STATIC_DRAW)

    stride = 5 * 4  # 5 float x 4 byte
    pos_loc = glGetAttribLocation(prog, "posizione")
    col_loc = glGetAttribLocation(prog, "colore")
    glEnableVertexAttribArray(pos_loc)
    glVertexAttribPointer(pos_loc, 2, GL_FLOAT, GL_FALSE, stride, None)
    glEnableVertexAttribArray(col_loc)
    glVertexAttribPointer(col_loc, 3, GL_FLOAT, GL_FALSE, stride,
                          ctypes.c_void_p(2 * 4))

    glClearColor(0.05, 0.05, 0.10, 1.0)  # sfondo quasi nero

    while not glfw.window_should_close(finestra):
        glClear(GL_COLOR_BUFFER_BIT)
        glUseProgram(prog)
        glDrawArrays(GL_TRIANGLES, 0, 3)
        glfw.swap_buffers(finestra)
        glfw.poll_events()

    glfw.terminate()


if __name__ == "__main__":
    main()
