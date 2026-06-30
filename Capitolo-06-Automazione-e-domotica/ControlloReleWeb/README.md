# Controllo relè via web (Cap. 6)

Controllo manuale via browser di un **modulo relè a 5 V** collegato
all'Arduino UNO Q. Lo sketch MCU espone il relè al Bridge con tre servizi;
uno script Python serve una dashboard Flask con due pulsanti
(**Accendi** / **Spegni**) e un indicatore di stato che si aggiorna ogni 3 s.

Il relè è il punto dove il digitale incontra il fisico: dal lato MCU un
segnale a 3,3 V, dall'altro contatti capaci di commutare carichi fino a
10 A. Un optoaccoppiatore garantisce l'isolamento galvanico tra i due.

## Architettura Bridge

- **MCU** (`sketch/sketch.ino`): possiede il relè (pin `D8` = PB4, logica
  attiva-bassa) e registra tre servizi:
  - `rele_accendi` → `digitalWrite(D8, LOW)` (bobina eccitata, contatti chiusi)
  - `rele_spegni`  → `digitalWrite(D8, HIGH)` (bobina a riposo, contatti aperti)
  - `rele_stato`   → restituisce `0` (spento) / `1` (acceso)

  Nel `setup()` il pin è inizializzato a `OUTPUT` e portato a `HIGH`
  (relè spento) per sicurezza all'avvio. Il `loop()` è vuoto: l'MCU è un
  server di servizi, Linux comanda.

- **Linux** (`python/main.py`): le funzioni `rele_accendi()` /
  `rele_spegni()` invocano `Bridge.call("rele_accendi")` /
  `Bridge.call("rele_spegni")` e aggiornano un dizionario `stato` locale
  protetto da `threading.Lock`. Flask espone `/` (UI), `/stato`
  (JSON dello stato) e `/cmd/<azione>` (`on`/`off`).

I nomi dei servizi Bridge (`rele_accendi`, `rele_spegni`) coincidono tra
sketch MCU e codice Python.

## Fix di revisione applicati

- **Import morto rimosso**: il listato del libro importava
  `render_template_string` dal modulo `flask` ma non lo usava mai
  (`index()` restituisce la stringa `HTML` raw). L'import è stato ridotto a
  `from flask import Flask, jsonify`, coerente col progetto integrato
  (rif. `cap6_code.md`, riga "Blocco import dashboard manuale").
- **URL uniformato**: la dashboard è annunciata come
  `http://arduino.local:5001` sia nel log Python sia in questo README,
  eliminando la discrepanza `arduino.local` (box) vs `<IP-arduino>` (prosa)
  segnalata in revisione. `arduino.local` è l'alias mDNS dell'Arduino UNO Q
  sulla rete locale.

## Componenti e cablaggio

Modulo relè 1 canale a **5 V** (es. Futura 2846-RELAY1CH), logica
attiva-bassa:

| Modulo relè | Arduino UNO Q        | Nota                              |
|-------------|----------------------|-----------------------------------|
| VCC         | 5V (JANALOG pin 5)   | Alimentazione bobina              |
| GND         | GND                  | Massa comune                      |
| IN          | D8 (PB4)             | Segnale controllo, attiva-bassa   |

Morsetti di potenza: **COM**, **NO** (normalmente aperto), **NC**
(normalmente chiuso). Per la maggior parte delle automazioni si usa COM+NO
(carico spento finché il sistema non lo accende).

> **Sicurezza** — i contatti commutano fino a 250 V CA. Per i test
> didattici collegare un LED con resistore da 220 Ω tra COM e NO a 5 V:
> si comporta come un carico reale senza alcun rischio elettrico. Non
> manipolare mai cablaggi a tensione di rete con la scheda alimentata.

## Come eseguire

1. Importare la cartella in Arduino App Lab (anche via zip) e premere Run.
2. Aprire `http://arduino.local:5001` da un browser sulla stessa rete
   Wi-Fi (computer, tablet o smartphone).
3. Premere **Accendi** / **Spegni**: il LED rosso sul modulo conferma lo
   stato attivo; l'indicatore nella pagina si aggiorna ogni 3 secondi.

Codice tratto dal Capitolo 6 (sezione "Controllo manuale via browser").
