# LED Control — Linux comanda l'MCU (Cap. 3)

Esempio del verso opposto del Bridge: il pattern **Linux -> MCU**. Lo script
Python decide la sequenza di colori e chiama `set_led(r, g, b)` esposta
dall'MCU, che pilota il **LED RGB 3** integrato sulla scheda. Qui e' il loop
Python a guidare il timing, mentre l'MCU attende passivamente nel suo `loop()`.

## Come funziona

- **Linux** (`python/main.py`): la funzione `loop()` scorre la lista `colori`
  e per ciascuno stampa `LED: <colore>`, chiama
  `Bridge.call('set_led', r, g, b)` e attende 1 s. `App.run(user_loop=loop)`
  mantiene attivo il Bridge e richiama `loop()` di continuo.
- **MCU** (`sketch/sketch.ino`): in `setup()` imposta i tre canali come
  `OUTPUT`, chiama `Bridge.begin()` e registra `set_led` con
  `Bridge.provide_safe("set_led", set_led)`; nel `loop()` esegue solo
  `delay(100)`.

Il LED RGB della scheda e' **active-low**: `digitalWrite(pin, LOW)` accende il
canale, `HIGH` lo spegne. Quindi `valore > 0 -> LOW` (acceso).

## Perche' provide_safe()

`set_led()` usa `digitalWrite()`, cioe' tocca direttamente l'hardware. Per
questo e' registrata con **`Bridge.provide_safe()`** e non con
`Bridge.provide()`: la callback viene eseguita nel contesto del `loop()`
dell'MCU e non nel thread RPC del Bridge, dove `digitalWrite()` non andrebbe
chiamata.

## Componenti e cablaggio

Nessun cablaggio esterno: si usa il **LED RGB 3 integrato** sull'MCU di
Arduino UNO Q, con le costanti `LED3_R`, `LED3_G`, `LED3_B` gia' definite dal
core (pin PH10/PH11/PH12). Non vanno ridefinite con `#define LED3_R PH10`: il
core non dichiara i nomi `PH10`... e la compilazione fallisce.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere Run.
2. Il LED RGB 3 cicla rosso -> verde -> blu -> spento, un colore al secondo.
3. Console -> tab **Python**: mostra `LED: <colore>` ad ogni passo.

Codice del Capitolo 3 (Listati 3.5 e 3.6).
