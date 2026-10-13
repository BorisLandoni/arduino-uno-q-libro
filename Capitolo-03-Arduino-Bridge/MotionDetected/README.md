# Motion Detected — notifica asincrona PIR (Cap. 3)

Esempio di **notifica asincrona** del Bridge. L'MCU rileva il movimento con un
sensore PIR su `D2` e invia a Linux una notifica **unidirezionale**
(fire-and-forget) `motion_detected`, passando il timestamp `millis()` dell'MCU.
L'MCU non attende risposta e il suo `loop()` resta reattivo ai nuovi eventi.
Su Linux la funzione registrata viene eseguita in un thread separato appena
arriva il messaggio. (Pattern ripreso in modo approfondito nel Capitolo 7.)

## Come funziona

- **MCU** (`sketch/sketch.ino`): `Bridge.begin()` + `pinMode(PIR_PIN, INPUT)`
  (`PIR_PIN` = `D2`); nel `loop()`, se `digitalRead(PIR_PIN) == HIGH`, chiama
  `Bridge.notify("motion_detected", (int)millis())` e attende 500 ms; tra una
  lettura e l'altra attende 10 ms. Finché l'uscita del PIR resta alta arriva
  quindi una notifica ogni mezzo secondo circa: un solo passaggio ne produce
  diverse, tante quanto dura l'impulso del sensore (lo regola il trimmer del
  tempo del PIR). Nel Capitolo 7 l'interrupt sul fronte di salita e una pausa
  minima di 5 s trasformano gli impulsi in una sola notifica per rilevamento.
- **Linux** (`python/main.py`): `Bridge.provide('motion_detected', motion_detected)`;
  la funzione stampa l'orario locale e il timestamp ricevuto. `App.run()` in coda.

## Perche' notify() e non call()

`Bridge.call()` e' **sincrona**: attende la risposta dall'altro lato.
`Bridge.notify()` invia il messaggio e prosegue subito, senza attendere: e' la
primitiva adatta a segnalare un evento come il movimento. Il nome del servizio
e l'argomento (un intero) coincidono con il `provide('motion_detected', ...)`
lato Python.

## Componenti e cablaggio

Sensore di movimento PIR (es. HC-SR501) su Arduino UNO Q:

| PIR  | Arduino UNO Q |
|------|---------------|
| VCC  | 5V            |
| GND  | GND           |
| OUT  | D2            |

L'uscita OUT del PIR e' digitale (alto/basso): `D2` la legge con `digitalRead()`.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere Run.
2. Passare la mano davanti al PIR: nella Console -> tab **Python** compare
   `[HH:MM:SS] Movimento rilevato (MCU: <ms> ms)`.

Codice del Capitolo 3 (Listati 3.7 e 3.8).
