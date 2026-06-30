#include <Arduino_RouterBridge.h>
#include <Wire.h>
#include <Adafruit_BME280.h>
#include <Adafruit_Sensor.h>

Adafruit_BME280 bme;

const int PIN_RELE = 8;        // D8 (PB4), logica attiva-bassa
const int PIN_PIR  = 2;        // D2 (PB3), ingresso PIR con interrupt
const long INTERVALLO = 30000; // lettura BME280 ogni 30 secondi

unsigned long ultimaLettura = 0;
bool releAcceso = false;

volatile bool pirTriggered = false;
unsigned long ultimoPIR = 0;

// Riceve ON(1) / OFF(0) da Python -> Home Assistant
void imposta_rele(int stato) {
  releAcceso = (stato == 1);
  digitalWrite(PIN_RELE, releAcceso ? LOW : HIGH); // LOW attiva il rele
}

// ISR per il PIR (fuori da setup e loop)
void isrPIR() {
  if (millis() - ultimoPIR > 5000) { // debounce 5 s
    pirTriggered = true;
    ultimoPIR = millis();
  }
}

void setup() {
  Bridge.begin();
  Wire.begin();

  if (!bme.begin(0x76)) bme.begin(0x77);
  bme.setSampling(Adafruit_BME280::MODE_FORCED,
                  Adafruit_BME280::SAMPLING_X1,
                  Adafruit_BME280::SAMPLING_X1,
                  Adafruit_BME280::SAMPLING_X1,
                  Adafruit_BME280::FILTER_OFF);

  pinMode(PIN_RELE, OUTPUT);
  digitalWrite(PIN_RELE, HIGH); // fail-safe: rele spento all'avvio

  pinMode(PIN_PIR, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_PIR), isrPIR, RISING);

  Bridge.provide("imposta_rele", imposta_rele);
}

void loop() {
  // Lettura periodica BME280
  if (millis() - ultimaLettura >= INTERVALLO) {
    ultimaLettura = millis();
    bme.takeForcedMeasurement();
    float temp = bme.readTemperature();
    float humi = bme.readHumidity();
    float pres = bme.readPressure() / 100.0F;
    Bridge.call("pubblica_sensori", temp, humi, pres);
  }

  // Notifica evento PIR a Python
  if (pirTriggered) {
    pirTriggered = false;
    Bridge.call("movimento_rilevato");
  }

  delay(100);
}
