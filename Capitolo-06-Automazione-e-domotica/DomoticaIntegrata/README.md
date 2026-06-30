# Domotica integrata — relè automatico a soglie (Cap. 6)

Progetto completo del capitolo: un'unica App che riunisce **controllo
manuale via web**, **automazione termica a soglie** e **commutazione tra
i due modi** con un click. Lo sketch MCU è identico a quello del controllo
manuale; cambia solo `main.py`, che aggiunge il thread di automazione e i
pulsanti AUTO / MANUALE.

In modo **AUTO** il sistema è autonomo: ogni 10 secondi un thread legge
l'ultima temperatura del BME280 dal database SQLite del Cap. 4 e comanda
il relè con **isteresi** (accende sopra 28 °C, spegne sotto 24 °C). In modo
**MANUALE** il thread continua a girare ma non agisce: comanda l'utente
dalla dashboard.

## Architettura Bridge

- **MCU** (`sketch/sketch.ino`): identico al controllo manuale. Possiede il
  relè (pin `D8` = PB4, logica attiva-bassa) e registra `rele_accendi`,
  `rele_spegni`, `rele_stato`. `loop()` vuoto.
- **Linux** (`python/main.py`): tre responsabilità su thread separati:
  1. server Flask (`/`, `/stato`, `/cmd/<azione>` con `on`/`off`/`auto`/`manuale`);
  2. thread `loop_automatico()` che interroga SQLite e applica le soglie;
  3. `App.run()` nel thread principale per il Bridge.

I nomi dei servizi Bridge (`rele_accendi`, `rele_spegni`) coincidono tra
sketch MCU e Python.

## Dipendenza dal Cap. 4

Il modo AUTO legge da `~/ArduinoApps/iot_ambientale/dati.db`, il database
prodotto dall'App **iot_ambientale** del Cap. 4 (tabella `misurazioni`,
colonne `temperatura` e `timestamp`). Perché AUTO abbia dati su cui agire,
quella App deve essere in esecuzione in background. In modo MANUALE il DB
non serve.

## Isteresi (evita l'effetto flip-flop)

`SOGLIA_ON = 28.0` e `SOGLIA_OFF = 24.0` creano una "zona di silenzio" di
4 °C: acceso il relè resta acceso finché la temperatura non scende sotto
24 °C; spento resta spento finché non risale sopra 28 °C. Senza isteresi,
una temperatura oscillante attorno a una singola soglia farebbe commutare
il relè decine di volte al minuto (chattering), usurandolo. Si modificano
i due valori nel codice Python **senza toccare lo sketch MCU**.

## Fix di revisione applicati

- **Race condition rimossa**: nel listato del libro la lettura
  `attuale = stato["rele"]` avveniva dentro `with lock:`, ma il blocco
  decisionale `if temp > SOGLIA_ON ...` veniva eseguito fuori dal lock.
  Qui tutta la logica condizionale (lettura, decisione e chiamata al
  Bridge) è racchiusa nel `with lock:`, reso **rientrante** con
  `threading.RLock()` perché `rele_accendi()`/`rele_spegni()`
  riacquisiscono il lock (rif. `cap6_code.md`, riga "Thread automazione
  loop_automatico").
- **Percorso DB robusto**: `DB_PATH` usa
  `os.path.expanduser("~/ArduinoApps/iot_ambientale/dati.db")` invece del
  path assoluto hard-coded `/home/arduino/...`, allineato al nome cartella
  e file del Cap. 4.
- **URL uniformato**: la dashboard è annunciata come
  `http://arduino.local:5001`, eliminando la discrepanza
  `arduino.local` vs `<IP-arduino>` segnalata in revisione.

## Componenti e cablaggio

Modulo relè 1 canale a **5 V** (es. Futura 2846-RELAY1CH), logica
attiva-bassa:

| Modulo relè | Arduino UNO Q        | Nota                              |
|-------------|----------------------|-----------------------------------|
| VCC         | 5V (JANALOG pin 5)   | Alimentazione bobina              |
| GND         | GND                  | Massa comune                      |
| IN          | D8 (PB4)             | Segnale controllo, attiva-bassa   |

Il sensore **BME280** non è cablato a questa App: la temperatura arriva
dal DB del Cap. 4.

> **Sicurezza** — i contatti commutano fino a 250 V CA. Per i test usare un
> LED con resistore da 220 Ω tra COM e NO a 5 V. Non manipolare cablaggi a
> tensione di rete con la scheda alimentata.

## Come eseguire

1. (Opzionale per AUTO) avviare l'App **iot_ambientale** del Cap. 4, così
   il DB `dati.db` viene popolato con le letture del BME280.
2. Importare questa cartella in Arduino App Lab e premere Run.
3. Aprire `http://arduino.local:5001` da un browser sulla stessa rete.
4. Usare **Accendi**/**Spegni** per il controllo manuale, oppure
   **Modo AUTO** per lasciare che la temperatura comandi il relè. La tab
   **Main** della Console mostra i log `[AUTO] T=… → ON/OFF`.

Per l'avvio automatico a ogni accensione, impostare l'App come predefinita
in App Lab.

Codice tratto dal Capitolo 6 (sezioni "Automazione basata su soglie" e
"Progetto completo: domotica integrata").
