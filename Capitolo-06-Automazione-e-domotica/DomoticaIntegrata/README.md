# DomoticaIntegrata — relè automatico a soglie (Cap. 6) — PROPOSTA

Versione proposta dopo la verifica dell'impaginato (12/10/2026, decisione di Boris: opzione A).
Da applicare e provare nella sessione di test sulla scheda. Il codice coincide con i listati del libro
dopo lo script `Correggi_Cap06_ArduinoUnoQ.jsx`:

| File | Listato |
|---|---|
| `sketch/sketch.ino` | Listato 6.3 (nuovo) |
| `python/main.py`, prima parte (fino a `time.sleep(10)`) | Listato 6.4 (ex 6.3) |
| `python/main.py`, seconda parte (da `# -- Interfaccia web`) | Listato 6.5 (ex 6.4) |

## Cosa cambia rispetto alla versione precedente

- **Niente database del Cap. 4.** Ogni App vede solo la propria cartella e sulla scheda gira una sola App
  alla volta (test A4, A7): il modo AUTO non poteva leggere `ambiente.db`. Ora la temperatura la misura
  lo sketch di questa App con il BME280 e la passa a Python con il servizio Bridge `misura`.
- **Relè attivo alto** (modulo Futura 2846-RELAY1CH, pin S): `RELE_ON HIGH`, `RELE_OFF LOW`.
- `misura` usa il bus I2C, quindi è registrata con `Bridge.provide_safe()` (eseguita nel contesto del `loop()`).
  Se il BME280 non risponde, `misura` restituisce `NAN` e Python stampa "Temperatura non disponibile":
  il controllo manuale del relè continua a funzionare.
- Il thread misura la temperatura anche in modo MANUALE (la dashboard la mostra sempre), ma comanda il relè
  solo in modo AUTO.
- `main.py` definisce `app = Flask(__name__)` (nei listati precedenti mancava).
- `sketch.yaml`: librerie con versione (formato richiesto da arduino-app-cli 0.13, test A11), senza
  `Arduino_RouterBridge` (fa parte della piattaforma).

## Cablaggio

| Componente | Pin | Arduino UNO Q |
|---|---|---|
| Modulo relè 2846-RELAY1CH | VCC / GND / S | 5V (JANALOG) / GND / D8 (PB4) |
| BME280 (GY-BME280, indirizzo 0x76) | VCC / GND / SDA / SCL | 3,3 V / GND / D20 / D21 |

## Come eseguire

1. Importare la cartella in App Lab e premere Run (una sola App alla volta).
2. Aprire `http://<nome-scheda>.local:5001` da un browser sulla stessa rete (la porta 5001 è dichiarata in `app.yaml`).
3. Accendi/Spegni per il controllo manuale, Modo AUTO per lasciare che la temperatura comandi il relè
   (ON sopra 28 °C, OFF sotto 24 °C). I log `[AUTO] …` compaiono nel tab Python della Console.

## Da verificare nel test

- Compilazione con le tre librerie e avvio; `Bridge.call("misura")` restituisce la temperatura (float) con il
  BME280 collegato e `nan` senza sensore, senza errori o timeout con `provide_safe`.
- Relè collegato: Accendi/Spegni corretti (attivo alto), nessuno scatto all'avvio.
- Modo AUTO: scaldando il sensore oltre 28 °C (per esempio con le dita o un phon a distanza) il relè si accende
  e il log mostra `[AUTO] T=… C > 28.0 -> ON`; sotto 24 °C si spegne.
