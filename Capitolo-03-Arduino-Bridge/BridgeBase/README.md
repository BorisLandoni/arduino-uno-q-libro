# Bridge Base — leggi_sensore (Cap. 3)

Esempio minimo di Arduino Bridge nel pattern **MCU -> Linux**. L'MCU campiona
l'ingresso analogico `A0` e, ogni 100 ms, chiama la funzione remota
`leggi_sensore(valore)` esposta dallo script Python. Python stampa il valore
ricevuto sulla Console di App Lab (tab **Python**).

## Come funziona

- **MCU** (`sketch/sketch.ino`): `Bridge.begin()` in `setup()`, poi nel `loop()`
  `analogRead(A0)` -> `Bridge.call("leggi_sensore", valore)`.
- **Linux** (`python/main.py`): `Bridge.provide('leggi_sensore', leggi_sensore)`
  registra la funzione; `App.run()` mantiene attivo il Bridge.

Il nome del servizio (`leggi_sensore`) e il numero/tipo di argomenti coincidono
sui due lati: `call("leggi_sensore", int)` <-> `def leggi_sensore(valore)`.

Lo sketch non imposta `analogReadResolution()`, quindi `analogRead()` lavora
con la risoluzione predefinita del core (l'esempio Joystick Axis mostra come
passare a 12 bit, 0..4095).

## Componenti e cablaggio

- Arduino UNO Q.
- (Opzionale) un potenziometro su `A0`: cursore sul pin analogico, estremi tra
  `GND` e `3.3V`. **`A0` non e' 5 V tolerant**: usare al massimo 3,3 V. Senza
  nulla collegato, `A0` legge un valore flottante.

## Come eseguire

1. Importare la cartella in Arduino App Lab.
2. Premere Run: lo sketch viene caricato sull'MCU e `main.py` sull'MPU Linux.
3. Aprire la Console -> tab **Python**: si vede scorrere
   `Ricevuto dall'MCU: <valore>`.

Codice del Capitolo 3 (Listati 3.1 e 3.2).
