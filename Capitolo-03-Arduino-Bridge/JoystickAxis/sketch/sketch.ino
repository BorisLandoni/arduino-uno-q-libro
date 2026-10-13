// Sketch: l'MCU legge due assi e li invia a Python
#include <Arduino_RouterBridge.h>

void setup() {
  Bridge.begin();
  analogReadResolution(12); // 12 bit: valori 0..4095
}

void loop() {
  int x = analogRead(A0); // 0..4095 (ADC a 12 bit)
  int y = analogRead(A1); // 0..4095
  Bridge.call("axis", x, y);
  delay(10); // ~60 campioni al secondo: call() aspetta la risposta
}
