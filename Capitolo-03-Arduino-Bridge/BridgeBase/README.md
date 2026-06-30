# Bridge Base — leggi_sensore (Cap. 3)

Esempio minimo di Arduino Bridge nel pattern **MCU -> Linux**. L'MCU campiona
l'ingresso analogico `A0` e, ogni 100 ms, chiama la funzione remota
`leggi_sensore(valore)` esposta dallo script Python. Python stampa il valore
ricevuto sulla Console di App Lab (tab **Main**).

## Come funziona

- **MCU** (`sketch/sketch.ino`): `Bridge.begin()` in `setup()`, poi nel `loop()`
  `analogRead(A0)` -> `Bridge.call("leggi_sensore", valore)`.
- **Linux** (`python/main.py`): `Bridge.provide('leggi_sensore', leggi_sensore)`
  registra la funzione; `App.run()` mantiene attivo il Bridge.

Il nome del servizio (`leggi_sensore`) e il numero/tipo di argomenti coincidono
sui due lati: `call("leggi_sensore", int)` <-> `def leggi_sensore(valore)`.

## Componenti e cablaggio

- Arduino UNO Q.
- (Opzionale) un potenziometro su `A0`: cursore sul pin analogico, estremi tra
  `GND` e `3.3V`. **`A0` non e' 5V tolerant**: usare al massimo 3.3V (fondo scala
  4095 = 3.3V). Senza nulla collegato, `A0` legge un valore flottante.

## Come eseguire

1. Importare la cartella in Arduino App Lab.
2. Premere Run: lo sketch viene caricato sull'MCU e `main.py` sull'MPU Linux.
3. Aprire la Console -> tab **Main**: si vede scorrere `Ricevuto dal MCU: <valore>`.

Codice tratto dal Capitolo 3 (Code Block 2 e 4), nessuna modifica funzionale.
