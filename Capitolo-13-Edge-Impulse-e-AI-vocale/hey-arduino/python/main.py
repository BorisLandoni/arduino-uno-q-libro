"""
Cap. 13 - Arduino UNO Q - Esempio built-in "Hey Arduino".

Questo file mostra come si usa il Brick keyword_spotting di App Lab: il modello
Edge Impulse PRE-ADDESTRATO (hey_arduino_v1.eim) riconosce la wake word
"hey arduino" dal microfono della webcam USB e, a ogni rilevamento, accende il
LED RGB verde della scheda via Bridge.

NOTA IMPORTANTE
---------------
Nel libro, "Hey Arduino" e' l'esempio gia' incluso in App Lab (sezione Examples):
non va ricreato a mano, si apre e si preme Run. Questa app ne riprende lo schema
con l'API del Brick usata dall'esempio ufficiale: classe KeywordSpotting e
metodo on_detect(parola, callback). Il Brick va dichiarato in app.yaml come
"arduino:keyword_spotting" e usa il modello pre-addestrato fornito da App Lab.

Per il progetto con modello PERSONALIZZATO (parole "accendi"/"spegni", rele' e
OLED), vedere l'app "assistente-vocale" nella stessa cartella del capitolo.
"""
from arduino.app_utils import App, Bridge

# Il Brick keyword_spotting incapsula acquisizione audio + inferenza + filtraggio.
from arduino.app_bricks.keyword_spotting import KeywordSpotting


def on_hey_arduino():
    # Accende il LED RGB verde della scheda: il servizio "led_verde_on" e'
    # fornito dallo sketch MCU (vedi sketch/sketch.ino).
    print(">>> wake word riconosciuta: hey arduino")
    Bridge.call("led_verde_on")


spotter = KeywordSpotting()
spotter.on_detect("hey_arduino", on_hey_arduino)

print("Hey Arduino attivo - dite: hey arduino (a ~30 cm dal microfono)")
App.run()
