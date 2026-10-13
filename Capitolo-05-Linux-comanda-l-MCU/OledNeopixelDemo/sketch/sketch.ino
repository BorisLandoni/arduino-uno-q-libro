#include <Arduino_RouterBridge.h>
#include <U8g2lib.h>
#include <Adafruit_NeoPixel.h>
#include <Adafruit_BME280.h>
#include <Wire.h>

#define NEOPIX_PIN 6   // D6 -> PB1
#define NEOPIX_N 12    // 12 LED nell'anello

U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE);
Adafruit_NeoPixel strip(NEOPIX_N, NEOPIX_PIN, NEO_GRB + NEO_KHZ800);
Adafruit_BME280 bme;
bool bmeOk = false;   // diventa true se il BME280 risponde

// --- Funzione: mostra testo sul display OLED (\n = a capo) ---
void oledMostra(String testo) {
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x10_tf);
  int y = 12;                       // linea di base della prima riga
  int inizio = 0;
  while (inizio <= (int)testo.length()) {
    int fine = testo.indexOf('\n', inizio);
    if (fine < 0) fine = testo.length();
    oled.drawStr(0, y, testo.substring(inizio, fine).c_str());
    y += 12;                        // riga successiva
    inizio = fine + 1;
  }
  oled.sendBuffer();
}

// --- Funzione: imposta colore uniforme (R, G, B: 0-255) ---
void neoColore(int r, int g, int b) {
  for (int i = 0; i < NEOPIX_N; i++) {
    strip.setPixelColor(i, strip.Color(r, g, b));
  }
  strip.show();
}

// --- Funzione: effetto animato
// (0=off, 1=arcobaleno, 2=lampeggio, 3=rotazione) ---
void neoEffetto(int effetto) {
  switch (effetto) {
    case 0:
      neoColore(0, 0, 0);
      break;
    case 1: {
      // Arcobaleno statico: ogni LED un passo dello spettro
      for (int i = 0; i < NEOPIX_N; i++) {
        uint16_t hue = (uint16_t)(i * 65536L / NEOPIX_N);
        strip.setPixelColor(i, strip.gamma32(strip.ColorHSV(hue)));
      }
      strip.show();
      break;
    }
    case 2:
      // Lampeggio arancione per 5 cicli
      for (int k = 0; k < 5; k++) {
        neoColore(255, 80, 0);
        delay(200);
        neoColore(0, 0, 0);
        delay(200);
      }
      break;
    case 3:
      // Rotazione: un LED blu scorre sull'anello
      for (int j = 0; j < NEOPIX_N * 3; j++) {
        strip.clear();
        strip.setPixelColor(j % NEOPIX_N, strip.Color(0, 0, 200));
        strip.show();
        delay(80);
      }
      break;
  }
}

// --- Funzioni: misure del BME280 (NAN se il sensore manca) ---
float bmeTemperatura() {
  if (!bmeOk || !bme.takeForcedMeasurement()) return NAN;
  return bme.readTemperature();         // gradi C
}

float bmeUmidita() {
  if (!bmeOk || !bme.takeForcedMeasurement()) return NAN;
  return bme.readHumidity();            // %
}

float bmePressione() {
  if (!bmeOk || !bme.takeForcedMeasurement()) return NAN;
  return bme.readPressure() / 100.0F;   // hPa
}

void setup() {
  Bridge.begin();   // per primo: apre il canale con Linux

  // Inizializza il display OLED (indirizzo I2C 0x3C)
  oled.begin();
  oledMostra("In attesa...");

  // Inizializza l'anello NeoPixel
  strip.begin();
  strip.setBrightness(50);  // ~20% di luminosita
  strip.show();             // tutti i LED spenti

  // Inizializza il BME280 (0x76): una misura a ogni richiesta
  bmeOk = bme.begin(0x76);
  if (bmeOk) {
    bme.setSampling(Adafruit_BME280::MODE_FORCED,
                    Adafruit_BME280::SAMPLING_X1,   // temperatura
                    Adafruit_BME280::SAMPLING_X1,   // pressione
                    Adafruit_BME280::SAMPLING_X1,   // umidita
                    Adafruit_BME280::FILTER_OFF);
  }

  // Espone i servizi al lato Linux (eseguiti nel contesto di loop())
  Bridge.provide_safe("oled_mostra", oledMostra);
  Bridge.provide_safe("neo_colore", neoColore);
  Bridge.provide_safe("neo_effetto", neoEffetto);
  Bridge.provide_safe("bme_temperatura", bmeTemperatura);
  Bridge.provide_safe("bme_umidita", bmeUmidita);
  Bridge.provide_safe("bme_pressione", bmePressione);
}

void loop() {
  // Nessun loop attivo: l'MCU resta in ascolto
  delay(10);
}
