// ── sketch.ino ──
// Colori base su LED3 (active-low: LOW = acceso, HIGH = spento)
void accendi_rosso() {
  digitalWrite(LED3_R, LOW);
  digitalWrite(LED3_G, HIGH);
  digitalWrite(LED3_B, HIGH);
}
void accendi_verde() {
  digitalWrite(LED3_R, HIGH);
  digitalWrite(LED3_G, LOW);
  digitalWrite(LED3_B, HIGH);
}
void accendi_blu() {
  digitalWrite(LED3_R, HIGH);
  digitalWrite(LED3_G, HIGH);
  digitalWrite(LED3_B, LOW);
}
void accendi_giallo() {
  digitalWrite(LED3_R, LOW);
  digitalWrite(LED3_G, LOW);
  digitalWrite(LED3_B, HIGH);
}
void accendi_bianco() {
  digitalWrite(LED3_R, LOW);
  digitalWrite(LED3_G, LOW);
  digitalWrite(LED3_B, LOW);
}
void spegni_tutti() {
  digitalWrite(LED3_R, HIGH);
  digitalWrite(LED3_G, HIGH);
  digitalWrite(LED3_B, HIGH);
}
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
