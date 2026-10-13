#include <Arduino_RouterBridge.h>

void setup() {
  Bridge.begin();
}

void loop() {
  int valore = analogRead(A0);
  Bridge.call("leggi_sensore", valore);
  delay(100);
}
