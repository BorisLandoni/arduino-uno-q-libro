#include <Arduino_RouterBridge.h>
#include <Wire.h>
#include <Adafruit_BME280.h>

Adafruit_BME280 bme;

void setup() {
  Bridge.begin();
  Wire.begin();
  bme.begin(0x76);   // indirizzo I2C BME280
}

void loop() {
  float temp = bme.readTemperature();
  float umid = bme.readHumidity();
  float press = bme.readPressure() / 100.0F;

  Bridge.notify("aggiorna_dati", temp, umid, press);

  delay(5000);
}
