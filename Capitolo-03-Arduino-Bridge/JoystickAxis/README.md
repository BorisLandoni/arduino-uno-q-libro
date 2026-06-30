# Joystick Axis — assi analogici via Bridge (Cap. 3)

L'esempio "axis" del Capitolo 3, anche incluso tra i template di Arduino App Lab.
E' il primo esempio completo del pattern **MCU -> Linux**: l'MCU legge due assi
analogici e li invia a Python, che li visualizza in tempo reale.

## Come funziona

- **MCU** (`sketch/sketch.ino`): nel `loop()` legge `A0` (x) e `A1` (y) con
  `analogRead()` (ADC 12 bit, 0..4095) e chiama `Bridge.call("axis", x, y)` ogni
  10 ms (~100 campioni/s).
- **Linux** (`python/main.py`): `Bridge.provide('axis', axis)` registra la
  funzione `axis(x, y)` che stampa i valori; `App.run()` resta in coda.

Il servizio `axis` e i due argomenti interi combaciano sui due lati.

## Componenti e cablaggio

Joystick analogico a 2 assi (es. KY-023) su Arduino UNO Q:

| Joystick | UNO Q |
|----------|-------|
| VCC      | 5V    |
| GND      | GND   |
| VRx      | A0    |
| VRy      | A1    |
| SW       | D2    |

In alternativa, due potenziometri su `A0`/`A1` (cursore sul pin analogico,
estremi tra `GND` e `3.3V`).

**Attenzione**: `A0`/`A1` non sono 5V tolerant. Anche se il joystick e'
alimentato a 5V, l'escursione delle uscite VRx/VRy deve restare entro 3.3V; se
necessario alimentare il joystick a 3.3V. Il pulsante `SW` (D2) non e' usato in
questo esempio.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere Run.
2. Aprire la Console -> tab **Main**: scorrono le coppie `x: <v>  y: <v>` mentre
   si muove il joystick (o si ruotano i potenziometri).

Codice tratto dal Capitolo 3 (Code Block 5 e 6), nessuna modifica funzionale.
