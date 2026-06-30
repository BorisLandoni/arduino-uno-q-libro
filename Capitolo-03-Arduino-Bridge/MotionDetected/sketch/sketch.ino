// ============================================================
// Sketch MCU (STM32U585) — Motion Detected (notifica asincrona)
// Capitolo 3 — Arduino Bridge (anticipazione Cap. 7)
//
// L'MCU legge un sensore PIR su D2; quando rileva movimento invia
// a Linux una NOTIFICA ASINCRONA (one-way) 'motion_detected' con il
// timestamp millis(), senza attendere alcuna risposta. Cosi' il loop()
// resta libero di reagire a nuovi eventi.
//
// FIX (vedi cap3_code.md): il testo usa Bridge.call("motion_detected", ...)
// pur descrivendo una notifica asincrona; Bridge.call() e' invece sincrona.
// Qui si usa la primitiva fire-and-forget corretta: Bridge.notify(...).
//
// LIBRERIE: Arduino_RouterBridge
// ============================================================

#include <Arduino_RouterBridge.h>

#define PIR_PIN D2

void setup() {
  Bridge.begin();
  pinMode(PIR_PIN, INPUT);
}

void loop() {
  if (digitalRead(PIR_PIN) == HIGH) {
    // Notifica asincrona one-way: l'MCU non si blocca in attesa.
    Bridge.notify("motion_detected", (int)millis());
    delay(500);  // debounce
  }
  delay(10);
}
