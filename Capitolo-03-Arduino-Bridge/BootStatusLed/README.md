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
  `digitalWrite(LED_BUILTIN, LOW)` (LED acceso = pronto).
- **Linux** (`python/main.py`): parte minimale che mantiene viva l'app e stampa
  una conferma in Console; non espone ne' chiama servizi Bridge.

## Convenzione LED (active-low)

Sul UNO Q il LED e' **active-low**: `HIGH = spento`, `LOW = acceso`. I commenti
dello sketch sono allineati al codice (item #1 della revisione di aprile, dove i
commenti `LED_BUILTIN` risultavano invertiti, e' risolto). Convenzione adottata:
**LED acceso = Bridge pronto** (rif. cap3_code.md, Code Block 16-19). Nota: il
file gia' estratto `Codice/MCU/Cap03_Block08_led_builtin_bridge.ino` usa la
semantica opposta; qui si segue la versione del testo ODT attuale.

## Componenti

Nessun componente esterno: solo Arduino UNO Q e il suo LED integrato.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere Run (o alimentare la
   scheda con alimentatore esterno per osservare l'attesa del boot).
2. Il LED resta spento durante il boot di Linux, poi si accende quando il
   Bridge e' pronto.

Codice tratto dal Capitolo 3 (Code Block 16-19), commenti coerenti con la logica active-low.
