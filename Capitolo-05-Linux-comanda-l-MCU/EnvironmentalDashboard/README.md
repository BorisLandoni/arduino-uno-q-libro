# Dashboard ambientale — OLED + NeoPixel (Cap. 5)

Progetto completo del capitolo: porta al livello successivo l'IoT del Cap. 4.
Ogni 5 secondi lo script Python chiede all'MCU temperatura, umidità e pressione
del **BME280**, le mostra sul **display OLED** (SSD1306 128×64, libreria
**U8g2**) e usa l'**anello NeoPixel WS2812** come indicatore di stato.

Lo **sketch MCU è identico** a quello dell'esempio `OledNeopixelDemo`: espone i
servizi `oled_mostra`, `neo_colore`, `neo_effetto` e `bme_temperatura`,
`bme_umidita`, `bme_pressione`, tutti registrati con `Bridge.provide_safe()`
(usano I2C e il bus dei NeoPixel, quindi girano nel contesto del `loop()`).
Cambia solo lo script Python.

Il sensore lo legge lo sketch di questa App: un'App vede solo la propria
cartella e sulla scheda ne gira una alla volta, quindi il database del Cap. 4
non è raggiungibile.

## Mappa di stato

| Temperatura | Colore dell'anello |
|---|---|
| sotto 20 °C | blu (freddo) |
| 20–25 °C | verde (zona comfort) |
| 25–30 °C | giallo (attenzione) |
| sopra 30 °C | rosso (caldo) |

All'avvio l'OLED mostra `Dashboard avvio...` e un LED blu ruota sull'anello.
Se il BME280 non risponde (le misure arrivano come `NAN`) l'OLED scrive
`BME280 assente` e l'anello lampeggia arancione.

## Struttura di `python/main.py`

- `leggi_bme280()`: tre `Bridge.call()` verso i servizi del sensore;
- `colore_da_temperatura()`: la mappa della tabella;
- `aggiorna_display()`: testo su due righe per l'OLED, colore dell'anello e
  una riga di log (`T=..C U=..% P=..hPa -> RGB(..)`);
- `loop_display()`: il ciclo ogni 5 s, in un **thread daemon**; `App.run()` è
  l'ultima istruzione del thread principale.

## Componenti e cablaggio

| Periferica | Pin Arduino UNO Q | Note |
|---|---|---|
| BME280 (I2C, 0x76) | SDA → D20, SCL → D21, VCC → 3,3 V, GND → GND | SDO a GND |
| OLED SSD1306 (128×64, I2C, 0x3C) | SDA → D20, SCL → D21, VCC → 3,3 V, GND → GND | stesso bus del BME280 |
| Anello NeoPixel WS2812 (12 LED) | DIN → D6 (PB1), VCC → 5 V, GND → GND | luminosità 50/255 (circa 20%) |

> Librerie MCU (vedi `sketch/sketch.yaml`, tutte con la versione tra
> parentesi): **U8g2**, **Adafruit NeoPixel**, **Adafruit BME280 Library** con
> le dipendenze **Adafruit BusIO** e **Adafruit Unified Sensor**.

## Come eseguire

1. Collegare BME280, OLED e anello come in tabella.
2. Importare l'App in Arduino App Lab (zip o cartella) e premere **Run**.
3. L'OLED mostra T, U e P aggiornati ogni 5 s; l'anello cambia colore in base
   alla temperatura. Nella Console, tab **Python**, scorre una riga di log per
   ogni aggiornamento.

Codice tratto dal Capitolo 5 (progetto completo "Dashboard ambientale").
Provato su Arduino UNO Q senza periferiche collegate: compila (130.892 byte),
i servizi del BME280 restituiscono `NAN` e lo script passa al ramo
`BME280 assente`.
