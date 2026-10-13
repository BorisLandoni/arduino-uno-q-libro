#include <Arduino_RouterBridge.h>

#define RELE_PIN 8        // D8 -> PB4, uscita digitale 3,3 V

// Logica attiva-alta: HIGH = bobina eccitata (ON)
//                     LOW  = bobina a riposo (OFF)
#define RELE_ON  HIGH
#define RELE_OFF LOW

bool statoRele = false;   // false = spento

// Servizio: chiude i contatti del relè
void releAccendi() {
  digitalWrite(RELE_PIN, RELE_ON);
  statoRele = true;
}

// Servizio: apre i contatti del relè
void releSpegni() {
  digitalWrite(RELE_PIN, RELE_OFF);
  statoRele = false;
}

// Servizio: restituisce lo stato (0 = spento, 1 = acceso)
int releStato() {
  return statoRele ? 1 : 0;
}

void setup() {
  Bridge.begin();
  pinMode(RELE_PIN, OUTPUT);
  digitalWrite(RELE_PIN, RELE_OFF);   // sicurezza: spento all'avvio
  Bridge.provide_safe("rele_accendi", releAccendi);
  Bridge.provide_safe("rele_spegni",  releSpegni);
  Bridge.provide("rele_stato",   releStato);
}

void loop() {
  delay(10);   // MCU in attesa: Linux comanda
}
