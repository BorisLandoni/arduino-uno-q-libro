// ============================================================
// Sketch MCU (STM32U585) — IoT ambientale (Capitolo 4)
//
// L'MCU legge il sensore ambientale BME280 via I2C (bus Wire:
// SDA=D20, SCL=D21) e trasmette periodicamente temperatura,
// umidita' e pressione a Linux attraverso il Bridge. Nessun
// salvataggio o elaborazione a bordo MCU: la persistenza e la
// dashboard sono compito del lato Linux.
//
// Il BME280 e' usato in modalita' FORCED (campionamento su
// richiesta): riduce l'auto-riscaldamento e quindi l'errore
// sulla lettura di temperatura. Campionamento ogni 10 secondi.
//
// Servizio Bridge: Bridge.call("dati_sensore", temp, umid, press)
//   -> lato Python: Bridge.provide("dati_sensore", dati_sensore)
//
// Cablaggio I2C (modulo GY-BME280, pull-up gia' a bordo):
//   VCC -> 3.3V   GND -> GND   SDA -> D20 (PB11)   SCL -> D21 (PB10)
// Indirizzo I2C: 0x76 (SDO a GND). Alternativa 0x77 (SDO a VCC).
//
// LIBRERIE: Arduino_RouterBridge, Adafruit BME280 Library,
//           Adafruit Unified Sensor (dipendenza)
// ============================================================

#include <Arduino_RouterBridge.h>
#include <Adafruit_BME280.h>
#include <Wire.h>

Adafruit_BME280 bme;

void setup() {
  Bridge.begin();

  // Inizializza il BME280 (indirizzo I2C 0x76)
  if (!bme.begin(0x76)) {
    // Sensore non trovato: controllare il cablaggio
    while (1) delay(10);
  }

  // Modalita' Weather Station: campionamento ridotto,
  // ottimizzato per letture periodiche ogni 10 secondi.
  // Ordine dei parametri Adafruit_BME280: modo, temperatura,
  // pressione, umidita', filtro.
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

  float temperatura = bme.readTemperature();
  float umidita     = bme.readHumidity();
  float pressione   = bme.readPressure() / 100.0F;  // hPa

  // Trasmette i tre valori a Linux via Bridge
  Bridge.call("dati_sensore", temperatura, umidita, pressione);

  delay(10000);  // campionamento ogni 10 secondi
}
