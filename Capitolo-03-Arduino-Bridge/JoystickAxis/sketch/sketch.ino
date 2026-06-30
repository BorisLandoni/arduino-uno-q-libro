// ============================================================
// Sketch MCU (STM32U585) — Joystick Axis
// Capitolo 3 — Arduino Bridge (esempio "axis")
//
// L'MCU legge due assi analogici (A0 = x, A1 = y) e li invia a
// Python con Bridge.call("axis", x, y) a ~100 campioni/secondo.
//
// NOTA HARDWARE: A0/A1 NON sono 5V tolerant. Tensione massima 3.3V.
//   ADC 12 bit: VREF+ ~= 3.3V, quindi fondo scala 4095 = 3.3V.
//
// LIBRERIE: Arduino_RouterBridge
// ============================================================

#include <Arduino_RouterBridge.h>

void setup() {
  Bridge.begin();  // handshake con il router Linux (bloccante)
}

void loop() {
  int x = analogRead(A0);     // 0..4095 (ADC 12 bit)
  int y = analogRead(A1);     // 0..4095
  Bridge.call("axis", x, y);  // invia i due assi a Python
  delay(10);                  // ~100 campioni/secondo
}
