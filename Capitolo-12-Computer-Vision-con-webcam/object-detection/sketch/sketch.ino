// ============================================================
// Sketch MCU (STM32U585) — Object detection (lato MCU)
// Capitolo 12 — Computer Vision con webcam
//
// Riceve da Linux la notifica one-way 'presenza_rilevata' con l'oggetto
// riconosciuto da YOLOv5n e la sua confidenza, e da' un feedback visivo
// con il LED RGB 3 (lampeggio blu). I LED RGB dell'UNO Q sono active-low:
// LOW = acceso.
//
// presenza_rilevata() tocca l'hardware (digitalWrite/Serial), quindi va
// registrata con Bridge.provide_safe(): gira nel contesto del loop().
//
// LIBRERIE: Arduino_RouterBridge
// ============================================================

#include <Arduino_RouterBridge.h>

// LED RGB 3 (controllato da MCU): active-low
#define LED3_R PH10
#define LED3_G PH11
#define LED3_B PH12

void presenza_rilevata(String oggetto, int confidenza) {
  Serial.print("Rilevato: ");
  Serial.print(oggetto);
  Serial.print(" (");
  Serial.print(confidenza);
  Serial.println("%)");

  // Feedback visivo: due lampeggi blu (active-low)
  for (int i = 0; i < 2; i++) {
    digitalWrite(LED3_B, LOW);
    delay(120);
    digitalWrite(LED3_B, HIGH);
    delay(120);
  }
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
  // provide_safe: la callback usa digitalWrite/Serial (hardware).
  Bridge.provide_safe("presenza_rilevata", presenza_rilevata);
  Serial.println("MCU pronto (object detection)");
}

void loop() {
  delay(100);  // MCU in attesa di notifiche Bridge
}
