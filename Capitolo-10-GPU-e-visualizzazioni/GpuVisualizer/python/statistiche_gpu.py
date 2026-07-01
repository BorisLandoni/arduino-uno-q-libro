#!/usr/bin/env python3
# statistiche_gpu.py — analisi dati sensori con OpenCL su Adreno 702
#
# Legge le misurazioni BME280 (temperatura, umidita', pressione) dal database
# SQLite del progetto ambientale e calcola media, min/max e deviazione standard
# con un kernel OpenCL eseguito sulla GPU Adreno 702. PyOpenCL seleziona
# automaticamente il device Adreno tramite il driver Mesa/Freedreno.
#
# Nota didattica: il kernel gira su un solo work-item (global_size=(1,)) con un
# loop seriale. E' una semplificazione voluta: per i dataset piccoli del
# capitolo (decine/centinaia di campioni) e' piu' che sufficiente e mostra il
# flusso host<->device senza complicare la logica di riduzione parallela.
#
# Esecuzione: python3 statistiche_gpu.py   (nessun display richiesto)

import pyopencl as cl
import numpy as np
import sqlite3
import os

DB_PATH = os.path.expanduser('~/ArduinoApps/iot_ambientale/dati.db')

# Kernel OpenCL: statistiche su tre serie (temp, umidita, pressione)
KERNEL_STATISTICHE = """
__kernel void analizza(
    __global const float* temperature,
    __global const float* umidita,
    __global const float* pressioni,
    __global float* risultati,
    const int n)
{
    float st = 0.0f, su = 0.0f, sp = 0.0f;
    float t_min = temperature[0], t_max = temperature[0];
    float st2 = 0.0f;
    for (int i = 0; i < n; i++) {
        float t = temperature[i];
        st += t;
        st2 += t * t;
        su += umidita[i];
        sp += pressioni[i];
        if (t < t_min) t_min = t;
        if (t > t_max) t_max = t;
    }
    float media = st / n;
    risultati[0] = media;                        // media temperatura
    risultati[1] = su / n;                        // media umidita
    risultati[2] = sp / n;                        // media pressione
    risultati[3] = t_min;                         // temp minima
    risultati[4] = t_max;                         // temp massima
    risultati[5] = sqrt(st2 / n - media * media); // deviazione standard
}
"""


def leggi_dati(ore=24):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT temperatura, umidita, pressione
        FROM misurazioni
        WHERE timestamp > datetime('now', ?)
        ORDER BY timestamp
    """, (f'-{ore} hours',))
    righe = cur.fetchall()
    conn.close()
    if not righe:
        return None, None, None
    t, u, p = zip(*righe)
    return (np.array(t, dtype=np.float32),
            np.array(u, dtype=np.float32),
            np.array(p, dtype=np.float32))


def analizza_con_gpu():
    temperature, umidita, pressioni = leggi_dati()
    if temperature is None:
        print("Nessun dato nel database.")
        return

    # Inizializza OpenCL — seleziona automaticamente l'Adreno 702
    ctx = cl.create_some_context(interactive=False)
    queue = cl.CommandQueue(ctx)

    mf = cl.mem_flags
    t_buf = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=temperature)
    u_buf = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=umidita)
    p_buf = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=pressioni)
    risultati = np.zeros(6, dtype=np.float32)
    r_buf = cl.Buffer(ctx, mf.WRITE_ONLY, risultati.nbytes)

    prg = cl.Program(ctx, KERNEL_STATISTICHE).build()
    prg.analizza(queue, (1,), None,
                 t_buf, u_buf, p_buf, r_buf,
                 np.int32(len(temperature)))

    cl.enqueue_copy(queue, risultati, r_buf)
    queue.finish()

    print(f"Campioni analizzati   : {len(temperature)}")
    print(f"Temperatura media     : {risultati[0]:.1f} degC")
    print(f"Umidita media         : {risultati[1]:.1f} %")
    print(f"Pressione media       : {risultati[2]:.1f} hPa")
    print(f"Temperatura min / max : {risultati[3]:.1f} / {risultati[4]:.1f} degC")
    print(f"Deviazione standard T : {risultati[5]:.2f} degC")


if __name__ == "__main__":
    analizza_con_gpu()
