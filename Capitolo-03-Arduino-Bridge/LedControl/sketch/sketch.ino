// L'MCU espone la funzione 'set_led' che Linux può chiamare
#include <Arduino_RouterBridge.h>

// LED RGB 3 (controllato dall'MCU): logica attiva-bassa
// LED3_R, LED3_G e LED3_B sono già definiti dal core (PH10, PH11, PH12)

void set_led(int r, int g, int b) {
  digitalWrite(LED3_R, r > 0 ? LOW : HIGH);
  digitalWrite(LED3_G, g > 0 ? LOW : HIGH);
  digitalWrite(LED3_B, b > 0 ? LOW : HIGH);
}

void setup() {
  pinMode(LED3_R, OUTPUT);
  pinMode(LED3_G, OUTPUT);
  pinMode(LED3_B, OUTPUT);
  Bridge.begin();
  Bridge.provide_safe("set_led", set_led);
}

void loop() {
  delay(100); // l'MCU resta in attesa di comandi
}
