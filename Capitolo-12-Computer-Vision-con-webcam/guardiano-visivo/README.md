# Guardiano Visivo

Capitolo 12 - Arduino UNO Q. Sistema di sorveglianza: il **Brick
`video_object_detection`** di App Lab riconosce le persone nel flusso della
webcam USB; quando ne trova una con confidenza almeno del 50%, Python notifica
l'MCU via Bridge. Lo sketch eccita il **rele' su D8 per 3 secondi** e aggiorna
il **display OLED** (libreria U8g2) con oggetto, confidenza e contatore degli
eventi.

Gli sketch e gli script di questo capitolo sono app App Lab pronte da importare
(vedi Cap. 2); sono nel repository GitHub del libro.

## Come funziona

- **Linux** (`python/main.py`): `VideoObjectDetection(confidence=0.5)` e
  `on_detect_all(controlla_persone)`. La callback cerca la chiave `"person"`
  nel dizionario dei rilevamenti, prende la confidenza piu' alta e, se sono
  passati almeno 8 s dall'ultimo allarme, chiama
  `Bridge.notify("presenza_rilevata", "person", percentuale)`. Nel tab Python
  della Console compaiono `Guardiano visivo attivo` e, a ogni allarme,
  `[HH:MM:SS] persona rilevata (NN%)`.
- **MCU** (`sketch/sketch.ino`): all'avvio porta D8 a LOW (rele' a riposo) e
  mostra `In attesa...` sull'OLED. `presenza_rilevata(String, int)` e'
  registrata con `Bridge.provide_safe()`: porta D8 a HIGH (modulo rele' **attivo alto**),
  salva `millis()` e aggiorna l'OLED. Il `loop()` riporta D8 a LOW dopo 3 s
  senza usare `delay()` lunghi. Nel Serial Monitor compaiono `MCU pronto` e,
  a ogni allarme, `Rilevato: person (87%)` (`Serial` e' un alias di `Monitor`).

## Componenti e cablaggio

- Arduino UNO Q, hub USB-C del kit e una webcam USB (non fa parte del kit)
- Modulo rele' attivo alto (2846-RELAY1CH): S su D8, VCC 5 V, GND
- Display OLED SSD1306 128×64 I2C (0x3C): SDA su D20, SCL su D21, 3,3 V, GND

## Librerie

- Sketch: `U8g2 (2.36.19)` (Adafruit SSD1306 non compila con il core
  `arduino:zephyr`). Arduino_RouterBridge fa parte della piattaforma.
- Python: nessuna dipendenza; il Brick fornisce
  `arduino.app_bricks.video_objectdetection`.

Senza webcam App Lab non avvia l'app: `No Camera Device Found`.

Codice del Capitolo 12; lo sketch corrisponde al Listato 12.4.
