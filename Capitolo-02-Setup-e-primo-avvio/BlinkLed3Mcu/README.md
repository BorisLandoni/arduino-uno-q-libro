# Blink LED3 MCU — Hello World (Cap. 2)

Il primo esempio del Capitolo 2: il classico **Blink** applicato al LED rosso di
**LED3** (D27401), il LED RGB controllato direttamente dall'MCU STM32U585.

## Come funziona

- **MCU** (`sketch/sketch.ino`): in `setup()` imposta `LED3_R` come `OUTPUT`; in
  `loop()` accende e spegne il rosso con `delay(500)`. La costante `LED3_R`
  (= pin PH10) e' gia' definita nel board support package di UNO Q.
- **Linux** (`python/main.py`): volutamente minimale. Si limita ad `App.run()`,
  che inizializza il Bridge e mantiene l'app in esecuzione. Senza questo file il
  Bridge non viene inizializzato.

## Convenzione LED (active-low)

I LED di LED3 e LED4 sono **active-low**: `digitalWrite(LED3_R, LOW)` ACCENDE,
`digitalWrite(LED3_R, HIGH)` SPEGNE — il contrario di quanto ci si aspetterebbe.

## Componenti

Nessun componente esterno: solo Arduino UNO Q e il LED RGB integrato LED3.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere **Run**.
2. App Lab compila lo Sketch, lo carica sull'MCU e avvia `main.py` su Linux.
3. Dopo qualche secondo il LED rosso di LED3 lampeggia con cadenza regolare.
   Per cambiare il ritmo modificare i due `delay(500)` (valore in millisecondi).

Codice tratto dal Capitolo 2 (Code Block 5-6), invariato perche' gia' corretto.
