# Boot Status LED — indicatore di avvio Bridge (Cap. 3)

Pattern consigliato dal Capitolo 3 per gestire il **timing di avvio** del
Bridge. Linux impiega 20-30 s a completare il boot; solo dopo il processo
`arduino-router` accetta connessioni. `Bridge.begin()` e' bloccante e attende
il router, quindi all'accensione con alimentatore esterno (senza PC) lo sketch
resta fermo in `Bridge.begin()` per quei secondi. Il `LED_BUILTIN` segnala lo
stato: **spento** durante l'attesa, **acceso** quando il Bridge e' pronto.

## Come funziona

- **MCU** (`sketch/sketch.ino`): in `setup()` `digitalWrite(LED_BUILTIN, HIGH)`
  (LED spento, active-low) prima di `Bridge.begin()`; dopo l'handshake
  `digitalWrite(LED_BUILTIN, LOW)` (LED acceso = pronto). Il `loop()` esegue
  solo `delay(100)`.
- **Linux** (`python/main.py`): parte minimale che stampa una conferma in
  Console e mantiene viva l'app con `App.run()`; non espone ne' chiama servizi
  Bridge.

## Convenzione LED (active-low)

Sul LED integrato vale la logica active-low: `LOW` = acceso, `HIGH` = spento.
Convenzione dell'app: **LED acceso = Bridge pronto**.

## Componenti

Nessun componente esterno: solo Arduino UNO Q e il suo LED integrato.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere Run (o alimentare la
   scheda con alimentatore esterno per osservare l'attesa del boot).
2. Il LED resta spento durante il boot di Linux, poi si accende quando il
   Bridge e' pronto.

Codice del Capitolo 3; lo sketch corrisponde al Listato 3.9.
