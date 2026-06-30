/*
 * Capitolo 8 - Controllo accessi RFID (progetto completo con dashboard web)
 * Sketch MCU (STM32U585) per Arduino UNO Q
 *
 * Identico alla versione base: legge l'UID via MFRC522 (SPI), lo invia a Linux
 * con Bridge.call("verifica_uid", uid) e attende la risposta su
 * Bridge.provide("risposta_accesso", ...). In base all'esito attiva il rele e
 * aggiorna l'OLED. La differenza e' tutta lato Python (dashboard Flask).
 *
 * Cablaggio MFRC522 (SPI, header JDIGITAL, alimentazione 3,3 V):
 *   SDA (SS) -> D10 (PB9)
 *   SCK      -> D13 (PB13)
 *   MOSI     -> D11 (PB15)
 *   MISO     -> D12 (PB14)
 *   RST      -> D9  (PB8)
 *   3.3V     -> 3.3V
 *   GND      -> GND
 *   IRQ      -> non collegato (si usa il polling nel loop)
 * Rele su D8 (logica attiva-bassa). OLED SSD1306 su I2C (D20=SDA, D21=SCL).
 */

#include <Arduino_RouterBridge.h>
#include <SPI.h>
#include <MFRC522.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define RST_PIN 9
#define SS_PIN 10
#define RELE_PIN 8
#define OLED_ADDR 0x3C

MFRC522 rfid(SS_PIN, RST_PIN);
Adafruit_SSD1306 display(128, 64, &Wire);

// Variabile risultato: 1=accesso ok, 0=negato, -1=attesa
// volatile perche' modificata dal callback Bridge.provide() (contesto separato).
volatile int risultato = -1;

// Prototipi
void mostraOLED(String linea1, String linea2);
void attivaRele();

// Bridge.provide: Linux risponde alla verifica UID
void risposta_accesso(int esito) {
  risultato = esito;
}

void setup() {
  Bridge.begin();
  Bridge.provide("risposta_accesso", risposta_accesso);

  SPI.begin();
  rfid.PCD_Init();

  Wire.begin();
  display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
  display.clearDisplay();
  display.setTextColor(WHITE);
  mostraOLED("RFID PRONTO", "Avvicina tessera");

  pinMode(RELE_PIN, OUTPUT);
  digitalWrite(RELE_PIN, HIGH); // Rele spento (logica attiva-bassa)
}

void loop() {
  // Nessun tag presente: attendi
  if (!rfid.PICC_IsNewCardPresent() || !rfid.PICC_ReadCardSerial()) {
    delay(100);
    return;
  }

  // Costruisci stringa UID (es. "A3:4F:1C:B2")
  String uid = "";
  for (byte i = 0; i < rfid.uid.size; i++) {
    if (i > 0) uid += ":";
    if (rfid.uid.uidByte[i] < 0x10) uid += "0";
    uid += String(rfid.uid.uidByte[i], HEX);
  }
  uid.toUpperCase();
  rfid.PICC_HaltA();

  // Mostra UID in attesa di risposta
  mostraOLED("TAG LETTO", uid);

  // Invia UID al lato Linux tramite Bridge
  risultato = -1;
  Bridge.call("verifica_uid", uid);

  // Attendi risposta per max 3 secondi
  unsigned long t0 = millis();
  while (risultato == -1 && millis() - t0 < 3000) delay(50);

  if (risultato == 1) {
    mostraOLED("ACCESSO OK", uid);
    attivaRele();
  } else {
    mostraOLED("ACCESSO NEGATO", uid);
    delay(2000);
    mostraOLED("RFID PRONTO", "Avvicina tessera");
  }
}

void mostraOLED(String linea1, String linea2) {
  display.clearDisplay();
  display.setTextSize(1);
  display.setCursor(0, 0);
  display.println(linea1);
  display.setTextSize(1);
  display.setCursor(0, 20);
  display.println(linea2);
  display.display();
}

void attivaRele() {
  digitalWrite(RELE_PIN, LOW);  // Rele ON (logica attiva-bassa)
  delay(3000);                  // Apri per 3 secondi
  digitalWrite(RELE_PIN, HIGH); // Rele OFF
  mostraOLED("RFID PRONTO", "Avvicina tessera");
}
