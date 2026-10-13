#include <Arduino_RouterBridge.h>
#include <Adafruit_BME280.h>

#define RELE_PIN 8        // D8 -> PB4, uscita digitale 3,3 V

// Logica attiva-alta: HIGH = bobina eccitata (ON)
//                     LOW  = bobina a riposo (OFF)
#define RELE_ON  HIGH
#define RELE_OFF LOW

Adafruit_BME280 bme;      // I2C: SDA = D20, SCL = D21
bool sensoreOk = false;   // true se il BME280 risponde
bool statoRele = false;   // false = spento

// Servizi del relè, come nello sketch di ControlloReleWeb
void releAccendi() {
  digitalWrite(RELE_PIN, RELE_ON);
  statoRele = true;
}

void releSpegni() {
  digitalWrite(RELE_PIN, RELE_OFF);
  statoRele = false;
}

int releStato() {
  return statoRele ? 1 : 0;
}

// Servizio: temperatura in gradi C (NAN se manca il sensore)
float misura() {
  if (!sensoreOk) return NAN;
  bme.takeForcedMeasurement();
  return bme.readTemperature();
}

void setup() {
  Bridge.begin();
  pinMode(RELE_PIN, OUTPUT);
  digitalWrite(RELE_PIN, RELE_OFF);   // sicurezza: spento all'avvio
  sensoreOk = bme.begin(0x76);        // indirizzo I2C del BME280
  if (sensoreOk) {
    bme.setSampling(Adafruit_BME280::MODE_FORCED,
                    Adafruit_BME280::SAMPLING_X1,   // temperatura
                    Adafruit_BME280::SAMPLING_X1,   // pressione
                    Adafruit_BME280::SAMPLING_X1,   // umidita
                    Adafruit_BME280::FILTER_OFF);
  }
  Bridge.provide_safe("rele_accendi", releAccendi);
  Bridge.provide_safe("rele_spegni",  releSpegni);
  Bridge.provide("rele_stato",   releStato);
  Bridge.provide_safe("misura",  misura);   // I2C: gira nel loop()
}

void loop() {
  delay(10);   // MCU in attesa: Linux comanda
}
