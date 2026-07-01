// ============================================================
// Sketch MCU (STM32U585) — Guardiano Visivo
// Capitolo 12 — Computer Vision con webcam
//
// Sistema di sorveglianza: Linux rileva le persone con YOLOv5n e notifica
// l'MCU via Bridge. L'MCU attiva il rele' su D8 per 3 secondi (logica
// attiva-bassa) e aggiorna il display OLED SSD1306 (I2C 0x3C) con l'oggetto
// rilevato, la confidenza e il contatore degli eventi.
//
// FIX (vedi cap12_code.md): la callback presenza_rilevata NON deve bloccarsi
// con delay(3000). Un delay lungo dentro una funzione Bridge blocca l'RPC e
// puo' far accodare/timeout-are le chiamate successive. Qui l'attivazione del
// rele' e' NON BLOCCANTE: si salva t_on = millis() e lo spegnimento avviene
// nel loop() dopo 3 s. La callback tocca l'hardware (digitalWrite/OLED/Serial),
// quindi va registrata con Bridge.provide_safe(), che la esegue nel contesto
// del loop().
//
// LIBRERIE: Arduino_RouterBridge, Adafruit SSD1306, Adafruit GFX Library
// ============================================================

#include <Arduino_RouterBridge.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define OLED_W   128
#define OLED_H   64
#define OLED_RST -1
#define OLED_ADDR 0x3C
#define PIN_RELE 8       // D8, logica attiva-bassa

Adafruit_SSD1306 oled(OLED_W, OLED_H, &Wire, OLED_RST);

String ultimoOggetto = "-";
int ultimaConf = 0;
int contatore = 0;

// Stato non bloccante del rele'
const unsigned long DURATA_RELE = 3000;  // 3 s
bool releAttivo = false;
unsigned long tOnRele = 0;

// Flag per aggiornare l'OLED dal loop(): la callback si limita a impostare i
// dati, il disegno effettivo (piu' lento) avviene nel loop().
volatile bool oledDaAggiornare = false;

void aggiornaOled() {
  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setTextColor(WHITE);
  oled.setCursor(0, 0);
  oled.println("GUARDIANO VISIVO");
  oled.drawLine(0, 10, 127, 10, WHITE);
  oled.setCursor(0, 14);
  oled.print("Rilev: ");
  oled.println(ultimoOggetto);
  oled.setCursor(0, 24);
  oled.print("Conf: ");
  oled.print(ultimaConf);
  oled.println("%");
  oled.setCursor(0, 34);
  oled.print("Tot: ");
  oled.print(contatore);
  oled.println(" eventi");
  oled.display();
}

// Callback Bridge: aggiorna solo lo stato e AVVIA il rele' (non blocca).
void presenza_rilevata(String oggetto, int confidenza) {
  contatore++;
  ultimoOggetto = oggetto;
  ultimaConf = confidenza;

  Serial.print("Rilevato: ");
  Serial.print(oggetto);
  Serial.print(" (");
  Serial.print(confidenza);
  Serial.println("%)");

  // Attiva il rele' in modo NON bloccante (attiva-bassa): lo spegnimento
  // avviene nel loop() dopo DURATA_RELE.
  digitalWrite(PIN_RELE, LOW);
  releAttivo = true;
  tOnRele = millis();

  oledDaAggiornare = true;
}

void setup() {
  Serial.begin(115200);

  pinMode(PIN_RELE, OUTPUT);
  digitalWrite(PIN_RELE, HIGH);  // fail-safe: rele' OFF all'avvio

  Wire.begin();
  oled.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
  oled.clearDisplay();
  oled.setTextColor(WHITE);
  oled.setCursor(0, 0);
  oled.println("GUARDIANO VISIVO");
  oled.println("In attesa...");
  oled.display();

  Bridge.begin();
  // provide_safe: la callback tocca l'hardware (rele'/OLED/Serial).
  Bridge.provide_safe("presenza_rilevata", presenza_rilevata);
  Serial.println("MCU pronto");
}

void loop() {
  // Spegnimento non bloccante del rele' dopo 3 s
  if (releAttivo && (millis() - tOnRele >= DURATA_RELE)) {
    digitalWrite(PIN_RELE, HIGH);  // rele' OFF (attiva-bassa)
    releAttivo = false;
  }

  // Aggiornamento OLED fuori dalla callback RPC
  if (oledDaAggiornare) {
    oledDaAggiornare = false;
    aggiornaOled();
  }

  delay(20);
}
