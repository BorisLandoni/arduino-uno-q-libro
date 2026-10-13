# GpuVisualizer — GPU Adreno 702, OpenGL ES e OpenCL (Cap. 10)

App **interamente lato MPU** (Debian Linux/Python) che sfrutta la GPU
**Adreno 702** integrata nel SoC **Qualcomm QRB2210** di Arduino UNO Q per
il rendering grafico (**OpenGL ES**) e il calcolo parallelo (**OpenCL**),
tramite lo stack open source **Mesa / freedreno** (OpenCL è fornito da
**rusticl**, l'implementazione OpenCL di Mesa).

L'App raccoglie quattro script Python che si usano in sequenza:

| Script                    | Cosa fa                                                                 | Display |
|---------------------------|-------------------------------------------------------------------------|---------|
| `hello_gpu.py`            | "Hello GPU": triangolo colorato (rosso/verde/viola) con shader GLSL ES 3.00, finestra 640×480 | sì |
| `statistiche_gpu.py`      | Kernel OpenCL sulle misure delle ultime 24 ore: medie di temperatura, umidità e pressione, minimo, massimo e deviazione standard della temperatura | no |
| `grafico_temperatura.py`  | Grafico a linee delle ultime 60 letture di temperatura, aggiornato ogni 5 s, finestra 800×480 | sì |
| `dashboard_gpu.py`        | **Progetto completo**: finestra 1280×720 con 3 grafici (temperatura, umidità, pressione) sugli ultimi 120 campioni; ogni 5 s rilegge il database e stampa media, min, max e sigma calcolati con OpenCL | sì |

Gli script si lanciano **dal terminale della scheda** (vedi "Come eseguire").

## main.py

`main.py` è il file che App Lab esegue quando si preme **Run**: lancia
`dashboard_gpu.py` come processo separato (`subprocess.Popen(...)` prima di
`App.run()`, non bloccante) con `DISPLAY=:0`. Da App Lab, però, lo script
Python gira in un container che vede solo la cartella dell'App: il database
del Cap. 4 (`~/ArduinoApps/iotambientale/ambiente.db`) e le librerie
OpenGL/OpenCL installate con apt sul sistema della scheda non sono
raggiungibili. Per vedere la dashboard con i dati reali la si lancia quindi
dal terminale, come gli altri script. Sulla scheda gira inoltre una sola App
alla volta: l'App che raccoglie le misure (`IotAmbientale`, Cap. 4) deve
restare quella in esecuzione.

## Niente MCU / niente Bridge

Questo capitolo **non ha codice per l'MCU (STM32U585)** e non usa il servizio
**Bridge**: tutto gira sull'MPU (Linux). Per questo la cartella `sketch/` è
**assente**. L'unico contatto con l'API App Lab è
`from arduino.app_utils import App` + `App.run()` in `main.py`.

I dati dei sensori **non** arrivano in tempo reale dall'MCU: gli script leggono
il **database SQLite** popolato dal progetto ambientale BME280 (Cap. 4), quindi
la catena hardware (BME280 -> I2C -> MCU -> Bridge -> SQLite) è quella del
Cap. 4. Qui si consuma solo il DB storico.

## Architettura (solo MPU)

```
SQLite (ambiente.db)  ──►  Python  ──►  NumPy array (float32)
                                              │
                         ┌────────────────────┼────────────────────┐
                         ▼                                          ▼
               OpenCL (Adreno 702)                       OpenGL ES (Adreno 702)
               kernel "stats"/"analizza"                 shader GLSL ES 3.00
               media/min/max/sigma  ──► terminale        grafici a linee ──► finestra
```

Grazie alla **memoria unificata (UMA)**, CPU Cortex-A53 e GPU Adreno 702
condividono lo stesso pool di **LPDDR4X**. `cl.Buffer(..., COPY_HOST_PTR)`
copia comunque i dati in un nuovo buffer, ma da RAM a RAM, senza attraversare
un bus come il PCIe: con qualche migliaio di valori la copia è quasi
istantanea.

## Componenti / requisiti

- **Nessun componente hardware aggiuntivo** oltre alla scheda. Gli script
  grafici (`hello_gpu.py`, `grafico_temperatura.py`, `dashboard_gpu.py`)
  richiedono un **monitor collegato** e l'accesso al desktop già fatto
  (display `:0`); da un terminale SSH si lanciano con `DISPLAY=:0` davanti al
  comando.
- `statistiche_gpu.py` non richiede display.
- Database `~/ArduinoApps/iotambientale/ambiente.db` (creato dall'App
  `IotAmbientale` del Cap. 4) con la tabella `misurazioni` (colonne `id`,
  `timestamp`, `temp`, `umidita`, `pressione`). Se il database non è
  leggibile, `grafico_temperatura.py` disegna dati simulati;
  `statistiche_gpu.py` stampa `Nessun dato nel database.` se non trova misure
  delle ultime 24 ore; `dashboard_gpu.py` non disegna nulla finché non legge
  dati. Per usare un altro database adeguare `DB_PATH` nei tre script.

## Installazione dipendenze GPU (una tantum)

Le librerie GPU si installano via **apt** (i pacchetti Debian sono collegati
al driver freedreno), da un terminale sulla scheda:

```sh
sudo apt update
sudo apt install -y \
    python3-opengl \
    python3-pyglfw \
    python3-numpy \
    libgles2-mesa-dev libgl1-mesa-dri \
    python3-pyopencl libglfw3 libglfw3-dev
```

Il binding Python di GLFW è il pacchetto `python3-pyglfw`: negli script si
importa con `import glfw`.

Verifica che l'Adreno 702 (FD702 per i driver Mesa) sia visibile come
renderer OpenGL ES (monitor collegato e accesso al desktop già fatto) e come
dispositivo OpenCL della piattaforma rusticl:

```sh
sudo apt install -y mesa-utils
DISPLAY=:0 glxinfo -B | grep -E "renderer|version"
clinfo -l
```

## Come eseguire

1. Installare le dipendenze GPU (sopra), una sola volta.
2. Importare la cartella in Arduino App Lab: sulla scheda gli script finiscono
   in `~/ArduinoApps/gpuvisualizer/python` (l'import mette il nome dell'App in
   minuscolo).
3. Lanciare gli script dal terminale della scheda:
   ```sh
   cd ~/ArduinoApps/gpuvisualizer/python
   DISPLAY=:0 python3 hello_gpu.py
   python3 statistiche_gpu.py
   DISPLAY=:0 python3 grafico_temperatura.py
   DISPLAY=:0 python3 dashboard_gpu.py
   ```

## Note sul codice

- **Contesto OpenGL ES esplicito.** In tutti gli script GLFW
  `glfw.window_hint(glfw.CLIENT_API, glfw.OPENGL_ES_API)` precede gli hint di
  versione (3.0): gli shader dichiarano `#version 300 es` (GLSL ES 3.00) e
  richiedono un contesto OpenGL ES, non un contesto OpenGL desktop.
- **Location di uniform e attributi.** In `grafico_temperatura.py` e
  `dashboard_gpu.py` `glGetUniformLocation` / `glGetAttribLocation` sono
  chiamate una sola volta dopo `glLinkProgram`, fuori dal ciclo di disegno.
- **Un solo work-item.** I kernel OpenCL girano su un solo work-item
  (`global_size=(1,)`) con un ciclo seriale: è una semplificazione didattica,
  adeguata ai pochi campioni degli esempi (fino a 120 nella dashboard).

## Dati della GPU

- **GPU**: Adreno 702 a 845 MHz; **OpenGL ES 3.1** con il driver
  **freedreno** (Mesa, open source); **Vulkan** 1.1 in hardware (1.0 con il
  driver turnip); **OpenCL 3.0** tramite rusticl (Mesa), con linguaggio
  OpenCL C 1.2.
- **SoC**: Qualcomm **QRB2210**. **CPU** quad-core ARM Cortex-A53.
- **Memoria**: **LPDDR4X** unificata (UMA) CPU+GPU; il datasheet indica
  1.740 MB utilizzabili dalla GPU sulla versione da 2 GB (ABX00162).

Codice del Capitolo 10 (Listati 10.2–10.5).
