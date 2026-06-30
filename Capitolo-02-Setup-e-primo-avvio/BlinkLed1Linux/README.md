# Blink LED1 Linux — sysfs (Cap. 2)

"Hello World parte 2": lo stesso blink dell'esempio MCU, ma su **LED1** (D27301),
il LED RGB controllato direttamente dal processore Linux Qualcomm QRB2210.

## Come funziona

- **Linux** (`python/main.py`): apre il file
  `/sys/class/leds/red:user/brightness` e scrive `1` (acceso) e `0` (spento)
  ogni 0,5 s. Il blink gira in un **thread daemon** separato per non bloccare
  `App.run()`. Nessuna libreria speciale: il kernel Linux espone i LED di
  sistema tramite il filesystem virtuale `/sys/class/leds/`.
- **MCU** (`sketch/sketch.ino`): vuoto. Tutta la logica e' lato Linux.

## Mappatura LED1 (sysfs)

| Canale | GPIO QRB2210 | Sys. leds (Linux) |
|--------|--------------|-------------------|
| Rosso  | GPIO_41      | `red:user`        |
| Verde  | GPIO_42      | `green:user`      |
| Blu    | GPIO_60      | `blue:user`       |

Per cambiare colore modificare il canale in `LED_PATH` (es. `green:user`).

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
