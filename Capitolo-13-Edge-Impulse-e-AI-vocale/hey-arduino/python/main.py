"""
Cap. 13 - Arduino UNO Q - Esempio built-in "Hey Arduino".

Questo file mostra come si usa il Brick keyword_spotting di App Lab: il modello
Edge Impulse PRE-ADDESTRATO (hey_arduino_v1.eim) riconosce la wake word
"hey arduino" dal microfono della webcam USB e, a ogni rilevamento, accende il
LED RGB verde della scheda via Bridge.

NOTA IMPORTANTE
---------------
Nel libro, "Hey Arduino" e' l'esempio gia' incluso in App Lab (sezione Examples
-> categoria AI): non va ricreato a mano, si apre e si preme Run. Il frammento
qui sotto e' la versione MINIMALE mostrata nel testo (poche righe) e serve solo
a far vedere come il Brick espone l'evento "parola riconosciuta" tramite un
decorator Python. L'API esatta del Brick (nome classe/metodi) puo' variare tra
le versioni di App Lab: fare riferimento all'esempio ufficiale installato.

Per il progetto con modello PERSONALIZZATO (parole "accendi"/"spegni", rele' e
OLED), vedere l'app "assistente-vocale" nella stessa cartella del capitolo.
"""
from arduino.app_utils import App, Bridge

# Il Brick keyword_spotting incapsula acquisizione audio + inferenza + filtraggio.
# Espone un decorator on_keyword() che riceve l'evento "parola riconosciuta".
from arduino_bricks import KeywordSpottingBrick

# Modello Edge Impulse pre-addestrato fornito da Arduino con l'esempio built-in.
kws = KeywordSpottingBrick(model="hey_arduino_v1.eim")


@kws.on_keyword("hey arduino")
def on_hey_arduino():
    # Accende il LED RGB verde della scheda: il servizio "led_verde_on" e'
    # fornito dallo sketch MCU (vedi sketch/sketch.ino).
    print(">>> wake word riconosciuta: hey arduino")
    Bridge.call("led_verde_on")


kws.start()
print("Hey Arduino attivo - dite: hey arduino (a ~30 cm dalla webcam)")
App.run()
