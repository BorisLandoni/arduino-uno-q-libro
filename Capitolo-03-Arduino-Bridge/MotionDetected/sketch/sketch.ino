// MCU: notifica asincrona su evento PIR (anticipazione Cap. 7)
#include <Arduino_RouterBridge.h>
#define PIR_PIN D2

void setup() {
  Bridge.begin();
  pinMode(PIR_PIN, INPUT);
}

void loop() {
  if (digitalRead(PIR_PIN) == HIGH) {
    Bridge.notify("motion_detected", (int)millis());
    delay(500); // al massimo due notifiche al secondo
  }
  delay(10);
}
