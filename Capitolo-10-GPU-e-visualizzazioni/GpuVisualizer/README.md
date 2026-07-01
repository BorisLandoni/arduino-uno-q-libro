# gpu_visualizer — GPU Adreno 702, OpenGL ES e OpenCL (Cap. 10)

App **interamente lato MPU** (Debian Linux/Python) che sfrutta la GPU
**Adreno 702** integrata nel SoC **Qualcomm QRB2210** dell'Arduino UNO Q per
il rendering grafico (**OpenGL ES 3.1**) e il calcolo parallelo
(**OpenCL 2.0**), tramite lo stack open source **Mesa / freedreno**.

Il capitolo costruisce un'unica App App Lab, `gpu_visualizer`, contenitore di
quattro script Python che si usano in sequenza:

| Script                    | Cosa fa                                                                 | Come si lancia |
|---------------------------|-------------------------------------------------------------------------|----------------|
| `hello_gpu.py`            | "Hello GPU": triangolo colorato con shader GLSL ES 3.00 (rosso/verde/viola) | a mano dal Terminal |
| `statistiche_gpu.py`      | Statistiche (media, min/max, dev.std) su temp/umidita/pressione via kernel OpenCL | a mano (no display) |
| `grafico_temperatura.py`  | Grafico a linee real-time delle ultime 60 letture di temperatura, aggiornato ogni 5 s | a mano dal Terminal |
| `dashboard_gpu.py`        | **Progetto completo**: dashboard 1280x720 con 3 grafici (temp/umidita/pressione) + statistiche OpenCL | lanciato da `main.py` |

`main.py` e' l'**entry point di App Lab**: avvia `dashboard_gpu.py` come
processo separato (`subprocess.Popen(...)` PRIMA di `App.run()`, non
bloccante), cosi' App Lab resta in controllo e i log OpenCL/Mesa restano
visibili nella Console. Imposta `DISPLAY=:0` per il display locale in modalita'
SBC (monitor HDMI). Gli altri tre script si lanciano a mano dal Terminal.

## Niente MCU / niente Bridge

Questo capitolo **non ha codice per l'MCU (STM32U585)** e non usa il servizio
**Bridge**: tutto gira sull'MPU (Linux). Per questo la cartella `sketch/` e'
**assente** (come consentito dallo spec App Lab per le app solo-Python).
L'unico contatto con l'API App Lab e' `from arduino.app_utils import App` +
`App.run()` in `main.py`, usato correttamente.

I dati dei sensori **non** arrivano in tempo reale dall'MCU: gli script leggono
il **database SQLite** popolato dal progetto ambientale BME280 (Cap. 4), quindi
la catena hardware (BME280 -> I2C -> MCU -> Bridge -> SQLite) e' quella del
Cap. 4. Qui si consuma solo il DB storico.

## Architettura (solo MPU)

```
SQLite (dati.db)  ──►  Python (leggi_db)  ──►  NumPy array (float32)
                                                   │
                              ┌────────────────────┼────────────────────┐
                              ▼                                          ▼
                    OpenCL (Adreno 702)                       OpenGL ES (Adreno 702)
                    kernel "stats"/"analizza"                 shader GLSL ES 3.00
                    media/min/max/sigma  ──► Console          3 grafici a linee ──► finestra 1280x720
```

Grazie alla **memoria unificata (UMA)**, CPU Cortex-A53 e GPU Adreno 702
condividono lo stesso pool di **LPDDR4X**: `cl.Buffer(..., COPY_HOST_PTR)` non
copia i dati su una VRAM separata (come farebbe una GPU discreta via PCIe), ma
li mappa in memoria condivisa. Trasferimento quasi istantaneo.

## Componenti / requisiti

- **Nessun componente hardware aggiuntivo** oltre alla scheda. Il display e'
  richiesto solo per gli script grafici (`hello_gpu.py`, `grafico_temperatura.py`,
  `dashboard_gpu.py`):
  - **SBC mode**: monitor HDMI collegato (display `:0` gia' attivo);
  - **SSH**: `ssh -X arduino@<IP>` con X forwarding (serve Xming/XQuartz sul PC).
- `statistiche_gpu.py` non richiede display.
- Database `~/ArduinoApps/iot_ambientale/dati.db` con la tabella `misurazioni`
  (colonne `temperatura`, `umidita`, `pressione`, `timestamp`, `id`). Se manca,
  `grafico_temperatura.py` genera dati simulati; `statistiche_gpu.py` e
  `dashboard_gpu.py` non disegnano nulla finche' il DB non e' popolato.

## Installazione dipendenze GPU (una tantum)

Le librerie GPU vanno installate via **apt** (i binding Mesa collegano il driver
freedreno), poi il binding GLFW via pip. Dal Terminal di App Lab o via SSH:

```sh
sudo apt update
sudo apt install -y \
    python3-pyopengl python3-pyopengl-accelerate python3-numpy \
    libgles2-mesa-dev libgl1-mesa-dri \
    python3-pyopencl libglfw3 libglfw3-dev
pip3 install glfw --break-system-packages
```

Verifica che l'Adreno 702 sia visibile come device OpenCL:

```sh
glxinfo -B 2>/dev/null | grep -E "renderer|version"
python3 -c "import pyopencl as cl; [print(d.name) for p in cl.get_platforms() for d in p.get_devices()]"
```

## Come eseguire

1. Installare le dipendenze GPU (sopra), una sola volta.
2. Importare la cartella in Arduino App Lab.
3. **Dashboard completa**: premere **Run** — `main.py` avvia `dashboard_gpu.py`
   sul display `:0`. Per l'avvio automatico ad ogni accensione:
   `arduino-app-cli properties set default user:gpu_visualizer` (oppure
   **Run As Startup** dall'icona ingranaggio dell'app; vedi Fig. 10.4).
4. **Script singoli** (dal Terminal della scheda):
   ```sh
   DISPLAY=:0 python3 hello_gpu.py
   DISPLAY=:0 python3 grafico_temperatura.py
   python3 statistiche_gpu.py
   ```

## Fix di revisione applicati

Dai rilievi in `findings/cap10_code.md`:

1. **Contesto OpenGL ES esplicito.** In tutti gli script GLFW
   (`hello_gpu.py`, `grafico_temperatura.py`, `dashboard_gpu.py`) e' stato
   aggiunto `glfw.window_hint(glfw.CLIENT_API, glfw.OPENGL_ES_API)` **prima**
   degli hint di versione. Senza, GLFW crea un contesto desktop OpenGL mentre
   gli shader dichiarano `#version 300 es` (GLSL ES 3.00): su freedreno
   funzionerebbe solo via `GL_ARB_ES3_compatibility`, non garantito.
2. **Location degli uniform/attribute memoizzate.** In `grafico_temperatura.py`
   e `dashboard_gpu.py` le chiamate `glGetUniformLocation` /
   `glGetAttribLocation` sono state spostate **fuori** dal render loop (una
   volta dopo `glLinkProgram`), eliminando ricerche ripetute nel programma
   shader a ogni frame.
3. **Binding GLFW corretto.** Il codice usa l'API di FlorianRhiem
   (`glfw.window_hint`, `glfw.create_window(w,h,title,None,None)`,
   `glfw.make_context_current`, costanti `glfw.CONTEXT_VERSION_MAJOR`), che si
   installa con `pip3 install glfw`, **non** `pyglfw` (binding diverso e datato,
   rischio di `AttributeError`). Corretto nei comandi di installazione.

Confermati corretti e mantenuti senza modifiche (dai findings): sintassi
Python, kernel OpenCL C (`sqrt(s2/n - m*m)`, init `mn=d[0]`), shader GLSL ES,
API PyOpenCL (`create_some_context(interactive=False)`, `COPY_HOST_PTR`,
`Program(...).build()`, `enqueue_copy`, `queue.finish()`), e la sequenza
`subprocess.Popen(...)` prima di `App.run()` in `main.py`.

### Nota didattica (non un bug)

I kernel OpenCL girano su **un solo work-item** (`global_size=(1,)`) con loop
seriale: semplificazione voluta, adeguata ai dataset piccoli del capitolo
(60-120 campioni). Il testo enfatizza il parallelismo ("centinaia di
work-item") come potenzialita' della GPU, non come implementazione di questi
esempi. Annotato come commento negli script.

## Nota sul nome del database (coerenza cross-capitolo)

I tre script leggono da `~/ArduinoApps/iot_ambientale/dati.db`, coerente
**all'interno** del Cap. 10 e con la linea-guida del Cap. 5. Attenzione: l'App
del **Cap. 4** (`IotAmbientale`) salva invece su `/home/arduino/ambiente.db`.
E' una **inconsistenza cross-capitolo gia' annotata** in revisione (Cap. 4/5):
va allineato il nome del DB tra Cap. 4, Cap. 5 e Cap. 10. Qui e' mantenuto il
percorso del Cap. 10 come da testo del capitolo; se si usa il DB del Cap. 4,
adeguare `DB_PATH` in `statistiche_gpu.py`, `grafico_temperatura.py` e
`dashboard_gpu.py`.

## Verifica dei fatti (dal capitolo)

- **GPU**: Adreno 702, **OpenGL ES 3.1** + **Vulkan 1.0** (turnip
  sperimentale), **OpenCL 2.0**; clock 845 MHz; driver **freedreno** (Mesa,
  open source).
- **SoC**: Qualcomm **QRB2210**. **CPU** quad-core ARM Cortex-A53.
- **Memoria**: **LPDDR4X** unificata (UMA) CPU+GPU; ~1.740 MB disponibili sulla
  variante 2 GB (ABX00162). Nota: la foto della scheda (Fig. 10.1) riporta la
  sigla "LPDDR4" sul componente, ma la sigla corretta della memoria e'
  **LPDDR4X**.

## Note sulle figure del capitolo

File reali in `ImmaginiCap10/`: `Fig_10_1_uno-q-architecture-3.png`,
`Fig_10_2.png`, `Fig_10_3.png`, `Fig_10_4.png`.

- **Fig. 10.1 — MISMATCH da correggere.** Il file **non** e' lo schema a
  blocchi del SoC promesso dalla didascalia, ma una **foto della scheda** con
  callout dei componenti fisici (ANX7625, LPDDR4, Qualcomm QRB2210, STM32U585).
  Mantenere la foto e **riscrivere la didascalia** come mappa fisica dei
  componenti della scheda (non "schema architetturale"). Correggere anche la
  sigla memoria in **LPDDR4X**.
- **Immagini mancanti (box IMMAGINE CONSIGLIATA):**
  1. **Grafico a barre CPU vs GPU OpenCL** (box redazione a inizio capitolo):
     moltiplicazione 512x512, convoluzione 1D, FFT 4096 punti; barre CPU blu /
     GPU viola #340085, valori sulle barre, legenda.
  2. **Schema a blocchi del SoC**: CPU Cortex-A53 + GPU Adreno 702 sullo stesso
     die con **LPDDR4X unificata (UMA)**, contrapposto a una GPU discreta con
     VRAM separata.
- Rimuovere dal testo la riga segnaposto "FiguraImmagine GPU OpenCL Arduino
  UNO Q" (P8), residuo di impaginazione.

Codice tratto dal Cap. 10, con i fix di `findings/cap10_code.md` applicati.
