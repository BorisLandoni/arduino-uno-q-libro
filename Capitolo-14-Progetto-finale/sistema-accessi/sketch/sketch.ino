/*
 * Capitolo 14 - Progetto finale: sistema di controllo accessi integrato
 * Sketch MCU (STM32U585) per Arduino UNO Q
 *
 * E' lo sketch piu' articolato del libro: coordina sei periferiche hardware su
 * tre bus fisici e tre servizi Bridge. Tutto cio' che richiede tempistiche
 * real-time (interrupt PIR, polling RFID, lettura BME280 temporizzata) sta qui,
 * sull'MCU; la logica (verifica UID su SQLite, visione, dashboard, MQTT) sta
 * sul lato Linux (python/main.py).
 *
 * Servizi Bridge:
 *   MCU -> Linux (Bridge.call / notify):
 *     movimento_rilevato()             - il PIR ha rilevato movimento
 *     verifica_uid(uid)                - UID letto dalla tessera, da verificare
 *     dati_ambiente(temp, umid, press) - lettura BME280 ogni 30 s
 *   Linux -> MCU (Bridge.provide):
 *     risposta_accesso(nome, ok)       - esito verifica: apre/nega la porta
 *     scrivi_oled(riga1, riga2)        - scrive due righe sull'OLED
 *     imposta_neopixel(stato)          - colore/animazione dell'anello
 *
 * Cablaggio (vedi box "Schema di collegamento" del capitolo):
 *   BME280 + OLED SSD1306 : I2C, D20 (SDA), D21 (SCL); addr 0x76 e 0x3C
 *   NeoPixel WS2812 (12)  : D6 (PB1), dati 3,3 V, alimentazione 5 V
 *   Rele                  : D8 (PB4), attivo-basso (HIGH = porta chiusa, fail-safe)
 *   PIR                   : D2 (PB3), interrupt RISING, debounce 5 s
 *   RFID RC522 (SPI)      : SS=D10, RST=D9, MOSI=D11, MISO=D12, SCK=D13, VCC 3,3 V
 */

#include <Arduino_RouterBridge.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_GFX.h>
#include <Adafruit_NeoPixel.h>
#include <MFRC522.h>
#include <Adafruit_BME280.h>
#include <Wire.h>
#include <SPI.h>

// OLED SSD1306 su I2C (D20/D21), indirizzo 0x3C
Adafruit_SSD1306 oled(128, 64, &Wire, -1);

// NeoPixel WS2812 - D6 (PB1)
#define NEO_PIN 6
#define NEO_NUM 12
Adafruit_NeoPixel ring(NEO_NUM, NEO_PIN, NEO_GRB + NEO_KHZ800);

// Rele - D8 (PB4), logica attiva-bassa
#define RELE_PIN 8

// PIR - D2 (PB3), interrupt RISING
#define PIR_PIN 2
volatile bool movimentoFlag = false;
unsigned long ultimoMovimento = 0;
#define DEBOUNCE_PIR 5000

// RFID RC522 - SPI: SS=D10, RST=D9
MFRC522 rfid(10, 9);

// BME280 - I2C addr 0x76, modalita' MODE_FORCED (lettura on-demand)
Adafruit_BME280 bme;
unsigned long ultimaBME = 0;
#define INTERVALLO_BME 30000

// Prototipi
void mostraOled(String r1, String r2);
void impostaRing(uint8_t r, uint8_t g, uint8_t b);
void pulsazione();

// -- ISR PIR: alza il flag, con debounce ---------------------------------
void ISR_PIR() {
  if (millis() - ultimoMovimento > DEBOUNCE_PIR) {
    movimentoFlag = true;
    ultimoMovimento = millis();
  }
}

// -- Servizio Bridge: risposta verifica RFID (Linux -> MCU) --------------
// Argomenti tipizzati posizionali: Python chiama
//   Bridge.call('risposta_accesso', nome, ok)  con ok 1/0.
void risposta_accesso(String nome, int ok) {
  if (ok) {
    digitalWrite(RELE_PIN, LOW);   // rele attivo -> porta aperta
    mostraOled("BENVENUTO", nome);
    impostaRing(0, 180, 0);        // verde
    delay(3000);
    digitalWrite(RELE_PIN, HIGH);  // porta chiusa (fail-safe)
    mostraOled("Sistema", "Pronto");
    impostaRing(50, 0, 100);       // viola standby
  } else {
    mostraOled("Accesso", "NEGATO");
    impostaRing(200, 0, 0);        // rosso
    delay(2000);
    mostraOled("Sistema", "Pronto");
    impostaRing(50, 0, 100);
  }
}

// -- Servizio Bridge: aggiorna OLED (Linux -> MCU) -----------------------
void srv_scrivi_oled(String riga1, String riga2) {
  mostraOled(riga1, riga2);
}

// -- Servizio Bridge: imposta NeoPixel (Linux -> MCU) --------------------
void srv_neopixel(String stato) {
  if (stato == "pronto")      impostaRing(50, 0, 100);   // viola
  else if (stato == "attesa") impostaRing(180, 130, 0);  // giallo
  else if (stato == "ok")     impostaRing(0, 180, 0);    // verde
  else if (stato == "ko")     impostaRing(200, 0, 0);    // rosso
  else if (stato == "scan")   pulsazione();
}

void setup() {
  Bridge.begin();

  // Rele fail-safe: parte chiuso
  pinMode(RELE_PIN, OUTPUT);
  digitalWrite(RELE_PIN, HIGH);

  // PIR interrupt
  pinMode(PIR_PIN, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIR_PIN), ISR_PIR, RISING);

  // OLED
  Wire.begin();
  oled.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  oled.clearDisplay();
  oled.display();

  // NeoPixel
  ring.begin();
  ring.setBrightness(80);
  ring.clear();
  ring.show();

  // BME280 in MODE_FORCED: si legge on-demand ogni 30 s, minimo consumo
  bme.begin(0x76);
  bme.setSampling(Adafruit_BME280::MODE_FORCED,
                  Adafruit_BME280::SAMPLING_X1,   // temperatura
                  Adafruit_BME280::SAMPLING_X1,   // pressione
                  Adafruit_BME280::SAMPLING_X1);  // umidita'

  // RFID
  SPI.begin();
  rfid.PCD_Init();

  // Servizi Bridge forniti dall'MCU (Linux -> MCU)
  Bridge.provide("risposta_accesso", risposta_accesso);
  Bridge.provide("scrivi_oled", srv_scrivi_oled);
  Bridge.provide("imposta_neopixel", srv_neopixel);

  mostraOled("Sistema", "Avvio...");
  impostaRing(50, 0, 100);  // viola standby
}

void loop() {
  // 1. Notifica movimento a Linux (one-way: attiva la webcam su Linux)
  if (movimentoFlag) {
    movimentoFlag = false;
    Bridge.notify("movimento_rilevato");  // MCU -> Linux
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
    Bridge.notify("verifica_uid", uid);  // MCU -> Linux (risponde via risposta_accesso)
  }

  // 3. BME280 ogni 30 secondi (MODE_FORCED: forza una conversione singola)
  if (millis() - ultimaBME > INTERVALLO_BME) {
    ultimaBME = millis();
    bme.takeForcedMeasurement();
    float t = bme.readTemperature();
    float u = bme.readHumidity();
    float p = bme.readPressure() / 100.0F;  // Pa -> hPa
    Bridge.notify("dati_ambiente", t, u, p);  // MCU -> Linux
  }

  delay(100);
}

// -- Helper hardware -----------------------------------------------------
void mostraOled(String r1, String r2) {
  oled.clearDisplay();
  oled.setTextColor(WHITE);
  oled.setTextSize(2);
  oled.setCursor(0, 8);
  oled.println(r1.substring(0, 10));
  oled.setCursor(0, 38);
  oled.println(r2.substring(0, 10));
  oled.display();
}

void impostaRing(uint8_t r, uint8_t g, uint8_t b) {
  for (int i = 0; i < NEO_NUM; i++)
    ring.setPixelColor(i, ring.Color(r, g, b));
  ring.show();
}

void pulsazione() {
  for (int b = 20; b <= 100; b += 20) {
    ring.setBrightness(b);
    ring.show();
    delay(60);
  }
}
