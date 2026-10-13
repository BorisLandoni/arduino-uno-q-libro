# OLED + NeoPixel Demo — Linux comanda l'MCU (Cap. 5)

Primo esempio del capitolo: il **Bridge in senso inverso**. Qui è Linux il
master. Lo script Python decide cosa mostrare sul **display OLED** (SSD1306
128×64, libreria **U8g2**) e quali colori o effetti accendere sull'**anello
NeoPixel WS2812**, chiamando i servizi che l'MCU espone via Bridge. L'MCU è un
esecutore: il suo `loop()` resta in ascolto e risponde alle chiamate.

## Come funziona

- **MCU** (`sketch/sketch.ino`): in `setup()` chiama per primo `Bridge.begin()`,
  inizializza OLED, NeoPixel e BME280 e registra i servizi con
  `Bridge.provide_safe()`, che li esegue nel contesto del `loop()` (usano I2C e
  il bus dei NeoPixel):
  - `oled_mostra(testo)` → stampa il testo sul display (`\n` = a capo, font 6×10);
  - `neo_colore(r, g, b)` → colore uniforme dell'anello (0–255 per canale);
  - `neo_effetto(numero)` → effetto animato (0 = spento, 1 = arcobaleno,
    2 = lampeggio arancione, 3 = rotazione blu);
  - `bme_temperatura`, `bme_umidita`, `bme_pressione` → misure del BME280
    (`NAN` se il sensore manca). Lo sketch è lo stesso della Dashboard
    ambientale, che usa anche questi tre servizi.
- **Linux** (`python/main.py`): i wrapper `mostra_oled()`, `colore_ring()` ed
  `effetto_ring()` incapsulano `Bridge.call()` con i nomi dei servizi. La
  sequenza dimostrativa scorre benvenuto → sistema attivo → arcobaleno →
  rotazione → spegnimento, in un **thread daemon**; `App.run()` è l'ultima
  istruzione e tiene in vita l'App fino allo Stop.

## Componenti e cablaggio

| Periferica | Pin Arduino UNO Q | Note |
|---|---|---|
| OLED SSD1306 (128×64, I2C, 0x3C) | SDA → D20, SCL → D21, VCC → 3,3 V, GND → GND | stesso bus del BME280 |
| BME280 (facoltativo, I2C, 0x76) | SDA → D20, SCL → D21, VCC → 3,3 V, GND → GND | usato dalla Dashboard ambientale |
| Anello NeoPixel WS2812 (12 LED) | DIN → D6 (PB1), VCC → 5 V, GND → GND | luminosità 50/255 (circa 20%) |

OLED e BME280 convivono sullo stesso bus I2C: indirizzi diversi (0x3C e 0x76).

> Librerie MCU (vedi `sketch/sketch.yaml`, tutte con la versione tra
> parentesi): **U8g2**, **Adafruit NeoPixel**, **Adafruit BME280 Library** con
> le dipendenze **Adafruit BusIO** e **Adafruit Unified Sensor**.

## Come eseguire

1. Importare l'App in Arduino App Lab (zip o cartella) e premere **Run**.
2. Sull'OLED scorrono i messaggi della sequenza; l'anello cambia colore ed
   esegue gli effetti. Nella Console, tab **Python**, compaiono
   `Avvio sequenza dimostrativa...` e `Sequenza completata.`

Codice tratto dal Capitolo 5 (sketch MCU + script "sequenza dimostrativa").
Provato su Arduino UNO Q senza periferiche collegate: compila (130.892 byte) e
la sequenza arriva in fondo senza errori.
