// ============================================================
// Sketch MCU (STM32U585) — Colori base su LED3
// Capitolo 2 — "I quattro LED RGB in dettaglio"
//
// Cicla tra i colori di base del LED RGB LED3 sfruttando la logica
// ACTIVE-LOW: LOW = canale acceso, HIGH = canale spento.
//
//   rosso  = R acceso
//   verde  = G acceso
//   blu    = B acceso
//   giallo = R + G accesi
//   bianco = R + G + B accesi
//
// Le costanti LED3_R/_G/_B (= PH10/PH11/PH12) sono gia' definite nel
// board support package di UNO Q. Sono tutte PWM-capable: con
// analogWrite() si possono ottenere sfumature intermedie (sempre
// active-low: analogWrite(LED3_R, 0) = max luminosita').
//
// LIBRERIE: nessuna (solo core Arduino UNO Q)
// ============================================================

void accendi_rosso()  { digitalWrite(LED3_R, LOW);  digitalWrite(LED3_G, HIGH); digitalWrite(LED3_B, HIGH); }
void accendi_verde()  { digitalWrite(LED3_R, HIGH); digitalWrite(LED3_G, LOW);  digitalWrite(LED3_B, HIGH); }
void accendi_blu()    { digitalWrite(LED3_R, HIGH); digitalWrite(LED3_G, HIGH); digitalWrite(LED3_B, LOW);  }
void accendi_giallo() { digitalWrite(LED3_R, LOW);  digitalWrite(LED3_G, LOW);  digitalWrite(LED3_B, HIGH); }
void accendi_bianco() { digitalWrite(LED3_R, LOW);  digitalWrite(LED3_G, LOW);  digitalWrite(LED3_B, LOW);  }
void spegni_tutti()   { digitalWrite(LED3_R, HIGH); digitalWrite(LED3_G, HIGH); digitalWrite(LED3_B, HIGH); }

void setup() {
  pinMode(LED3_R, OUTPUT);
  pinMode(LED3_G, OUTPUT);
  pinMode(LED3_B, OUTPUT);
  spegni_tutti();
}

void loop() {
  accendi_rosso();  delay(700);
  accendi_verde();  delay(700);
  accendi_blu();    delay(700);
  accendi_giallo(); delay(700);
  accendi_bianco(); delay(700);
  spegni_tutti();   delay(400);
}
