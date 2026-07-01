# Hey Arduino (esempio built-in)

Capitolo 13 - Arduino UNO Q. Wake word detection con il **Brick
`keyword_spotting`** di App Lab: il modello Edge Impulse **pre-addestrato**
`hey_arduino_v1.eim` riconosce la wake word "hey arduino" dal microfono della
webcam USB del bundle e, a ogni rilevamento, accende il **LED RGB verde** della
scheda via Bridge.

Gli sketch e gli script di questo capitolo sono app App Lab pronte da importare
(vedi Cap. 2); sono nel repository GitHub del libro.

## Attenzione: esempio gia' incluso in App Lab

"Hey Arduino" e' un esempio **gia' fornito da Arduino** in App Lab (sezione
Examples -> categoria AI). Il modo corretto di usarlo e' aprirlo da li' e
premere **Run**: non va ricreato a mano. Questa cartella lo riproduce solo per
completezza del repository e per documentare l'API del Brick.

Il `python/main.py` qui incluso e' la versione **minimale** mostrata nel libro
(poche righe): mostra come il Brick espone l'evento "parola riconosciuta"
tramite il decorator `@kws.on_keyword(...)`. Il nome della classe/metodi del
Brick puo' cambiare tra le versioni di App Lab: in caso di dubbio fare
riferimento all'esempio ufficiale installato.

## Cosa fa

1. Il Brick `keyword_spotting` (lato Linux) acquisisce l'audio dal microfono
   della webcam USB, esegue l'inferenza con il modello pre-addestrato
   `hey_arduino_v1.eim` e filtra i risultati.
2. Quando riconosce la wake word "hey arduino", scatta il decorator
   `@kws.on_keyword("hey arduino")`, che chiama via Bridge il servizio MCU
   `led_verde_on`.
3. L'MCU (`sketch/sketch.ino`) riceve la chiamata su
   `Bridge.provide_safe("led_verde_on", ...)` e fa lampeggiare **3 volte** il
   canale verde del LED RGB integrato (active-low).

## Componenti e cablaggio

- Arduino UNO Q
- Hub USB-C del bundle
- Webcam USB 1080p del bundle (standard UVC, microfono UAC integrato)

Nessun cablaggio esterno: il feedback usa il **LED RGB integrato** (canale
verde, active-low). La webcam si collega a una porta USB-A dell'hub; il
microfono UAC viene gestito automaticamente da ALSA senza driver aggiuntivi.

## Come si esegue

Metodo consigliato: apri l'esempio ufficiale **Examples -> AI -> Hey Arduino**
in App Lab, collega la webcam USB e premi **Run**. Pronuncia "hey arduino" a
circa 30 cm dalla webcam: il LED verde lampeggia tre volte e la Console mostra
la classe rilevata con il livello di confidenza (da 0.0 a 1.0).

## Librerie

### Sketch MCU (`sketch/sketch.yaml`)

- `Arduino_RouterBridge` - comunicazione Bridge MCU/Linux.

### Python (`python/requirements.txt`)

- Nessuna dipendenza pip: il Brick `keyword_spotting` (dichiarato in
  `app.yaml`) fornisce `arduino_bricks` e il runtime Edge Impulse.
  `arduino.app_utils` e' fornito da App Lab.

## Servizi Bridge

| Servizio       | Fornito da | Chiamato da | Significato                             |
|----------------|------------|-------------|-----------------------------------------|
| `led_verde_on` | MCU        | Linux       | Lampeggia 3 volte il LED RGB verde      |

Il Bridge e' usato **one-way** (Linux -> MCU): il lato Python usa `Bridge.call`
(attende la conferma `ctx.success()`); volendo si puo' usare `Bridge.notify`
per una notifica fire-and-forget.
