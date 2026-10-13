# LED Control — Linux comanda l'MCU (Cap. 3)

Esempio del verso opposto del Bridge: il pattern **Linux -> MCU**. Lo script
Python decide la sequenza di colori e chiama `set_led(r, g, b)` esposta
dall'MCU, che pilota il **LED RGB 3** integrato sulla scheda. Qui e' il loop
Python a guidare il timing, mentre l'MCU attende passivamente nel suo `loop()`.

## Come funziona

- **Linux** (`python/main.py`): la funzione `loop()` scorre la lista `colori`
  e per ciascuno chiama `Bridge.call('set_led', r, g, b)` con un ritardo di 1 s.
  `App.run(user_loop=loop)` mantiene attivo il Bridge e richiama `loop()` di
  continuo (l'API `App.on_start()` non esiste in App Lab).
- **MCU** (`sketch/sketch.ino`): registra `set_led` con
  `Bridge.provide_safe("set_led", set_led)` e nel `loop()` esegue solo `delay()`.

Il LED RGB della scheda e' **active-low**: `digitalWrite(pin, LOW)` accende il
canale, `HIGH` lo spegne. Quindi `valore > 0 -> LOW` (acceso).

## Fix di revisione applicato

`set_led()` usa `digitalWrite()` (accesso hardware/Arduino API). Per la regola
delle API Bridge, una funzione che tocca l'hardware va registrata con
**`Bridge.provide_safe()`** invece di `Bridge.provide()`: cosi' viene eseguita
nel contesto del `loop()` e non nel thread RPC ad alta priorita' (dove
`digitalWrite` non andrebbe chiamata). Il testo del capitolo usa `Bridge.provide()`;
qui e' stato corretto in `provide_safe()` (rif. cap3_code.md, regola API Bridge).

## Componenti e cablaggio

Nessun cablaggio esterno: si usa il **LED RGB 3 integrato** sull'MCU di
Arduino UNO Q, con le costanti `LED3_R`, `LED3_G`, `LED3_B` gia' definite dal
core (pin PH10/PH11/PH12). Non vanno ridefinite con `#define LED3_R PH10`: il
core non dichiara i nomi `PH10`... e la compilazione fallisce.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere Run.
2. Il LED RGB 3 cicla rosso -> verde -> blu -> spento, un colore al secondo.
3. Console -> tab **Main**: mostra `LED: <colore>` ad ogni passo.

Codice tratto dal Capitolo 3 (Code Block 8-12), con `provide()` -> `provide_safe()`.
