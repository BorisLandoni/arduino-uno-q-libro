// Sketch MCU (STM32U585): espone il relè al Bridge.
// Capitolo 6 — Automazione e domotica (progetto integrato).
//
// Identico allo sketch del controllo manuale: l'MCU possiede il relè
// (pin D8 = PB4, logica attiva-bassa) e registra tre servizi Bridge.
// Tutta la logica applicativa (web + automazione a soglie) sta in Python.
//   - rele_accendi : chiude i contatti (bobina eccitata)
//   - rele_spegni  : apre i contatti (bobina a riposo)
//   - rele_stato   : restituisce 0 (spento) / 1 (acceso)

#include <Arduino_RouterBridge.h>

#define RELE_PIN 8        // D8 -> PB4, uscita digitale 3,3 V

// Logica attiva-bassa: LOW = bobina eccitata (ON), HIGH = a riposo (OFF)
#define RELE_ON  LOW
#define RELE_OFF HIGH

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

  Bridge.provide("rele_accendi", releAccendi);
  Bridge.provide("rele_spegni",  releSpegni);
  Bridge.provide("rele_stato",   releStato);
}

void loop() {
  delay(10);   // MCU in attesa: Linux comanda
}
