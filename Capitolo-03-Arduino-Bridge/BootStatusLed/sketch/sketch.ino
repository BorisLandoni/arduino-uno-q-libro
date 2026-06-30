// ============================================================
// Sketch MCU (STM32U585) — Boot Status LED
// Capitolo 3 — Arduino Bridge: pattern "LED di stato durante il boot"
//
// Linux impiega 20-30 s per il boot completo; solo dopo il processo
// arduino-router accetta connessioni. Bridge.begin() e' bloccante e
// attende il router. Questo pattern usa il LED_BUILTIN per segnalare
// lo stato: spento durante l'attesa, acceso quando il Bridge e' pronto.
//
// NOTA HARDWARE (active-low, UNO Q):
//   HIGH = LED SPENTO    LOW = LED ACCESO
//
// LIBRERIE: Arduino_RouterBridge
// ============================================================

#include <Arduino_RouterBridge.h>

void setup() {
  // LED spento durante l'inizializzazione (HIGH = off, logica attiva-bassa UNO Q)
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, HIGH);

  Bridge.begin();  // attende fino a ~30s che il router Linux sia pronto

  // LED acceso = Bridge pronto (LOW = on, logica attiva-bassa UNO Q)
  digitalWrite(LED_BUILTIN, LOW);
}

void loop() {
  // Sketch dimostrativo: nessuna logica nel loop.
  delay(100);
}
