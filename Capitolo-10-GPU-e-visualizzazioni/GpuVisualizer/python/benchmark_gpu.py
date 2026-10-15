#!/usr/bin/env python3
# benchmark_gpu.py -- misura i tempi CPU vs GPU (OpenCL / Adreno 702) per Fig. 10.1
#
# Confronta CPU (NumPy) e GPU (PyOpenCL sull'Adreno 702, driver Mesa/Freedreno)
# su tre operazioni:
#   1) moltiplicazione di matrici 512x512
#   2) convoluzione 1D (FIR)
#   3) FFT a 4096 punti (radix-2, decimation-in-time)
#
# Stampa una tabella con i tempi in millisecondi (mediana di piu' esecuzioni) e
# una riga "DA INCOLLARE" con i 6 numeri: bastano quelli per generare il grafico.
#
# Ogni risultato GPU e' verificato contro NumPy (errore massimo stampato): se un
# kernel fosse errato te ne accorgi subito, invece di ottenere numeri sbagliati.
#
# Requisiti sulla scheda:  sudo apt install -y python3-pyopencl python3-numpy
#                          (il driver OpenCL della GPU, rusticl di Mesa, c'e' gia')
# Esecuzione:              python3 benchmark_gpu.py
#
# Note oneste sul confronto:
# - Il tempo GPU e' riportato in due varianti: "solo calcolo" (buffer gia' sul
#   device) e "totale" (include le copie host<->device). Per il grafico usa il
#   TOTALE: e' il costo reale end-to-end. La differenza mostra quanto pesa il
#   trasferimento su un'architettura a memoria unificata (UMA).
# - Su lavori piccoli (una singola FFT da 4096 punti) l'overhead di lancio del
#   kernel puo' rendere la GPU piu' lenta della CPU: e' un risultato corretto e
#   didatticamente interessante (la GPU conviene sui carichi grandi e paralleli).
#   Se preferisci mostrare la FFT "in blocco", alza BATCH_FFT (es. 256): calcola
#   BATCH_FFT trasformate da 4096 punti insieme e la GPU torna a vincere; in tal
#   caso aggiorna la didascalia ("FFT a 4096 punti, N trasformate in parallelo").

import sys
import time
import statistics

try:
    import numpy as np
except ImportError:
    sys.exit("Manca NumPy. Installa con:  sudo apt install -y python3-numpy")

try:
    import pyopencl as cl
except ImportError:
    sys.exit("Manca PyOpenCL. Installa con:  sudo apt install -y python3-pyopencl\n"
             "(sulla scheda serve il driver OpenCL dell'Adreno via Mesa/Freedreno)")

# ----------------------------------------------------------------------------
# Parametri (modificabili)
# ----------------------------------------------------------------------------
MATMUL_N = 512          # matrici MATMUL_N x MATMUL_N
CONV_N   = 1 << 15      # lunghezza del segnale 1D (32.768 campioni): con 262.144
                        # campioni il kernel dura piu' di 2 s e il driver della
                        # GPU lo considera bloccato (hangcheck)
CONV_K   = 256          # numero di coefficienti del filtro FIR
FFT_N    = 4096         # punti FFT (deve essere potenza di 2)
BATCH_FFT = 1           # quante FFT da FFT_N punti calcolare insieme (1 = singola)

RIPETIZIONI = 15        # esecuzioni cronometrate per operazione
WARMUP      = 3         # esecuzioni di riscaldamento non cronometrate (JIT/cache)

SEED = 12345

# ----------------------------------------------------------------------------
# Cronometro (mediana, in millisecondi)
# ----------------------------------------------------------------------------
def bench(fn, ripetizioni=RIPETIZIONI, warmup=WARMUP):
    for _ in range(warmup):
        fn()
    tempi = []
    for _ in range(ripetizioni):
        t0 = time.perf_counter()
        fn()
        tempi.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(tempi)

# ----------------------------------------------------------------------------
# Kernel OpenCL
# ----------------------------------------------------------------------------
SORGENTE = r"""
__kernel void matmul(__global const float* A, __global const float* B,
                     __global float* C, const int N) {
    int row = get_global_id(0);
    int col = get_global_id(1);
    if (row < N && col < N) {
        float s = 0.0f;
        for (int k = 0; k < N; k++)
            s += A[row * N + k] * B[k * N + col];
        C[row * N + col] = s;
    }
}

__kernel void conv1d(__global const float* x, __global const float* h,
                     __global float* y, const int Ns, const int K) {
    int i = get_global_id(0);
    int outN = Ns + K - 1;
    if (i < outN) {
        float s = 0.0f;
        int kmin = max(0, i - (Ns - 1));
        int kmax = min(i, K - 1);
        for (int k = kmin; k <= kmax; k++)
            s += h[k] * x[i - k];
        y[i] = s;
    }
}

/* riordino bit-reversal (una passata di gather) */
__kernel void bitrev(__global const float* xr, __global const float* xi,
                     __global float* yr, __global float* yi,
                     __global const int* perm) {
    int i = get_global_id(0);
    int j = perm[i];
    yr[i] = xr[j];
    yi[i] = xi[j];
}

/* uno stadio della FFT radix-2 (decimation-in-time), in-place, su BATCH righe */
__kernel void fft_stage(__global float* re, __global float* im,
                        const int meta, const int len, const int N) {
    int gid = get_global_id(0);          /* 0 .. (BATCH*N/2 - 1) */
    int per_riga = N / 2;
    int riga = gid / per_riga;
    int loc  = gid % per_riga;
    int base = riga * N;
    int k = loc % meta;
    int block = loc / meta;
    int i = base + block * len + k;
    int j = i + meta;
    float ang = -2.0f * M_PI_F * (float)k / (float)len;
    float wr = cos(ang), wi = sin(ang);
    float tr = wr * re[j] - wi * im[j];
    float ti = wr * im[j] + wi * re[j];
    float ur = re[i], ui = im[i];
    re[i] = ur + tr;  im[i] = ui + ti;
    re[j] = ur - tr;  im[j] = ui - ti;
}
"""

# ----------------------------------------------------------------------------
# Selezione del device GPU
# ----------------------------------------------------------------------------
def trova_gpu():
    for p in cl.get_platforms():
        for d in p.get_devices():
            if d.type & cl.device_type.GPU:
                return d
    return None

def bit_reverse_indices(N):
    bits = N.bit_length() - 1
    perm = np.empty(N, dtype=np.int32)
    for i in range(N):
        r = 0
        x = i
        for _ in range(bits):
            r = (r << 1) | (x & 1)
            x >>= 1
        perm[i] = r
    return perm

# ----------------------------------------------------------------------------
def main():
    np.random.seed(SEED)

    gpu = trova_gpu()
    if gpu is None:
        sys.exit("Nessun device GPU OpenCL trovato.\n"
                 "Verifica il driver Adreno:  clinfo | grep -i adreno")
    print("GPU OpenCL :", gpu.name)
    ctx = cl.Context([gpu])
    queue = cl.CommandQueue(ctx)
    prg = cl.Program(ctx, SORGENTE).build()
    mf = cl.mem_flags

    risultati = {}  # nome -> (cpu_ms, gpu_solo_ms, gpu_tot_ms, err)

    # ---- 1) MATMUL 512x512 -------------------------------------------------
    N = MATMUL_N
    A = np.random.rand(N, N).astype(np.float32)
    B = np.random.rand(N, N).astype(np.float32)
    ref = A @ B

    cpu_ms = bench(lambda: A @ B)

    a_buf = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=A)
    b_buf = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=B)
    c_buf = cl.Buffer(ctx, mf.WRITE_ONLY, ref.nbytes)
    out = np.empty_like(ref)

    def matmul_solo():
        prg.matmul(queue, (N, N), None, a_buf, b_buf, c_buf, np.int32(N))
        queue.finish()

    def matmul_tot():
        ab = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=A)
        bb = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=B)
        cb = cl.Buffer(ctx, mf.WRITE_ONLY, ref.nbytes)
        prg.matmul(queue, (N, N), None, ab, bb, cb, np.int32(N))
        cl.enqueue_copy(queue, out, cb)
        queue.finish()

    gpu_solo = bench(matmul_solo)
    gpu_tot = bench(matmul_tot)
    matmul_solo()
    cl.enqueue_copy(queue, out, c_buf); queue.finish()
    err = float(np.max(np.abs(out - ref)))
    risultati["Matrici %dx%d" % (N, N)] = (cpu_ms, gpu_solo, gpu_tot, err)

    # ---- 2) CONVOLUZIONE 1D ------------------------------------------------
    Ns, K = CONV_N, CONV_K
    x = np.random.rand(Ns).astype(np.float32)
    h = np.random.rand(K).astype(np.float32)
    refc = np.convolve(x, h).astype(np.float32)
    outN = Ns + K - 1

    cpu_ms = bench(lambda: np.convolve(x, h))

    x_buf = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=x)
    h_buf = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=h)
    y_buf = cl.Buffer(ctx, mf.WRITE_ONLY, refc.nbytes)
    outc = np.empty(outN, dtype=np.float32)

    def conv_solo():
        prg.conv1d(queue, (outN,), None, x_buf, h_buf, y_buf,
                   np.int32(Ns), np.int32(K))
        queue.finish()

    def conv_tot():
        xb = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=x)
        hb = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=h)
        yb = cl.Buffer(ctx, mf.WRITE_ONLY, refc.nbytes)
        prg.conv1d(queue, (outN,), None, xb, hb, yb, np.int32(Ns), np.int32(K))
        cl.enqueue_copy(queue, outc, yb)
        queue.finish()

    gpu_solo = bench(conv_solo)
    gpu_tot = bench(conv_tot)
    conv_solo()
    cl.enqueue_copy(queue, outc, y_buf); queue.finish()
    err = float(np.max(np.abs(outc - refc)))
    risultati["Convoluzione 1D"] = (cpu_ms, gpu_solo, gpu_tot, err)

    # ---- 3) FFT 4096 -------------------------------------------------------
    Nf, Bt = FFT_N, BATCH_FFT
    sig = (np.random.rand(Bt, Nf) + 1j * np.random.rand(Bt, Nf)).astype(np.complex64)
    reff = np.fft.fft(sig, axis=1)

    cpu_ms = bench(lambda: np.fft.fft(sig, axis=1))

    perm = bit_reverse_indices(Nf)
    perm_full = np.concatenate([perm + r * Nf for r in range(Bt)]).astype(np.int32)
    xr = np.ascontiguousarray(sig.real.ravel(), dtype=np.float32)
    xi = np.ascontiguousarray(sig.imag.ravel(), dtype=np.float32)
    total = Bt * Nf

    perm_buf = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=perm_full)
    xr_buf = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=xr)
    xi_buf = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=xi)
    re_buf = cl.Buffer(ctx, mf.READ_WRITE, xr.nbytes)
    im_buf = cl.Buffer(ctx, mf.READ_WRITE, xi.nbytes)
    out_re = np.empty(total, dtype=np.float32)
    out_im = np.empty(total, dtype=np.float32)

    def fft_stadi():
        prg.bitrev(queue, (total,), None, xr_buf, xi_buf, re_buf, im_buf, perm_buf)
        length = 2
        while length <= Nf:
            half = length // 2
            prg.fft_stage(queue, (Bt * (Nf // 2),), None, re_buf, im_buf,
                          np.int32(half), np.int32(length), np.int32(Nf))
            length *= 2

    def fft_solo():
        fft_stadi()
        queue.finish()

    def fft_tot():
        xrb = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=xr)
        xib = cl.Buffer(ctx, mf.READ_ONLY | mf.COPY_HOST_PTR, hostbuf=xi)
        rb = cl.Buffer(ctx, mf.READ_WRITE, xr.nbytes)
        ib = cl.Buffer(ctx, mf.READ_WRITE, xi.nbytes)
        prg.bitrev(queue, (total,), None, xrb, xib, rb, ib, perm_buf)
        length = 2
        while length <= Nf:
            half = length // 2
            prg.fft_stage(queue, (Bt * (Nf // 2),), None, rb, ib,
                          np.int32(half), np.int32(length), np.int32(Nf))
            length *= 2
        cl.enqueue_copy(queue, out_re, rb)
        cl.enqueue_copy(queue, out_im, ib)
        queue.finish()

    gpu_solo = bench(fft_solo, ripetizioni=RIPETIZIONI * 2)
    gpu_tot = bench(fft_tot, ripetizioni=RIPETIZIONI * 2)
    fft_solo()
    cl.enqueue_copy(queue, out_re, re_buf)
    cl.enqueue_copy(queue, out_im, im_buf); queue.finish()
    got = (out_re + 1j * out_im).reshape(Bt, Nf)
    err = float(np.max(np.abs(got - reff)))
    nome_fft = "FFT %d" % Nf + (" x%d" % Bt if Bt > 1 else "")
    risultati[nome_fft] = (cpu_ms, gpu_solo, gpu_tot, err)

    # ---- Report ------------------------------------------------------------
    print()
    print("Parametri: matmul %dx%d | conv Ns=%d K=%d | fft %d x%d"
          % (MATMUL_N, MATMUL_N, CONV_N, CONV_K, FFT_N, BATCH_FFT))
    print("Mediana di %d esecuzioni (%d warm-up)\n" % (RIPETIZIONI, WARMUP))
    intest = "%-22s %10s %12s %12s %9s %10s" % (
        "Operazione", "CPU (ms)", "GPU calc.", "GPU tot.", "Speedup", "err.max")
    print(intest)
    print("-" * len(intest))
    for nome, (c, gs, gt, e) in risultati.items():
        sp = c / gt if gt > 0 else 0.0
        print("%-22s %10.2f %12.2f %12.2f %8.1fx %10.1e"
              % (nome, c, gs, gt, sp, e))

    print("\n--- DA INCOLLARE (mandami questa riga) -------------------------")
    ordine = list(risultati.keys())
    parti = []
    for nome in ordine:
        c, gs, gt, e = risultati[nome]
        parti.append("%s CPU=%.2f GPU=%.2f" % (nome, c, gt))
    print("FIG10.1 | " + " | ".join(parti))
    print("(GPU = tempo TOTALE, trasferimenti inclusi; e' quello da mettere nel grafico)")

    if any(e > 1e-1 for _, _, _, e in risultati.values()):
        print("\n[ATTENZIONE] errore massimo alto su qualche kernel: verifica prima di usare i numeri.")


if __name__ == "__main__":
    main()
