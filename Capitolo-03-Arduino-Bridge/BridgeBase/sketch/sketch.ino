// ============================================================
// Sketch MCU (STM32U585) — Bridge Base: leggi_sensore
// Capitolo 3 — Arduino Bridge
//
// L'MCU legge l'ingresso analogico A0 (ADC 12 bit, 0..4095) e
// chiama la funzione remota 'leggi_sensore' registrata da Python.
// E' l'esempio piu' semplice del pattern MCU -> Linux.
//
// LIBRERIE: Arduino_RouterBridge
// ============================================================

#include <Arduino_RouterBridge.h>

void setup() {
  // Handshake con il router Linux. Bloccante: lo sketch non
  // procede finche' il canale Bridge non e' pronto.
  Bridge.begin();
}

void loop() {
  int valore = analogRead(A0);           // 0..4095 (ADC 12 bit)
  Bridge.call("leggi_sensore", valore);  // chiama la funzione Python
  delay(100);
}
