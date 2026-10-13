# Controllo relè via web (Cap. 6)

Controllo manuale via browser di un **modulo relè a 5 V** collegato
ad Arduino UNO Q. Lo sketch MCU espone il relè al Bridge con tre servizi;
uno script Python serve una dashboard Flask con due pulsanti
(**Accendi** / **Spegni**) e un indicatore di stato che si aggiorna ogni 3 s.

Il relè è il punto dove il digitale incontra il fisico: dal lato MCU un
segnale a 3,3 V, dall'altro contatti capaci di commutare carichi fino a
10 A. Tra i due c'è la bobina del relè: i contatti sono isolati
galvanicamente dal circuito di comando.

## Architettura Bridge

- **MCU** (`sketch/sketch.ino`): possiede il relè (`RELE_PIN` = D8 = PB4,
  logica **attiva-alta**: `RELE_ON` = `HIGH`, `RELE_OFF` = `LOW`) e registra
  tre servizi:
  - `rele_accendi` → `digitalWrite(RELE_PIN, HIGH)` (bobina eccitata, contatti
    chiusi), registrato con `Bridge.provide_safe()`;
  - `rele_spegni` → `digitalWrite(RELE_PIN, LOW)` (bobina a riposo, contatti
    aperti), registrato con `Bridge.provide_safe()`;
  - `rele_stato` → restituisce `0` (spento) / `1` (acceso), registrato con
    `Bridge.provide()` perché legge solo una variabile.

  I due servizi che chiamano `digitalWrite()` usano `provide_safe()`, che li
  esegue nel contesto del `loop()`. Nel `setup()`, dopo `Bridge.begin()`, il pin
  è impostato come `OUTPUT` e portato a `LOW` (relè spento) per sicurezza
  all'avvio. Il `loop()` esegue solo `delay(10)`: l'MCU è un server di
  servizi, Linux comanda.

- **Linux** (`python/main.py`): le funzioni `rele_accendi()` /
  `rele_spegni()` invocano `Bridge.call("rele_accendi")` /
  `Bridge.call("rele_spegni")` e aggiornano un dizionario `stato` locale
  protetto da `threading.Lock`. Flask, in un thread daemon sulla porta 5001,
  espone `/` (UI), `/stato` (JSON dello stato) e `/cmd/<azione>` (`POST`,
  `on`/`off`); `App.run()` è l'ultima istruzione.

I nomi dei servizi Bridge (`rele_accendi`, `rele_spegni`) coincidono tra
sketch MCU e codice Python. Il servizio `rele_stato` è disponibile ma questo
script non lo usa: l'indicatore della pagina mostra lo stato del dizionario
`stato` lato Python.

## Componenti e cablaggio

Modulo relè 1 canale a **5 V** (es. Futura 2846-RELAY1CH), logica
attiva-alta:

| Modulo relè | Arduino UNO Q        | Nota                              |
|-------------|----------------------|-----------------------------------|
| VCC         | 5V (JANALOG pin 5)   | Alimentazione bobina              |
| GND         | GND                  | Massa comune                      |
| S           | D8 (PB4)             | Segnale controllo, attiva-alta    |

Morsetti di potenza: **COM**, **NO** (normalmente aperto), **NC**
(normalmente chiuso). Per la maggior parte delle automazioni si usa COM+NO
(carico spento finché il sistema non lo accende).

> **Sicurezza**: i contatti commutano fino a 250 V CA. Per i test
> didattici basta un LED con un resistore da 220 Ω in serie, alimentato a
> 5 V attraverso i contatti COM e NO: si comporta come un carico reale senza
> alcun rischio elettrico. Con carichi a tensione di rete, prima di toccare i
> morsetti staccare la spina del carico: la tensione resta sui contatti anche
> quando Arduino UNO Q è spento.

## Come eseguire

1. Importare la cartella in Arduino App Lab (anche via zip) e premere Run.
2. Aprire `http://<nome-scheda>.local:5001` (oppure `http://<IP-scheda>:5001`)
   da un browser sulla stessa rete Wi-Fi (computer, tablet o smartphone). La
   porta 5001 è dichiarata in `app.yaml` alla voce `ports`.
3. Premere **Accendi** / **Spegni**: il LED sul modulo si accende quando il
   relè è eccitato; l'indicatore nella pagina si aggiorna ogni 3 secondi.

Codice del Capitolo 6 (Listati 6.1 e 6.2).
