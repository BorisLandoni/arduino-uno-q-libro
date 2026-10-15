#include <Arduino_RouterBridge.h>
#include <U8g2lib.h>
#include <Adafruit_NeoPixel.h>
#include <MFRC522.h>
#include <Adafruit_BME280.h>
#include <Wire.h>
#include <SPI.h>

// OLED SSD1306 su I2C (D20/D21), indirizzo 0x3C
U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE);

// NeoPixel WS2812 - D6 (PB1)
#define NEO_PIN 6
#define NEO_NUM 12
Adafruit_NeoPixel ring(NEO_NUM, NEO_PIN, NEO_GRB + NEO_KHZ800);

// Rele - D8 (PB4), logica attiva-alta
#define RELE_PIN 8

// PIR - D2 (PB3), interrupt RISING
#define PIR_PIN 2
volatile bool movimentoFlag = false;
unsigned long ultimoMovimento = 0;
#define DEBOUNCE_PIR 5000

// RFID RC522 - SPI: SS=D10, RST=D9
MFRC522 rfid(10, 9);

// BME280 - I2C addr 0x76
Adafruit_BME280 bme;
unsigned long ultimaBME = 0;
#define INTERVALLO_BME 30000

void ISR_PIR() {
  if (millis() - ultimoMovimento > DEBOUNCE_PIR) {
    movimentoFlag = true;
    ultimoMovimento = millis();
  }
}

// Servizio Bridge: risposta verifica RFID (Linux->MCU)
void risposta_accesso(String nome, int ok) {
  if (ok) {
    digitalWrite(RELE_PIN, HIGH);      // porta aperta
    mostraOled("BENVENUTO", nome);
    impostaRing(0, 180, 0);            // verde
    delay(3000);
    digitalWrite(RELE_PIN, LOW);       // porta chiusa (fail-safe)
    mostraOled("Sistema", "Pronto");
    impostaRing(50, 0, 100);          // viola standby
  } else {
    mostraOled("Accesso", "NEGATO");
    impostaRing(200, 0, 0);           // rosso
    delay(2000);
    mostraOled("Sistema", "Pronto");
    impostaRing(50, 0, 100);
  }
}

// Servizio Bridge: aggiorna OLED (Linux->MCU)
void srv_scrivi_oled(String riga1, String riga2) {
  mostraOled(riga1, riga2);
}

// Servizio Bridge: imposta NeoPixel (Linux->MCU)
void srv_neopixel(String stato) {
  if (stato == "pronto")      impostaRing(50, 0, 100);   // viola
  else if (stato == "attesa") impostaRing(180, 130, 0);  // giallo
  else if (stato == "ok")     impostaRing(0, 180, 0);    // verde
  else if (stato == "ko")     impostaRing(200, 0, 0);    // rosso
  else if (stato == "scan")   pulsazione();
}

void setup() {
  Bridge.begin();

  // Rele fail-safe: LOW = porta chiusa
  pinMode(RELE_PIN, OUTPUT);
  digitalWrite(RELE_PIN, LOW);

  // PIR interrupt
  pinMode(PIR_PIN, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIR_PIN), ISR_PIR, RISING);

  // OLED
  oled.begin();   // avvia anche il bus I2C e pulisce lo schermo

  // NeoPixel
  ring.begin(); ring.setBrightness(80);
  ring.clear(); ring.show();

  // BME280
  bme.begin(0x76);

  // RFID
  SPI.begin(); rfid.PCD_Init();

  // Servizi Bridge (Linux->MCU)
  Bridge.provide_safe("risposta_accesso", risposta_accesso);
  Bridge.provide_safe("scrivi_oled", srv_scrivi_oled);
  Bridge.provide_safe("imposta_neopixel", srv_neopixel);

  mostraOled("Sistema", "Avvio...");
}

void loop() {
  // 1. Notifica movimento a Linux
  if (movimentoFlag) {
    movimentoFlag = false;
    Bridge.notify("movimento_rilevato");        // MCU->Linux (asincrona)
  }

  // 2. Lettura RFID
  if (rfid.PICC_IsNewCardPresent() && rfid.PICC_ReadCardSerial()) {
    String uid = "";
    for (byte i = 0; i < rfid.uid.size; i++) {
      if (rfid.uid.uidByte[i] < 0x10) uid += "0";
      uid += String(rfid.uid.uidByte[i], HEX);
    }
    uid.toUpperCase();
    rfid.PICC_HaltA();
    mostraOled("Verifica...", uid.substring(0, 8));
    Bridge.notify("verifica_uid", uid);          // MCU->Linux (asincrona)
  }

  // 3. BME280 ogni 30 secondi
  if (millis() - ultimaBME > INTERVALLO_BME) {
    ultimaBME = millis();
    float t = bme.readTemperature();
    float u = bme.readHumidity();
    float p = bme.readPressure() / 100.0F;
    Bridge.notify("dati_ambiente", t, u, p);     // MCU->Linux (asincrona)
  }

  delay(100);
}

void mostraOled(String r1, String r2) {
  oled.clearBuffer();
  oled.setFont(u8g2_font_10x20_tf);   // caratteri di 10x20 pixel
  // setCursor(x, y): y = linea di base del testo
  oled.setCursor(0, 34); oled.print(r1.substring(0, 10));
  oled.setCursor(0, 59); oled.print(r2.substring(0, 10));
  oled.sendBuffer();
}

void impostaRing(uint8_t r, uint8_t g, uint8_t b) {
  for (int i = 0; i < NEO_NUM; i++)
    ring.setPixelColor(i, ring.Color(r, g, b));
  ring.show();
}

void pulsazione() {
  for (int b = 20; b <= 100; b += 20) {
    ring.setBrightness(b); ring.show(); delay(60);
  }
}
