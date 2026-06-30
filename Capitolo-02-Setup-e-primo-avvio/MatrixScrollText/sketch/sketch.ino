// ============================================================
// Sketch MCU (STM32U585) — LED Matrix: testo scorrevole
// Capitolo 2 — "La LED Matrix: 8x13 pixel a vostra disposizione"
//
// Fa scorrere il testo "Arduino UNO Q" da destra a sinistra sulla
// matrice 8x13 (104 LED) gestita dall'MCU. La libreria
// Arduino_LED_Matrix e' inclusa nel board support package di UNO Q.
//
// NOTA: la matrice di UNO Q e' MONOCROMATICA (104 LED blu). I valori
// di colore passati a stroke()/beginText() non selezionano una tinta:
// qualsiasi valore diverso da zero accende il pixel, 0 lo spegne.
//
// LIBRERIE: Arduino_LED_Matrix
// ============================================================

#include "Arduino_LED_Matrix.h"

ArduinoLEDMatrix matrix;

void setup() {
  matrix.begin();
}

void loop() {
  matrix.beginDraw();
  matrix.stroke(0xFF, 0xFF, 0xFF);  // Pixel acceso: matrice monocromatica, qualsiasi valore != 0 accende
  matrix.textScrollSpeed(80);       // ms per frame (piu' alto = piu' lento; prova 40..150)
  matrix.textFont(Font_5x7);
  matrix.beginText(0, 1, 0xFFFFFF);
  matrix.println(" Arduino UNO Q ");
  matrix.endText(SCROLL_LEFT);
  matrix.endDraw();
}
