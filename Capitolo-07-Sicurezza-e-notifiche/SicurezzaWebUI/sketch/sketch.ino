// Sketch MCU (STM32U585): rilevamento PIR con interrupt hardware.
// Capitolo 7 — Sicurezza e notifiche (progetto completo con web UI).
//
// Identico allo sketch della versione base: rileva il movimento con un
// interrupt sul fronte di salita di D2, applica un debounce software di
// 5 s e notifica Linux con Bridge.notify("motion_detected"). Espone inoltre
// il servizio "pir_stato", qui usato dalla web UI Flask per mostrare in
// tempo reale lo stato istantaneo del pin.
//
// Nota pin: su Arduino UNO Q il pin D2 e' mappato su PB3 dell'STM32U585
// e supporta interrupt esterno EXTI3. digitalPinToInterrupt(PIN_PIR)
// gestisce la mappatura, mantenendo il codice portabile.

#include <Arduino_RouterBridge.h>

const int PIN_PIR = 2;                 // D2 — uscita del PIR (interrupt)
const unsigned long DEBOUNCE = 5000;   // ms minimi tra notifiche successive

volatile bool movimentoRilevato = false;
unsigned long ultimaNotifica = 0;

// ISR: imposta solo il flag, nessuna logica pesante.
void pir_isr() {
  movimentoRilevato = true;
}

// Funzione globale per Bridge.provide() (no lambda con cattura [&]).
int pir_leggi_stato() {
  return (int)digitalRead(PIN_PIR);
}

void setup() {
  Bridge.begin();
  Monitor.begin();
  pinMode(PIN_PIR, INPUT);

  // Interrupt sul fronte di salita del segnale PIR (LOW -> HIGH).
  attachInterrupt(
    digitalPinToInterrupt(PIN_PIR),
    pir_isr,
    RISING
  );

  // Servizio sincrono: la web UI legge lo stato attuale del pin.
  Bridge.provide("pir_stato", pir_leggi_stato);  // no lambda!
}

void loop() {
  if (movimentoRilevato) {
    unsigned long ora = millis();
    if ((ora - ultimaNotifica) > DEBOUNCE) {
      Bridge.notify("motion_detected");
      ultimaNotifica = ora;
      Monitor.println("[MCU] Evento PIR inviato a Linux");
    }
    movimentoRilevato = false;
  }
  delay(50);
}
