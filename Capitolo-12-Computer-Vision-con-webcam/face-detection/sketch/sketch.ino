// ============================================================
// Sketch MCU (STM32U585) — Face detection (lato MCU)
// Capitolo 12 — Computer Vision con webcam
//
// Riceve da Linux la notifica one-way 'presenza_rilevata' quando la
// webcam vede o smette di vedere un volto e accende/spegne il LED RGB 3
// verde della scheda. I LED RGB dell'UNO Q sono active-low: LOW = acceso.
//
// presenza_rilevata() tocca l'hardware (digitalWrite/Serial), quindi va
// registrata con Bridge.provide_safe(): viene eseguita nel contesto del
// loop() invece che nel thread RPC ad alta priorita'.
//
// LIBRERIE: Arduino_RouterBridge
// ============================================================

#include <Arduino_RouterBridge.h>

// LED RGB 3 (controllato da MCU): active-low. Le costanti LED3_R,
// LED3_G e LED3_B (PH10/PH11/PH12) sono gia' definite dal core:
// non vanno ridefinite (PH10 non e' un simbolo valido nello sketch).

void presenza_rilevata(String oggetto, int confidenza) {
  bool presente = (confidenza > 0);
  // Verde acceso quando c'e' un volto, spento altrimenti (active-low)
  digitalWrite(LED3_G, presente ? LOW : HIGH);
  Serial.print("Presenza: ");
  Serial.print(oggetto);
  Serial.print(" (");
  Serial.print(confidenza);
  Serial.println("%)");
}

void setup() {
  Serial.begin(115200);

  pinMode(LED3_R, OUTPUT);
  pinMode(LED3_G, OUTPUT);
  pinMode(LED3_B, OUTPUT);
  digitalWrite(LED3_R, HIGH);  // tutti i canali spenti all'avvio
  digitalWrite(LED3_G, HIGH);
  digitalWrite(LED3_B, HIGH);

  Bridge.begin();
  // provide_safe: la callback usa digitalWrite/Serial (hardware), quindi
  // deve girare nel contesto del loop(), non nel thread RPC.
  Bridge.provide_safe("presenza_rilevata", presenza_rilevata);
  Serial.println("MCU pronto (face detection)");
}

void loop() {
  delay(100);  // MCU in attesa di notifiche Bridge
}
