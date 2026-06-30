// ============================================================
// Sketch MCU (STM32U585) — LED Matrix: bitmap personalizzata (Q)
// Capitolo 2 — "La LED Matrix: 8x13 pixel a vostra disposizione"
//
// Visualizza un'immagine fissa (una "Q" stilizzata) sulla matrice
// 8x13 (104 LED blu) definendo un array bidimensionale di byte:
// 1 = pixel acceso, 0 = pixel spento. La matrice ha 8 righe
// (indice 0..7) e 13 colonne (indice 0..12).
//
// NOTA (da verificare sull'hardware): renderBitmap(bitmap, righe, colonne)
// e' qui usata con un buffer byte 8x13. La firma e le dimensioni
// (8x13, diverse dall'UNO R4 che e' 8x12) sono coerenti con il testo,
// ma vanno confermate sull'implementazione reale di Arduino_LED_Matrix
// per UNO Q (vedi README).
//
// LIBRERIE: Arduino_LED_Matrix
// ============================================================

#include "Arduino_LED_Matrix.h"

ArduinoLEDMatrix matrix;

// Matrice 8x13: raffigura una Q stilizzata
// 0 = pixel spento | 1 = pixel acceso
byte logo[8][13] = {
  {0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0},
  {0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0},
  {1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0},
  {1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0},
  {1, 0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 0, 0},
  {0, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0},
  {0, 0, 1, 1, 1, 1, 1, 0, 1, 0, 0, 0, 0},
  {0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0}
};

void setup() {
  matrix.begin();
}

void loop() {
  matrix.renderBitmap(logo, 8, 13);
  delay(5000);
}
