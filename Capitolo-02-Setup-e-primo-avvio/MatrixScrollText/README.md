# LED Matrix — testo scorrevole (Cap. 2)

Fa scorrere il testo "Arduino UNO Q" da destra a sinistra sulla **LED Matrix**
8x13 (104 LED blu) di Arduino UNO Q, gestita dall'MCU STM32U585.

## Come funziona

- **MCU** (`sketch/sketch.ino`): usa la libreria `Arduino_LED_Matrix` (inclusa
  nel board support package) insieme ad `ArduinoGraphics`, che fornisce le
  funzioni di testo e disegno. `#include <ArduinoGraphics.h>` va scritto
  **prima** di `#include "Arduino_LED_Matrix.h"` e `sketch.yaml` deve elencare
  `ArduinoGraphics (1.1.5)` con la versione: senza, lo sketch non compila
  ("has no member named 'beginDraw'"). In `loop()` apre il disegno con `beginDraw()`,
  imposta il font `Font_5x7`, avvia il testo con `beginText()` e lo fa scorrere
  con `endText(SCROLL_LEFT)`. La velocita' e' controllata da
  `textScrollSpeed(80)` (ms per frame; valori 40 = veloce, 150 = lento).
- **Linux** (`python/main.py`): minimale, solo `App.run()`.

## Matrice monocromatica

La LED Matrix di UNO Q e' **monocromatica** (104 LED blu, 8 righe x 13 colonne).
I valori di colore passati a `stroke()` e `beginText()` non selezionano una
tinta: **qualsiasi valore diverso da zero accende il pixel**, `0` lo spegne. Il
commento nello sketch e' stato chiarito di conseguenza (rif. revisione cap2).

## Timing di boot

Evitare di accedere alla matrice nei primi 20-30 s dall'accensione: l'MCU la usa
per l'animazione di boot e accedervi prematuramente puo' interferire con la
sincronizzazione MCU/Linux.

## Componenti

Nessun componente esterno: solo Arduino UNO Q e la sua LED Matrix integrata.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere **Run**.
2. Il testo "Arduino UNO Q" scorre sulla matrice. Cambiare `textScrollSpeed()`
   per regolare la velocita' e il testo in `println()` per il messaggio.

Codice tratto dal Capitolo 2 (Code Block 22), commento `stroke()` chiarito.
