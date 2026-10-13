// ── sketch.ino — Bitmap personalizzata (lettera Q) ──
#include "Arduino_LED_Matrix.h"
ArduinoLEDMatrix matrix;
// Matrice 8x13: raffigura una Q stilizzata
// 0 = pixel spento | 1 = pixel acceso
byte logo[8][13] = {
  {0,0,1,1,1,1,1,0,0,0,0,0,0},
  {0,1,0,0,0,0,0,1,0,0,0,0,0},
  {1,0,0,0,0,0,0,0,1,0,0,0,0},
  {1,0,0,0,0,0,0,0,1,0,0,0,0},
  {1,0,0,0,1,1,0,0,1,0,0,0,0},
  {0,1,0,0,0,0,1,1,0,0,0,0,0},
  {0,0,1,1,1,1,1,0,1,0,0,0,0},
  {0,0,0,0,0,0,0,0,0,0,0,0,0}
};
void setup() {
  matrix.begin();
}
void loop() {
  matrix.renderBitmap(logo, 8, 13);
  delay(5000);
}
