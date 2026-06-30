# OLED + NeoPixel Demo — Linux comanda l'MCU (Cap. 5)

Primo esempio del capitolo: il **Bridge in senso inverso**. Qui e' Linux il
master. Lo script Python decide cosa mostrare sul **display OLED SSD1306** e
quali colori/effetti accendere sull'**anello NeoPixel WS2812**, chiamando i tre
servizi che l'MCU espone via Bridge. L'MCU e' un esecutore puro: il suo `loop()`
e' vuoto e si limita a rispondere alle chiamate.

## Come funziona

- **MCU** (`sketch/sketch.ino`): in `setup()` chiama `Bridge.begin()`,
  inizializza OLED e NeoPixel e registra tre servizi con `Bridge.provide()`:
  - `oled_mostra(testo)` -> stampa testo sul display
  - `neo_colore(r, g, b)` -> colore uniforme dell'anello
  - `neo_effetto(numero)` -> effetto animato (0=off, 1=arcobaleno, 2=lampeggio, 3=rotazione)
- **Linux** (`python/main.py`): i wrapper `mostra_oled()`, `colore_ring()` ed
  `effetto_ring()` incapsulano `Bridge.call()` con i nomi dei servizi. La
  sequenza dimostrativa scorre benvenuto -> sistema attivo -> arcobaleno ->
  rotazione -> spegnimento.

I nomi dei servizi combaciano tra MCU e Python: `oled_mostra`, `neo_colore`,
`neo_effetto`.

## Fix di revisione applicato

Nel testo del capitolo la sequenza dimostrativa gira a livello di modulo
**prima** di `App.run()`. Ma nel framework App Lab e' `App.run()` ad avviare il
canale Bridge: eseguire `Bridge.call()` prima significa rischiare che i comandi
vadano persi o falliscano (stesso anti-pattern segnalato per il blocco
dashboard). La sequenza e' stata spostata in un **thread daemon** e `App.run()`
e' ora l'unica istruzione bloccante del thread principale (rif. cap5_code.md,
"logica prima di App.run()").

## Componenti e cablaggio

| Periferica | Pin UNO Q | Note |
|---|---|---|
| OLED SSD1306 (128x64, I2C, 0x3C) | SDA -> D20, SCL -> D21, VCC -> 3.3V, GND -> GND | stesso bus del BME280 (0x76) |
| Anello NeoPixel WS2812 (12 LED) | DIN -> D6 (PB1), VCC -> 5V (JANALOG), GND -> GND | luminosita' 50/255 (~20%, <200 mA) |

L'OLED e il BME280 possono coesistere sullo stesso bus I2C: indirizzi diversi
(0x3C vs 0x76), nessun conflitto.

## Come eseguire

1. Installare le librerie MCU (Adafruit SSD1306, Adafruit GFX, Adafruit
   NeoPixel) dal Library Manager di App Lab; sono gia' dichiarate in
   `sketch/sketch.yaml`.
2. Importare la cartella in Arduino App Lab e premere Run.
3. Sull'OLED scorrono i messaggi della sequenza; l'anello cambia colore ed
   esegue gli effetti. La tab **Main** mostra i log della sequenza.

Codice tratto dal Capitolo 5 (sketch MCU + script "sequenza dimostrativa"), con
la sequenza spostata in thread daemon e `App.run()` in ultima riga.
