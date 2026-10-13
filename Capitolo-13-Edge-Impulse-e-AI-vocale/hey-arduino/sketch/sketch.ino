// ============================================================
// Sketch MCU (STM32U585) - Esempio "Hey Arduino"
// Capitolo 13 - Edge Impulse e intelligenza artificiale vocale
//
// Il lato Linux (Brick keyword_spotting) riconosce la wake word "hey arduino"
// dal microfono della webcam USB e, a ogni rilevamento, chiama via Bridge il
// servizio "led_verde_on". L'MCU accende il canale VERDE del LED RGB integrato
// per un breve lampeggio (3 volte), poi lo spegne.
//
// LED RGB integrato: ATTIVA-BASSA (LOW = acceso, HIGH = spento).
//
// La callback tocca l'hardware (digitalWrite), quindi va registrata con
// Bridge.provide_safe(), che la esegue nel contesto del loop().
//
// LIBRERIE: Arduino_RouterBridge
// ============================================================

#include <Arduino_RouterBridge.h>

// Canale verde di LED3, il LED RGB pilotato dall'MCU (active-low).
// LED3_G e' definito dal core di Arduino UNO Q (LEDG non esiste).
#define LED_VERDE LED3_G

void lampeggiaVerde() {
  for (int i = 0; i < 3; i++) {
    digitalWrite(LED_VERDE, LOW);   // acceso (active-low)
    delay(120);
    digitalWrite(LED_VERDE, HIGH);  // spento
    delay(120);
  }
}

// Servizio Bridge chiamato dal lato Linux a ogni wake word riconosciuta.
// provide_safe: la callback tocca l'hardware (esecuzione nel contesto loop()).
void led_verde_on() {
  lampeggiaVerde();
}

void setup() {
  pinMode(LED_VERDE, OUTPUT);
  digitalWrite(LED_VERDE, HIGH);  // LED spento all'avvio (active-low)

  Bridge.begin();
  Bridge.provide_safe("led_verde_on", led_verde_on);
}

void loop() {
  // Niente da fare: le chiamate Bridge registrate con provide_safe()
  // vengono eseguite automaticamente tra un giro e l'altro di loop().
}
