// ============================================================
// Sketch MCU (STM32U585) — LED Control
// Capitolo 3 — Arduino Bridge (pattern Linux -> MCU)
//
// L'MCU espone la funzione 'set_led' che Linux puo' chiamare per
// pilotare il LED RGB 3 della scheda. Il LED RGB e' active-low:
//   valore > 0 -> LOW  = canale ACCESO
//   valore = 0 -> HIGH = canale SPENTO
//
// IMPORTANTE (vedi cap3_code.md): set_led() tocca l'hardware
// (digitalWrite), quindi va registrata con Bridge.provide_safe(),
// che la esegue nel contesto del loop() invece che nel thread RPC.
//
// LIBRERIE: Arduino_RouterBridge
// ============================================================

#include <Arduino_RouterBridge.h>

// LED RGB 3 (controllato da MCU): active-low
#define LED3_R PH10
#define LED3_G PH11
#define LED3_B PH12

void set_led(int r, int g, int b) {
  digitalWrite(LED3_R, r > 0 ? LOW : HIGH);
  digitalWrite(LED3_G, g > 0 ? LOW : HIGH);
  digitalWrite(LED3_B, b > 0 ? LOW : HIGH);
}

void setup() {
  pinMode(LED3_R, OUTPUT);
  pinMode(LED3_G, OUTPUT);
  pinMode(LED3_B, OUTPUT);

  Bridge.begin();
  // provide_safe: la funzione usa digitalWrite (hardware), quindi
  // deve girare nel contesto del loop(), non nel thread RPC.
  Bridge.provide_safe("set_led", set_led);
}

void loop() {
  delay(100);  // MCU in attesa di comandi
}
