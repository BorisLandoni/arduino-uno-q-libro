// ============================================================
// Sketch MCU (STM32U585) — Blink LED3 rosso (Hello World)
// Capitolo 2 — Setup e primo avvio
//
// Il classico Blink applicato al LED rosso di LED3, il LED RGB
// controllato direttamente dall'MCU STM32U585. I pin dei LED sono
// gia' definiti come costanti nel board support package di UNO Q
// (LED3_R = PH10), quindi non serve indicare numeri di pin a mano.
//
// IMPORTANTE: i LED di LED3 e LED4 sono ACTIVE-LOW:
//   LOW  = LED acceso
//   HIGH = LED spento
//
// LIBRERIE: nessuna (solo core Arduino UNO Q)
// ============================================================

void setup() {
  pinMode(LED3_R, OUTPUT);  // LED3 rosso: pin PH10 sullo STM32U585
}

void loop() {
  digitalWrite(LED3_R, LOW);   // Accende il rosso (active-low)
  delay(500);
  digitalWrite(LED3_R, HIGH);  // Spegne il rosso
  delay(500);
}
