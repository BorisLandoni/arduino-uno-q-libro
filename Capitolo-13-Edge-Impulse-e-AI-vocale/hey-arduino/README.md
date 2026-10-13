# Hey Arduino (esempio built-in)

Capitolo 13 - Arduino UNO Q. Wake word detection con il **Brick
`keyword_spotting`** di App Lab: il modello Edge Impulse **pre-addestrato**
`hey_arduino_v1.eim` riconosce la wake word "hey arduino" dal microfono della
webcam USB del bundle e, a ogni rilevamento, fa lampeggiare il **LED RGB
verde** della scheda via Bridge.

Gli sketch e gli script di questo capitolo sono app App Lab pronte da importare
(vedi Cap. 2); sono nel repository GitHub del libro.

## Attenzione: esempio gia' incluso in App Lab

"Hey Arduino!" e' un esempio **gia' fornito da Arduino** in App Lab
(`examples:inspirational/keyword-spotting`): si apre dagli esempi e si preme
**Run**, senza ricrearlo a mano. L'esempio ufficiale risponde alla wake word con
un'animazione a forma di cuore sulla matrice LED. Questa cartella ne riprende lo
schema con un feedback diverso (il LED verde) per documentare l'API del Brick.

Il `python/main.py` qui incluso e' volutamente **minimale**: mostra come il
Brick espone l'evento "parola riconosciuta" con
`KeywordSpotting().on_detect("hey_arduino", callback)`, la stessa API
dell'esempio ufficiale. Il Brick va dichiarato in `app.yaml` come
`arduino:keyword_spotting`: con il solo `keyword_spotting` App Lab risponde
"Brick Keyword_spotting Not Found".

## Cosa fa

1. Il Brick `keyword_spotting` (lato Linux) acquisisce l'audio dal microfono
   della webcam USB, esegue l'inferenza con il modello pre-addestrato
   `hey_arduino_v1.eim` e filtra i risultati.
2. Quando riconosce la wake word "hey arduino", il Brick chiama la callback
   registrata con `spotter.on_detect("hey_arduino", ...)`, che stampa
   `>>> wake word riconosciuta: hey arduino` e chiama via Bridge
   (`Bridge.call`) il servizio MCU `led_verde_on`.
3. L'MCU (`sketch/sketch.ino`) riceve la chiamata su
   `Bridge.provide_safe("led_verde_on", ...)` (la funzione usa `digitalWrite()`
   e viene eseguita nel contesto del `loop()`) e fa lampeggiare **3 volte**
   (120 ms acceso, 120 ms spento) il canale verde `LED3_G` del LED RGB 3
   integrato (active-low).

## Componenti e cablaggio

- Arduino UNO Q
- Hub USB-C del bundle
- Webcam USB 1080p del bundle (standard UVC, microfono UAC integrato)

Nessun cablaggio esterno: il feedback usa il **LED RGB 3 integrato** (canale
verde `LED3_G`, active-low). La webcam si collega a una porta USB-A dell'hub; il
microfono UAC viene gestito automaticamente da ALSA senza driver aggiuntivi.

## Come si esegue

Importare questa cartella in App Lab, collegare la webcam USB e premere
**Run**. Nel tab Python della Console compare
`Hey Arduino attivo - dite: hey arduino (a ~30 cm dal microfono)`. Pronunciare
"hey arduino" a circa 30 cm dalla webcam: il LED verde lampeggia tre volte e la
Console mostra `>>> wake word riconosciuta: hey arduino`.

## Librerie

### Sketch MCU (`sketch/sketch.yaml`)

Nessuna libreria da elencare: `Arduino_RouterBridge` (comunicazione Bridge
MCU/Linux) fa parte della piattaforma.

### Python (`python/requirements.txt`)

- Nessuna dipendenza pip: il Brick `keyword_spotting` (dichiarato in
  `app.yaml`) fornisce `arduino.app_bricks.keyword_spotting` e il runtime Edge Impulse.
  `arduino.app_utils` e' fornito da App Lab.

## Servizi Bridge

| Servizio       | Fornito da | Chiamato da | Significato                             |
|----------------|------------|-------------|-----------------------------------------|
| `led_verde_on` | MCU        | Linux       | Lampeggia 3 volte il LED RGB verde      |

Il Bridge e' usato in un solo verso (Linux -> MCU). Il lato Python usa
`Bridge.call`, che attende la fine della funzione MCU (circa 0,7 s per i tre
lampeggi); volendo si puo' usare `Bridge.notify` per una notifica
fire-and-forget.

Senza microfono collegato l'app si avvia ma il Brick segnala
"No Microphone Device Found".

Codice del Capitolo 13.
