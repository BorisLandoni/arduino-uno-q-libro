#!/usr/bin/env python3
# dashboard_gpu.py — dashboard OpenGL ES + OpenCL completa
#
# Progetto completo del capitolo: combina i tre strumenti visti prima.
#   - OpenGL ES 3.1 -> tre grafici a linee sovrapposti (temperatura, umidita,
#     pressione) in una finestra 1280x720;
#   - OpenCL 2.0    -> statistiche (media, min, max, dev.std) calcolate dalla
#     GPU Adreno 702 e stampate in console;
#   - SQLite        -> dati storici letti dal database del progetto ambientale.
#
# I dati si aggiornano ogni 5 secondi. E' il file lanciato da main.py quando
# l'App gpu_visualizer viene avviata da App Lab.
#
# Nota didattica: il kernel OpenCL gira su un solo work-item con loop seriale
# (global_size=(1,)). E' una semplificazione voluta, adeguata ai dataset
# piccoli del capitolo (120 campioni per serie).

import glfw
from OpenGL.GL import *
import pyopencl as cl
import numpy as np
import sqlite3
import time
import os

DB_PATH = os.path.expanduser('~/ArduinoApps/iot_ambientale/dati.db')
W, H = 1280, 720
N = 120  # ultimi 120 campioni

KERNEL_STATS = """
__kernel void stats(__global const float* d, __global float* o, const int n)
{
    float s = 0.0f, s2 = 0.0f, mn = d[0], mx = d[0];
    for (int i = 0; i < n; i++) {
        float v = d[i]; s += v; s2 += v * v;
        if (v < mn) mn = v; if (v > mx) mx = v;
    }
    float m = s / n;
    o[0] = m; o[1] = mn; o[2] = mx; o[3] = sqrt(s2 / n - m * m);
}
"""

VERT = """
#version 300 es
in vec2 xy;
uniform float yb;   /* baseline verticale 0..1 */
uniform float ys;   /* scala verticale banda grafico */
uniform vec2 xr;    /* range x dei dati */
uniform vec2 yr;    /* range y dei dati */
void main() {
    float xn = (xy.x - xr.x) / (xr.y - xr.x) * 0.90 + 0.05;
    float yn = (xy.y - yr.x) / (yr.y - yr.x);
    float yc = yb + yn * ys;
    gl_Position = vec4(xn * 2.0 - 1.0, yc * 2.0 - 1.0, 0.0, 1.0);
}
"""

FRAG = """
#version 300 es
precision mediump float;
uniform vec3 col;
out vec4 fc;
void main() { fc = vec4(col, 1.0); }
"""

BANDE = [
    {"col": (0.90, 0.20, 0.20), "yb": 0.67, "ys": 0.28, "nome": "Temperatura"},
    {"col": (0.20, 0.55, 0.90), "yb": 0.35, "ys": 0.28, "nome": "Umidita   "},
    {"col": (0.20, 0.80, 0.40), "yb": 0.03, "ys": 0.28, "nome": "Pressione "},
]


def leggi_db(n):
    try:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "SELECT temperatura,umidita,pressione FROM misurazioni "
            "ORDER BY id DESC LIMIT ?", (n,))
        righe = list(reversed(cur.fetchall()))
        conn.close()
        t, u, p = zip(*righe)
        return [np.array(t, np.float32), np.array(u, np.float32),
                np.array(p, np.float32)]
    except Exception:
        return None


def stats_gpu(ctx, queue, prg, dati):
    mf = cl.mem_flags
    d_buf = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=dati)
    out = np.zeros(4, np.float32)
    o_buf = cl.Buffer(ctx, mf.WRITE_ONLY, out.nbytes)
    prg.stats(queue, (1,), None, d_buf, o_buf, np.int32(len(dati)))
    cl.enqueue_copy(queue, out, o_buf)
    queue.finish()
    return out  # [media, min, max, dev_std]


def compila(src, tipo):
    s = glCreateShader(tipo)
    glShaderSource(s, src)
    glCompileShader(s)
    return s


def main():
    # OpenCL — GPU Adreno 702
    ctx = cl.create_some_context(interactive=False)
    queue = cl.CommandQueue(ctx)
    prg = cl.Program(ctx, KERNEL_STATS).build()

    # GLFW + OpenGL ES
    glfw.init()
    # Fix revisione: contesto OpenGL ES esplicito (shader #version 300 es).
    glfw.window_hint(glfw.CLIENT_API, glfw.OPENGL_ES_API)
    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 0)
    win = glfw.create_window(W, H, "Dashboard GPU - Arduino UNO Q", None, None)
    glfw.make_context_current(win)

    vs = compila(VERT, GL_VERTEX_SHADER)
    fs = compila(FRAG, GL_FRAGMENT_SHADER)
    prog = glCreateProgram()
    glAttachShader(prog, vs)
    glAttachShader(prog, fs)
    glLinkProgram(prog)
    glUseProgram(prog)

    # Fix revisione: location di uniform/attribute ricavate UNA volta dopo il
    # link, non a ogni frame ne per ogni banda.
    loc_yb = glGetUniformLocation(prog, "yb")
    loc_ys = glGetUniformLocation(prog, "ys")
    loc_xr = glGetUniformLocation(prog, "xr")
    loc_yr = glGetUniformLocation(prog, "yr")
    loc_col = glGetUniformLocation(prog, "col")
    pos = glGetAttribLocation(prog, "xy")

    vbo = glGenBuffers(1)
    ultimo_agg = 0.0
    serie_dati = None
    stats = [None, None, None]

    glClearColor(0.04, 0.04, 0.08, 1.0)

    while not glfw.window_should_close(win):
        adesso = time.time()

        # Aggiorna dati ogni 5 secondi
        if adesso - ultimo_agg > 5.0:
            risultato = leggi_db(N)
            if risultato:
                serie_dati = risultato
                stats = [stats_gpu(ctx, queue, prg, s) for s in serie_dati]
            ultimo_agg = adesso

        glClear(GL_COLOR_BUFFER_BIT)
        glUseProgram(prog)

        if serie_dati:
            n_p = len(serie_dati[0])
            x_v = np.arange(n_p, dtype=np.float32)

            for i, (serie, banda) in enumerate(zip(serie_dati, BANDE)):
                xy = np.column_stack([x_v, serie]).astype(np.float32)

                glBindBuffer(GL_ARRAY_BUFFER, vbo)
                glBufferData(GL_ARRAY_BUFFER, xy.nbytes, xy, GL_DYNAMIC_DRAW)

                glEnableVertexAttribArray(pos)
                glVertexAttribPointer(pos, 2, GL_FLOAT, GL_FALSE, 0, None)

                marg = 1.0
                glUniform1f(loc_yb, banda["yb"])
                glUniform1f(loc_ys, banda["ys"])
                glUniform2f(loc_xr, 0.0, float(n_p - 1))
                glUniform2f(loc_yr,
                            float(serie.min()) - marg, float(serie.max()) + marg)
                glUniform3f(loc_col, *banda["col"])

                glLineWidth(2.0)
                glDrawArrays(GL_LINE_STRIP, 0, n_p)

                if stats[i] is not None:
                    st = stats[i]
                    print(f" {banda['nome']} "
                          f"media={st[0]:.1f} "
                          f"min={st[1]:.1f} "
                          f"max={st[2]:.1f} "
                          f"sigma={st[3]:.2f} ", end="", flush=True)

        glfw.swap_buffers(win)
        glfw.poll_events()

    glfw.terminate()


if __name__ == "__main__":
    main()
