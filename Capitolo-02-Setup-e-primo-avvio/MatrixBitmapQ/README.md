# LED Matrix — bitmap personalizzata Q (Cap. 2)

Visualizza un'immagine fissa (una "Q" stilizzata) sulla **LED Matrix** 8x13
(104 LED blu) di Arduino UNO Q, gestita dall'MCU STM32U585.

## Come funziona

- **MCU** (`sketch/sketch.ino`): definisce `byte logo[8][13]` dove `1` accende
  il pixel e `0` lo spegne (8 righe, indice 0..7; 13 colonne, indice 0..12). In
  `loop()` chiama `renderBitmap(logo, 8, 13)` e attende 5 s.
- **Linux** (`python/main.py`): minimale, solo `App.run()`.

## renderBitmap su UNO Q

Nella libreria `Arduino_LED_Matrix` di UNO Q (inclusa nel core, da non elencare
in `sketch.yaml`) `renderBitmap(bitmap, righe, colonne)` e' una macro che chiama
`loadPixels(&bitmap[0][0], righe * colonne)`: accetta quindi direttamente un
buffer `byte` 8x13 (104 pixel; l'UNO R4 ha invece una matrice 8x12). Verificato
in compilazione con il core `arduino:zephyr` 1.0.0.

## Matrice monocromatica

I 104 LED sono blu monocromatici: la bitmap rappresenta solo acceso/spento, non
un colore.

## Timing di boot

Evitare di accedere alla matrice nei primi 20-30 s dall'accensione (l'MCU la usa
per l'animazione di boot).

## Componenti

Nessun componente esterno: solo Arduino UNO Q e la sua LED Matrix integrata.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere **Run**.
2. La "Q" stilizzata appare fissa sulla matrice. Modificare l'array `logo` per
   disegnare altre icone.

Codice tratto dal Capitolo 2 (Code Block 23).
