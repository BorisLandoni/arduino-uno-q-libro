// Sketch MCU (STM32U585): rilevamento PIR con interrupt hardware.
// Capitolo 7 — Sicurezza e notifiche (versione base).
//
// Compiti dello sketch:
//  1. configurare un interrupt sul fronte di salita del pin D2 (uscita
//     del sensore PIR), così da reagire al movimento in pochi microsecondi;
//  2. notificare il lato Linux con Bridge.notify("motion_detected") quando
//     un evento viene rilevato, applicando un debounce software di 5 s;
//  3. esporre il servizio "pir_stato" che Python puo' interrogare per
//     leggere in modo sincrono lo stato istantaneo del pin.
//
// Nota pin: su Arduino UNO Q il pin D2 e' mappato su PB3 dell'STM32U585
// e supporta interrupt esterno EXTI3. La libreria gestisce la mappatura
// tramite digitalPinToInterrupt(PIN_PIR), quindi il codice resta portabile.

#include <Arduino_RouterBridge.h>

const int PIN_PIR = 2;                 // D2 — uscita del PIR (interrupt)
const unsigned long DEBOUNCE = 5000;   // ms minimi tra notifiche successive

volatile bool movimentoRilevato = false;
unsigned long ultimaNotifica = 0;

// ISR: imposta solo il flag, nessuna logica pesante.
// Le ISR non devono mai chiamare Bridge, Serial o delay().
void pir_isr() {
  movimentoRilevato = true;
}

// Funzione globale per Bridge.provide(): legge lo stato attuale del pin.
// Le lambda con cattura [&] non sono compatibili con i puntatori a
// funzione richiesti da Bridge.provide(), quindi si usa una funzione
// normale.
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

  // Servizio sincrono: Python legge lo stato attuale del pin.
  Bridge.provide("pir_stato", pir_leggi_stato);  // no lambda!
}

void loop() {
  if (movimentoRilevato) {
    unsigned long ora = millis();
    if ((ora - ultimaNotifica) > DEBOUNCE) {
      // Notifica Linux tramite Bridge.
      Bridge.notify("motion_detected");
      ultimaNotifica = ora;
      Monitor.println("[MCU] Evento PIR inviato a Linux");
    }
    movimentoRilevato = false;
  }
  delay(50);
}
