// ============================================================
// Sketch MCU (STM32U585) — Guardiano Visivo
// Capitolo 12 — Computer Vision con webcam
//
// Il lato Linux (Brick Video Object Detection) riconosce le persone e
// notifica l'MCU via Bridge. L'MCU eccita il rele' su D8 per 3 secondi
// (modulo rele' attivo alto: HIGH = eccitato) e aggiorna il display OLED
// SSD1306 (I2C 0x3C) con l'oggetto, la confidenza e il contatore.
//
// La callback presenza_rilevata non usa delay(): accende il rele' e salva
// l'istante; lo spegnimento avviene nel loop() dopo 3 s. Tocca l'hardware,
// quindi e' registrata con Bridge.provide_safe(), che la esegue nel
// contesto del loop().
//
// LIBRERIE: U8g2 per il display OLED (Adafruit SSD1306 non compila con il
// core arduino:zephyr); Arduino_RouterBridge fa parte della piattaforma.
// ============================================================

#include <Arduino_RouterBridge.h>
#include <U8g2lib.h>

#define PIN_RELE 8

U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE);

String ultimoOggetto = "-";
int ultimaConf = 0;
int contatore = 0;

// Attivazione non bloccante del rele'
bool releAttivo = false;
unsigned long tAccensione = 0;
const unsigned long DURATA_RELE = 3000;  // 3 s

void aggiornaOled() {
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x10_tf);
  oled.drawStr(0, 8, "GUARDIANO VISIVO");
  oled.drawLine(0, 10, 127, 10);
  oled.setCursor(0, 26); oled.print("Rilev: "); oled.print(ultimoOggetto);
  oled.setCursor(0, 40); oled.print("Conf: ");  oled.print(ultimaConf); oled.print("%");
  oled.setCursor(0, 54); oled.print("Tot: ");   oled.print(contatore);  oled.print(" eventi");
  oled.sendBuffer();
}

void presenza_rilevata(String oggetto, int confidenza) {
  contatore++;
  ultimoOggetto = oggetto;
  ultimaConf = confidenza;
  Serial.print("Rilevato: "); Serial.print(oggetto);
  Serial.print(" ("); Serial.print(confidenza); Serial.println("%)");
  // Attiva il rele' (logica attiva-alta) in modo non bloccante
  digitalWrite(PIN_RELE, HIGH);
  releAttivo = true;
  tAccensione = millis();
  aggiornaOled();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  digitalWrite(PIN_RELE, LOW);   // fail-safe: rele' OFF
  oled.begin();
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x10_tf);
  oled.drawStr(0, 8, "GUARDIANO VISIVO");
  oled.drawStr(0, 26, "In attesa...");
  oled.sendBuffer();
  Bridge.begin();
  Bridge.provide_safe("presenza_rilevata", presenza_rilevata);
  Serial.println("MCU pronto");
}

void loop() {
  // Spegnimento non bloccante del rele' dopo DURATA_RELE
  if (releAttivo && (millis() - tAccensione >= DURATA_RELE)) {
    digitalWrite(PIN_RELE, LOW);   // rele' OFF
    releAttivo = false;
  }
  delay(10);
}
