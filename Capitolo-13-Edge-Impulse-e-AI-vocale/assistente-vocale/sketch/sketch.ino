#include <Arduino_RouterBridge.h>
#include <Wire.h>
#include <U8g2lib.h>

#define RELE_PIN 8      // D8 = PB4, logica attiva-alta
// OLED SSD1306 128x64 su I2C (indirizzo predefinito 0x3C)
U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE);

bool rele_stato = false;
String ultima_parola = "---";

void mostraOLED(String parola, bool stato) {
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x10_tf);
  oled.setCursor(0, 10);
  oled.print("Assistente vocale");
  oled.setCursor(0, 30);
  oled.print("Parola: " + parola);
  oled.setCursor(0, 50);
  oled.print(stato ? "Rele: ACCESO" : "Rele: SPENTO");
  oled.sendBuffer();
}

void rele_accendi(String parola) {
  digitalWrite(RELE_PIN, HIGH);  // attiva
  rele_stato = true;
  ultima_parola = parola;
  mostraOLED(parola, true);
}

void rele_spegni(String parola) {
  digitalWrite(RELE_PIN, LOW);   // disattiva
  rele_stato = false;
  ultima_parola = parola;
  mostraOLED(parola, false);
}

String leggi_stato() {
  return rele_stato ? "on" : "off";
}

void setup() {
  pinMode(RELE_PIN, OUTPUT);
  digitalWrite(RELE_PIN, LOW);    // fail-safe: relè spento
  oled.begin();
  mostraOLED("in ascolto", false);

  Bridge.begin();
  Bridge.provide_safe("rele_accendi", rele_accendi);
  Bridge.provide_safe("rele_spegni", rele_spegni);
  Bridge.provide_safe("stato", leggi_stato);
}

void loop() {}
