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

  // Modalita Weather Station: campionamento ridotto,
  // ottimizzato per letture periodiche ogni 10 secondi
  bme.setSampling(
    Adafruit_BME280::MODE_FORCED,
    Adafruit_BME280::SAMPLING_X1,  // temperatura
    Adafruit_BME280::SAMPLING_X1,  // pressione
    Adafruit_BME280::SAMPLING_X1,  // umidita
    Adafruit_BME280::FILTER_OFF
  );
}

void loop() {
  // Avvia una singola misurazione (MODE_FORCED)
  bme.takeForcedMeasurement();

  float temperatura = bme.readTemperature();
  float umidita = bme.readHumidity();
  float pressione = bme.readPressure() / 100.0F;  // hPa

  // Trasmette i tre valori a Linux via Bridge
  Bridge.call("dati_sensore", temperatura, umidita, pressione);

  delay(10000);  // campionamento ogni 10 secondi
}
