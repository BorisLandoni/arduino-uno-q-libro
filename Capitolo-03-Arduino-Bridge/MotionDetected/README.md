# Motion Detected — notifica asincrona PIR (Cap. 3)

Esempio di **notifica asincrona** del Bridge. L'MCU rileva il movimento con un
sensore PIR su `D2` e invia a Linux una notifica **unidirezionale**
(fire-and-forget) `motion_detected`, passando il timestamp `millis()` dell'MCU.
L'MCU non attende risposta e il suo `loop()` resta reattivo ai nuovi eventi.
Su Linux la funzione registrata viene eseguita in un thread separato appena
arriva il messaggio. (Pattern ripreso in modo approfondito nel Capitolo 7.)

## Come funziona

- **MCU** (`sketch/sketch.ino`): `Bridge.begin()` + `pinMode(D2, INPUT)`; nel
  `loop()`, se `digitalRead(PIR_PIN) == HIGH`, chiama
  `Bridge.notify("motion_detected", (int)millis())` e applica un debounce di 500 ms.
- **Linux** (`python/main.py`): `Bridge.provide('motion_detected', motion_detected)`;
  la funzione stampa l'orario locale e il timestamp ricevuto. `App.run()` in coda.

## Fix di revisione applicato

Il capitolo introduce questo come esempio di notifica **asincrona
unidirezionale** ("l'MCU invia un messaggio a Linux senza aspettare risposta")
e poco prima afferma che `Bridge.call()` e' **sincrona**. Il listato del libro
usa pero' `Bridge.call("motion_detected", (int)millis())`, che e' la primitiva
sincrona — contraddicendo la prosa. Qui e' stato corretto in
**`Bridge.notify("motion_detected", (int)millis())`**, la primitiva
fire-and-forget coerente con la descrizione (rif. cap3_code.md, riga "Notifiche
asincrone", Code Block 13). Il nome del servizio e l'argomento (un intero)
restano allineati con il `provide('motion_detected', ...)` lato Python.

## Componenti e cablaggio

Sensore di movimento PIR (es. HC-SR501) su Arduino UNO Q:

| PIR  | UNO Q |
|------|-------|
| VCC  | 5V    |
| GND  | GND   |
| OUT  | D2    |

L'uscita OUT del PIR e' digitale (alto/basso): `D2` la legge con `digitalRead()`.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere Run.
2. Passare la mano davanti al PIR: nella Console -> tab **Main** compare
   `[HH:MM:SS] Movimento rilevato (MCU: <ms>ms)`.

Codice tratto dal Capitolo 3 (Code Block 13-15), con `call()` -> `notify()`.
