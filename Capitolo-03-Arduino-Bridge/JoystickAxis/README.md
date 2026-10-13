# Joystick Axis — assi analogici via Bridge (Cap. 3)

L'esempio "axis" del Capitolo 3, anche incluso tra i template di Arduino App Lab.
E' il primo esempio completo del pattern **MCU -> Linux**: l'MCU legge due assi
analogici e li invia a Python, che li visualizza in tempo reale.

## Come funziona

- **MCU** (`sketch/sketch.ino`): in `setup()` chiama `Bridge.begin()` e
  `analogReadResolution(12)`; nel `loop()` legge `A0` (x) e `A1` (y) con
  `analogRead()` (ADC 12 bit, 0..4095) e chiama `Bridge.call("axis", x, y)`, con
  10 ms di pausa tra due letture. Si ottengono circa 60 campioni al secondo:
  `Bridge.call()` aspetta la risposta di Python, e quel tempo si somma alla pausa.
- **Linux** (`python/main.py`): `Bridge.provide('axis', axis)` registra la
  funzione `axis(x, y)` che stampa i valori; `App.run()` resta in coda.

Il servizio `axis` e i due argomenti interi combaciano sui due lati.

## Componenti e cablaggio

Joystick analogico a 2 assi (es. KY-023) su Arduino UNO Q:

| Pin del modulo joystick | Arduino UNO Q |
|-------------------------|---------------|
| GND                     | GND           |
| +5V                     | 3,3 V         |
| VRx                     | A0            |
| VRy                     | A1            |
| SW                      | non collegato |

In alternativa, due potenziometri su `A0`/`A1` (cursore sul pin analogico,
estremi tra `GND` e 3,3 V).

**Attenzione**: `A0`/`A1` non sono 5 V tolerant. Il pin del modulo si chiama
"+5V", ma va collegato al **3,3 V** di Arduino UNO Q: così l'escursione delle
uscite VRx/VRy resta entro 3,3 V (fondo scala 4095). Il pulsante `SW` non è
usato in questo esempio.

Valori tipici: a riposo circa 2.000–2.050 su entrambi gli assi, 0 e 4095 a fine
corsa. Quale asse corrisponda a destra/sinistra o su/giù dipende da come è
orientato il modulo.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere Run.
2. Aprire la Console -> tab **Python**: scorrono le coppie `x: <valore>`
   `y: <valore>` (separate da tabulazioni) mentre si muove il joystick (o si
   ruotano i potenziometri).

Codice del Capitolo 3 (Listati 3.3 e 3.4).
