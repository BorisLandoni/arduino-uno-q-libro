#include <Arduino_RouterBridge.h>
#include <SPI.h>
#include <MFRC522.h>
#include <U8g2lib.h>

#define RST_PIN  9
#define SS_PIN   10
#define RELE_PIN 8

MFRC522 rfid(SS_PIN, RST_PIN);

// OLED SSD1306 128x64 su I2C (indirizzo predefinito 0x3C)
U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE);

// Variabile risultato: 1=accesso ok, 0=negato, -1=attesa
volatile int risultato = -1;

// Bridge.provide: Linux risponde alla verifica UID
void risposta_accesso(int esito) {
  risultato = esito;
}

void setup() {
  Bridge.begin();
  Bridge.provide("risposta_accesso", risposta_accesso);

  SPI.begin();
  rfid.PCD_Init();

  oled.begin();
  oled.setFont(u8g2_font_6x10_tf);
  mostraOLED("RFID PRONTO", "Avvicina tessera");

  pinMode(RELE_PIN, OUTPUT);
  digitalWrite(RELE_PIN, LOW);  // Rele spento (modulo attivo alto)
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
  Bridge.notify("verifica_uid", uid);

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
  oled.clearBuffer();
  oled.setCursor(0, 12);   // y = linea di base del testo
  oled.print(linea1);
  oled.setCursor(0, 32);
  oled.print(linea2);
  oled.sendBuffer();
}

void attivaRele() {
  digitalWrite(RELE_PIN, HIGH); // Rele ON (modulo attivo alto)
  delay(3000);                  // Apri per 3 secondi
  digitalWrite(RELE_PIN, LOW);  // Rele OFF
  mostraOLED("RFID PRONTO", "Avvicina tessera");
}
