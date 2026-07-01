// ============================================================
// Sketch MCU (STM32U585) - Assistente vocale
// Capitolo 13 - Edge Impulse e intelligenza artificiale vocale
//
// Il lato Linux riconosce le parole chiave "accendi"/"spegni" dal microfono
// della webcam USB (modello Edge Impulse PERSONALIZZATO assistente_v1.eim) e,
// via Bridge, chiama i servizi MCU per pilotare il rele' e aggiornare l'OLED.
//
// Servizi Bridge esposti dall'MCU:
//   - rele_accendi(parola) : attiva il rele' (D8, active-low) e aggiorna l'OLED
//   - rele_spegni(parola)  : disattiva il rele' e aggiorna l'OLED
//   - stato()              : ritorna "on"/"off" (stato corrente del rele')
//
// HARDWARE:
//   - Rele' su D8 (PB4), logica ATTIVA-BASSA: LOW = attivo, HIGH = disattivo.
//   - OLED SSD1306 128x64 su I2C 0x3C (SDA=D20, SCL=D21).
//
// NOTA API Bridge: le callback rele_accendi/rele_spegni toccano l'hardware
// (digitalWrite + OLED su I2C), quindi sono registrate con Bridge.provide_safe(),
// che le esegue nel contesto del loop() e non nel thread RPC ad alta priorita'.
// "stato" non tocca hardware ma resta su provide_safe per uniformita' e per
// leggere in sicurezza la variabile condivisa.
//
// LIBRERIE: Arduino_RouterBridge, Adafruit SSD1306, Adafruit GFX Library
// ============================================================

#include <Arduino_RouterBridge.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define RELE_PIN  8      // D8 - PB4, logica attiva-bassa
#define OLED_ADDR 0x3C
#define OLED_W    128
#define OLED_H    64
#define OLED_RST  -1

Adafruit_SSD1306 oled(OLED_W, OLED_H, &Wire, OLED_RST);

bool rele_stato = false;
String ultima_parola = "---";

void mostraOLED(String parola, bool stato) {
  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setTextColor(SSD1306_WHITE);
  oled.setCursor(0, 0);
  oled.println("-- Assistente vocale --");
  oled.setCursor(0, 20);
  oled.println("Parola: " + parola);
  oled.setCursor(0, 40);
  oled.println(stato ? "Rele: ACCESO" : "Rele: SPENTO");
  oled.display();
}

// Callback: "accendi" -> attiva il rele' (active-low = LOW) e aggiorna l'OLED.
void rele_accendi(BridgeContext& ctx) {
  String parola = ctx.getArg(0);
  digitalWrite(RELE_PIN, LOW);   // attiva
  rele_stato = true;
  ultima_parola = parola;
  mostraOLED(parola, true);
  ctx.success();
}

// Callback: "spegni" -> disattiva il rele' (active-low = HIGH) e aggiorna l'OLED.
void rele_spegni(BridgeContext& ctx) {
  String parola = ctx.getArg(0);
  digitalWrite(RELE_PIN, HIGH);  // disattiva
  rele_stato = false;
  ultima_parola = parola;
  mostraOLED(parola, false);
  ctx.success();
}

// Callback: ritorna lo stato corrente del rele' ("on"/"off").
void stato(BridgeContext& ctx) {
  ctx.success(rele_stato ? "on" : "off");
}

void setup() {
  pinMode(RELE_PIN, OUTPUT);
  digitalWrite(RELE_PIN, HIGH);  // fail-safe: rele' spento all'avvio

  Wire.begin();
  oled.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
  mostraOLED("in ascolto", false);

  Bridge.begin();
  // Le callback toccano hardware (rele'/OLED su I2C): provide_safe.
  Bridge.provide_safe("rele_accendi", rele_accendi);
  Bridge.provide_safe("rele_spegni", rele_spegni);
  Bridge.provide_safe("stato", stato);
}

void loop() {
  Bridge.process();
}
