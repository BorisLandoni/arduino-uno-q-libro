# Dashboard ambientale — OLED + NeoPixel (Cap. 5)

Progetto completo del capitolo: porta al livello successivo l'IoT del Cap. 4.
Lo script Python legge periodicamente l'ultimo dato dalla tabella SQLite
`misurazioni` (popolata dall'app del Cap. 4), lo mostra sul **display OLED
SSD1306** e usa l'**anello NeoPixel WS2812** come indicatore visivo di stato.

Lo **sketch MCU e' identico** a quello dell'esempio dimostrativo
`OledNeopixelDemo`: espone i tre servizi `oled_mostra`, `neo_colore`,
`neo_effetto`. Cambia solo lo script Python, che ora contiene la logica di
lettura del database e di mappatura.

## Mappa di stato

| Condizione | Indicatore anello |
|---|---|
| Temp < 20 C | blu (freddo) |
| 20-25 C | verde (zona comfort) |
| 25-30 C | giallo (attenzione) |
| > 30 C | rosso (caldo) |
| Umidita' >= 70% | blu pulsante (rotazione), priorita' sulla temperatura |

## Fix di revisione applicati

1. **App.run() raggiungibile**: il ciclo periodico gira in un **thread daemon**
   e `App.run()` e' l'ultima istruzione del thread principale. Senza questa
   struttura, `App.run()` resterebbe dopo un `while True` e non verrebbe mai
   eseguito, lasciando il Bridge non inizializzato (era CRITICO #2 di aprile,
   gia' corretto e qui mantenuto).
2. **Allineamento prosa/codice (umidita')**: la descrizione del capitolo
   prometteva un indicatore "blu pulsante se l'umidita' e' eccessiva" che il
   codice non implementava (la mappa usava solo la temperatura). In
   `aggiorna_display()` e' stato aggiunto un controllo: se `umid >= UMID_SOGLIA`
   (70%) viene lanciato `neo_effetto(3)` (blu pulsante), altrimenti vale la
   mappa temperatura -> colore (rif. cap5_code.md).

Il percorso del database usa l'utente `arduino`
(`~/ArduinoApps/iot_ambientale/dati.db` via `os.path.expanduser`), non `/root/`.

## Componenti e cablaggio

| Periferica | Pin UNO Q | Note |
|---|---|---|
| OLED SSD1306 (128x64, I2C, 0x3C) | SDA -> D20, SCL -> D21, VCC -> 3.3V, GND -> GND | stesso bus del BME280 (0x76) |
| Anello NeoPixel WS2812 (12 LED) | DIN -> D6 (PB1), VCC -> 5V (JANALOG), GND -> GND | luminosita' 50/255 (~20%) |

Questa app **non modifica** il database: si limita a leggerlo. Puo' girare in
contemporanea all'app del Cap. 4, che continua a popolare il DB.

## Come eseguire

1. Avviare (o aver gia' avviato) l'app IoT del Cap. 4, che crea e popola
   `~/ArduinoApps/iot_ambientale/dati.db`.
2. Installare le librerie MCU (Adafruit SSD1306, Adafruit GFX, Adafruit
   NeoPixel) dal Library Manager di App Lab; sono dichiarate in `sketch.yaml`.
3. Importare la cartella in Arduino App Lab e premere Run.
4. L'OLED mostra T/U/P aggiornati ogni 5 s; l'anello cambia colore in base alla
   temperatura (o pulsa blu se l'umidita' e' alta). Se non ci sono dati, l'OLED
   mostra "Attesa dati..." e l'anello lampeggia arancione.

Codice tratto dal Capitolo 5 (progetto completo "Dashboard ambientale"), con i
due fix di revisione applicati.
