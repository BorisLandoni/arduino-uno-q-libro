#include <Arduino_RouterBridge.h>

void setup() {
  // LED spento durante l'inizializzazione
  // (HIGH = off, logica attiva-bassa di Arduino UNO Q)
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, HIGH);

  Bridge.begin(); // bloccante: attende il router

  // LED acceso = Bridge pronto
  // (LOW = on, logica attiva-bassa di Arduino UNO Q)
  digitalWrite(LED_BUILTIN, LOW);
}

void loop() {
  delay(100);
}
