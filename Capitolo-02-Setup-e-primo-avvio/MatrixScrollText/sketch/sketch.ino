// ── sketch.ino — Scrolling testo ──
#include <ArduinoGraphics.h>
#include "Arduino_LED_Matrix.h"
ArduinoLEDMatrix matrix;
void setup() {
  matrix.begin();
}
void loop() {
  matrix.beginDraw();
  matrix.stroke(0xFF, 0xFF, 0xFF);     // Pixel accesi
  matrix.textScrollSpeed(80);          // ms per frame (più alto = più lento)
  matrix.textFont(Font_5x7);
  matrix.beginText(0, 1, 0xFFFFFF);
  matrix.println(" Arduino UNO Q ");
  matrix.endText(SCROLL_LEFT);
  matrix.endDraw();
}
