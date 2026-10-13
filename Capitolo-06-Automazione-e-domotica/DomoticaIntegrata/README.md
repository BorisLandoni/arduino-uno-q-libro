# Domotica integrata — relè automatico a soglie (Cap. 6)

Progetto finale del capitolo: la dashboard web del controllo relè (porta 5001)
si arricchisce di un **modo AUTO** in cui è la temperatura a comandare il
relè. Lo sketch MCU legge il **BME280** e passa la temperatura a Python con il
servizio Bridge `misura`; in AUTO lo script applica un'isteresi: relè **ON
sopra 28 °C**, **OFF sotto 24 °C**.

La temperatura la misura lo sketch di questa App: ogni App vede solo la propria
cartella e sulla scheda ne gira una alla volta, quindi il database del Cap. 4
non è raggiungibile.

## Architettura Bridge

- **MCU** (`sketch/sketch.ino`): possiede il relè (`RELE_PIN` = D8 = PB4,
  logica **attiva-alta**: `RELE_ON` = `HIGH`, `RELE_OFF` = `LOW`) e il BME280
  (I2C, indirizzo 0x76, `MODE_FORCED`). Nel `setup()`, dopo `Bridge.begin()`,
  porta il relè a `LOW` (spento all'avvio) e registra quattro servizi:
  - `rele_accendi` / `rele_spegni` con `Bridge.provide_safe()` (usano
    `digitalWrite()`);
  - `rele_stato` con `Bridge.provide()` (restituisce `0`/`1`);
  - `misura` con `Bridge.provide_safe()` (usa il bus I2C): avvia una misura e
    restituisce la temperatura in gradi C, oppure `NAN` se il BME280 non ha
    risposto all'avvio.

  `provide_safe()` esegue i servizi nel contesto del `loop()`, che esegue solo
  `delay(10)`.

- **Linux** (`python/main.py`):
  - `loop_automatico()`, in un thread daemon, chiama `Bridge.call("misura")`
    ogni 10 secondi. Se il valore è `NaN` (o la chiamata fallisce) stampa
    `[AUTO] Temperatura non disponibile` e il controllo manuale continua a
    funzionare. Altrimenti salva temperatura e ora in `stato` e, solo in modo
    AUTO, accende il relè sopra `SOGLIA_ON` (28 °C) e lo spegne sotto
    `SOGLIA_OFF` (24 °C). La temperatura viene misurata anche in modo
    MANUALE, così la dashboard la mostra sempre.
  - Flask, in un secondo thread daemon sulla porta 5001, espone `/` (UI),
    `/stato` (JSON con `rele`, `modo`, `temp`, `ts`) e `/cmd/<azione>`
    (`POST`): `on` e `off` comandano il relè e riportano in modo manuale,
    `auto` e `manuale` cambiano modo. La pagina si aggiorna ogni 3 secondi.
  - Lo stato condiviso è protetto da un `threading.RLock`; `App.run()` è
    l'ultima istruzione.

## Cablaggio

| Componente | Pin | Arduino UNO Q |
|---|---|---|
| Modulo relè 2846-RELAY1CH | VCC / GND / S | 5V (JANALOG) / GND / D8 (PB4) |
| BME280 (GY-BME280, indirizzo 0x76) | VCC / GND / SDA / SCL | 3,3 V / GND / D20 / D21 |

> Librerie MCU (vedi `sketch/sketch.yaml`): **Adafruit BME280 Library** con le
> dipendenze **Adafruit Unified Sensor** e **Adafruit BusIO**, tutte con la
> versione tra parentesi. `Arduino_RouterBridge` non va elencata: fa parte
> della piattaforma.

## Come eseguire

1. Importare la cartella in App Lab e premere Run (sulla scheda gira una sola
   App alla volta).
2. Aprire `http://<nome-scheda>.local:5001` (oppure `http://<IP-scheda>:5001`)
   da un browser sulla stessa rete. La porta 5001 è dichiarata in `app.yaml`.
3. **Accendi** / **Spegni** per il controllo manuale, **Modo AUTO** per
   lasciare che la temperatura comandi il relè. I log `[AUTO] …` compaiono nel
   tab Python della Console.
4. Per provare il modo AUTO basta scaldare il sensore oltre 28 °C (per esempio
   con le dita o con un phon a distanza): il relè si accende e il log mostra
   `[AUTO] T=… C > 28.0 -> ON`; sotto 24 °C si spegne.

Codice del Capitolo 6 (Listato 6.3 per lo sketch, Listato 6.4 per il thread di
automazione in `main.py`).
