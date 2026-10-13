# Blink LED1 Linux — sysfs (Cap. 2)

"Hello World parte 2": lo stesso blink dell'esempio MCU, ma su **LED1** (D27301),
il LED RGB controllato direttamente dal processore Linux Qualcomm QRB2210.

## Come funziona

- **Linux** (`python/main.py`): apre il file
  `/dev/leds/builtin/led1_r/brightness` e scrive `1` (acceso) e `0` (spento)
  ogni 0,5 s. Il blink gira in un **thread daemon** separato per non bloccare
  `App.run()`. Nessuna libreria speciale: il kernel Linux espone i LED di
  sistema tramite il filesystem virtuale sysfs (`/sys/class/leds/`), e App Lab
  li rende disponibili dentro l'app in `/dev/leds/builtin/`.
- **MCU** (`sketch/sketch.ino`): vuoto. Tutta la logica e' lato Linux.

## Mappatura LED1/LED2 (sysfs)

| LED / canale | Dentro l'app (App Lab)         | Da terminale/SSH (sysfs)                |
|--------------|--------------------------------|-----------------------------------------|
| LED1 rosso   | `/dev/leds/builtin/led1_r`     | `/sys/class/leds/unoq:user-red1`        |
| LED1 verde   | `/dev/leds/builtin/led1_g`     | `/sys/class/leds/unoq:user-green1`      |
| LED1 blu     | `/dev/leds/builtin/led1_b`     | `/sys/class/leds/unoq:user-blue1`       |
| LED2 rosso   | `/dev/leds/builtin/led2_r`     | `/sys/class/leds/unoq:panic-red2`       |
| LED2 verde   | `/dev/leds/builtin/led2_g`     | `/sys/class/leds/unoq:wlan-green2`      |
| LED2 blu     | `/dev/leds/builtin/led2_b`     | `/sys/class/leds/unoq:bt-blue2`         |

Per cambiare colore modificare il canale in `LED_PATH` (es. `led1_g`).
Le prime versioni dell'immagine Linux della scheda usavano i nomi `red:user`,
`green:user`, `blue:user`, che nelle versioni aggiornate non esistono piu': per
questo l'app usa il percorso `/dev/leds/builtin/`, preparato da App Lab. In alternativa l'API di App Lab offre
`from arduino.app_utils import Leds` → `Leds.set_led1_color(1, 0, 0)`.

## MCU vs Linux

Il blink MCU ha un ritmo perfettamente regolare (timer hardware dello
STM32U585); il blink Linux mostra una leggerissima irregolarita' perche' il
kernel e' multitasking. Per timing preciso al millisecondo usare sempre l'MCU.

## Componenti

Nessun componente esterno: solo Arduino UNO Q e il LED RGB integrato LED1.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere **Run**.
2. Lampeggia il rosso di LED1, fisicamente vicino a LED3 sulla scheda.

Codice tratto dal Capitolo 2 (Code Block 7). Lo sketch vuoto e' coerente con il
testo ("Lasciate lo Sketch invariato o rimuovete tutto lasciando solo setup() e
loop() vuoti").
