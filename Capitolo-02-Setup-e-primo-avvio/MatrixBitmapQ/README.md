# LED Matrix — bitmap personalizzata Q (Cap. 2)

Visualizza un'immagine fissa (una "Q" stilizzata) sulla **LED Matrix** 8x13
(104 LED blu) di Arduino UNO Q, gestita dall'MCU STM32U585.

## Come funziona

- **MCU** (`sketch/sketch.ino`): definisce `byte logo[8][13]` dove `1` accende
  il pixel e `0` lo spegne (8 righe, indice 0..7; 13 colonne, indice 0..12). In
  `loop()` chiama `renderBitmap(logo, 8, 13)` e attende 5 s.
- **Linux** (`python/main.py`): minimale, solo `App.run()`.

## Nota da verificare — firma di renderBitmap

`renderBitmap(bitmap, righe, colonne)` e' qui usata con un buffer `byte` 8x13.
Le dimensioni (8x13 = 104 pixel, diverse dall'UNO R4 che e' 8x12) sono coerenti
con il testo del capitolo, ma la firma esatta va **confermata
sull'implementazione reale** di `Arduino_LED_Matrix` per UNO Q: alcune varianti
della libreria accettano solo un frame `uint32_t[3]`. Se cosi' fosse, adattare
l'esempio convertendo la matrice `logo` nei tre word del frame. Rif. revisione
cap2 (voce DA-VERIFICARE sul Code Block 23).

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
