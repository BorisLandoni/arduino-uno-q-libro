// ============================================================
// Sketch MCU (STM32U585) — OLED + NeoPixel (Bridge inverso)
// Capitolo 5 — Dashboard ambientale con indicatori luminosi
//
// Lo sketch e' identico a quello dell'esempio dimostrativo: l'MCU
// e' un esecutore puro che espone tre servizi al lato Linux via
// Bridge e li esegue su richiesta:
//   oled_mostra(testo)   -> stampa testo sul display OLED SSD1306
//   neo_colore(r, g, b)  -> colore uniforme dell'anello NeoPixel
//   neo_effetto(numero)  -> effetto animato (0=off, 1=arcobaleno,
//                            2=lampeggio, 3=rotazione)
//
// HARDWARE:
//   OLED SSD1306  128x64 I2C 0x3C  -> D20 (SDA) / D21 (SCL), 3.3V
//   Anello NeoPixel WS2812  12 LED -> D6 (PB1), 5V (JANALOG)
//
// LIBRERIE: Arduino_RouterBridge, Adafruit SSD1306,
//           Adafruit GFX Library, Adafruit NeoPixel
// ============================================================

#include <Arduino_RouterBridge.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_GFX.h>
#include <Adafruit_NeoPixel.h>
#include <Wire.h>

#define OLED_W 128
#define OLED_H 64
#define NEOPIX_PIN 6   // D6 -> PB1
#define NEOPIX_N 12    // 12 LED nell'anello

Adafruit_SSD1306 display(OLED_W, OLED_H, &Wire, -1);
Adafruit_NeoPixel strip(NEOPIX_N, NEOPIX_PIN, NEO_GRB + NEO_KHZ800);

// --- Funzione: mostra testo sul display OLED ---
void oledMostra(String testo) {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.println(testo);
  display.display();
}

// --- Funzione: imposta colore uniforme (R, G, B: 0-255) ---
void neoColore(int r, int g, int b) {
  for (int i = 0; i < NEOPIX_N; i++) {
    strip.setPixelColor(i, strip.Color(r, g, b));
  }
  strip.show();
}

// --- Funzione: effetto animato (0=off, 1=arcobaleno,
//     2=lampeggio, 3=rotazione) ---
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

void setup() {
  Bridge.begin();  // prima di ogni inizializzazione hardware

  // Inizializza il display OLED (indirizzo I2C 0x3C)
  if (!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    // Indirizzo non trovato: verificare il cablaggio
    while (1) delay(10);
  }
  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);
  display.setTextSize(1);
  display.setCursor(0, 0);
  display.println("In attesa...");
  display.display();

  // Inizializza l'anello NeoPixel
  strip.begin();
  strip.setBrightness(50);  // ~20% di luminosita
  strip.show();             // tutti i LED spenti

  // Espone i tre servizi al lato Linux via Bridge
  Bridge.provide("oled_mostra", oledMostra);
  Bridge.provide("neo_colore", neoColore);
  Bridge.provide("neo_effetto", neoEffetto);
}

void loop() {
  // Nessun loop attivo: l'MCU resta in ascolto via Bridge
  delay(10);
}
