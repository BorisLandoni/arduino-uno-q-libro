// ── sketch.ino ──
// Sketch: Blink LED3 (rosso) — controllato da MCU STM32U585
// I LED di LED3 e LED4 sono active-low:
//   LOW  = LED acceso
//   HIGH = LED spento
void setup() {
  pinMode(LED3_R, OUTPUT);   // LED3 rosso: pin PH10 sullo STM32U585
}
void loop() {
  digitalWrite(LED3_R, LOW);   // Accende il rosso (active-low)
  delay(500);
  digitalWrite(LED3_R, HIGH);  // Spegne il rosso
  delay(500);
}
