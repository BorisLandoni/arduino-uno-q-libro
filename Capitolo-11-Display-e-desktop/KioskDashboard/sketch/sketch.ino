// ============================================================
// Sketch MCU (STM32U585) — Dashboard kiosk fullscreen (Capitolo 11)
//
// L'MCU legge il sensore ambientale BME280 via I2C (bus Wire:
// SDA=D20, SCL=D21) e trasmette periodicamente temperatura,
// umidita' e pressione a Linux attraverso il Bridge. Il lato
// Linux (main.py) ospita un server Flask e apre Chromium in
// modalita' kiosk sul monitor HDMI collegato all'hub USB-C.
//
// Lo sketch riprende quello del Capitolo 4: BME280 in modalita'
// FORCED (campionamento su richiesta), che riduce l'auto-
// riscaldamento e quindi l'errore sulla lettura di temperatura.
//
// Servizio Bridge: Bridge.notify("aggiorna_dati", temp, umid, press)
//   -> lato Python: Bridge.provide("aggiorna_dati", aggiorna_dati)
// Usiamo notify() (fire-and-forget): l'MCU non attende risposta,
// il flusso e' a senso unico MCU -> Linux.
//
// Cablaggio I2C (modulo GY-BME280, pull-up gia' a bordo):
//   VCC -> 3.3V   GND -> GND   SDA -> D20 (PB11)   SCL -> D21 (PB10)
// Indirizzo I2C: 0x76 (SDO a GND). Alternativa 0x77 (SDO a VCC).
//
// LIBRERIE: Arduino_RouterBridge, Adafruit BME280 Library,
//           Adafruit Unified Sensor (dipendenza)
// ============================================================

#include <Arduino_RouterBridge.h>
#include <Wire.h>
#include <Adafruit_BME280.h>

Adafruit_BME280 bme;

void setup() {
  Bridge.begin();
  Wire.begin();

  // Inizializza il BME280 (indirizzo I2C 0x76, fallback 0x77)
  if (!bme.begin(0x76)) {
    // Sensore non trovato all'indirizzo di default: prova l'alternativo
    bme.begin(0x77);
  }

  // Modalita' Weather Station: campionamento ridotto, ottimizzato
  // per letture periodiche. Ordine parametri Adafruit_BME280:
  // modo, temperatura, pressione, umidita', filtro.
  bme.setSampling(
    Adafruit_BME280::MODE_FORCED,
    Adafruit_BME280::SAMPLING_X1,   // temperatura
    Adafruit_BME280::SAMPLING_X1,   // pressione
    Adafruit_BME280::SAMPLING_X1,   // umidita'
    Adafruit_BME280::FILTER_OFF
  );
}

void loop() {
  // Avvia una singola misurazione (MODE_FORCED)
  bme.takeForcedMeasurement();

  float temp  = bme.readTemperature();
  float umid  = bme.readHumidity();
  float press = bme.readPressure() / 100.0F;  // hPa

  // Invia i tre valori a Linux via Bridge (a senso unico)
  Bridge.notify("aggiorna_dati", temp, umid, press);

  delay(5000);  // aggiornamento ogni 5 secondi
}
