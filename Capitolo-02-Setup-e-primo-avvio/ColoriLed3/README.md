# Colori LED3 — ciclo RGB (Cap. 2)

Esempio completo che mostra tutti i colori di base sul LED RGB **LED3** (D27401),
controllato dall'MCU STM32U585, sfruttando la logica **active-low**.

## Come funziona

- **MCU** (`sketch/sketch.ino`): sei funzioni helper accendono le combinazioni
  di canali per ottenere rosso, verde, blu, giallo, bianco e spento. Il `loop()`
  le richiama in sequenza con `delay()`. Le costanti `LED3_R/_G/_B`
  (= PH10/PH11/PH12) sono predefinite nel board support package.
- **Linux** (`python/main.py`): minimale, solo `App.run()`.

## Convenzione LED (active-low)

`LOW` accende il canale, `HIGH` lo spegne. Quindi:

| Colore | LED3_R | LED3_G | LED3_B |
|--------|--------|--------|--------|
| Rosso  | LOW    | HIGH   | HIGH   |
| Verde  | HIGH   | LOW    | HIGH   |
| Blu    | HIGH   | HIGH   | LOW    |
| Giallo | LOW    | LOW    | HIGH   |
| Bianco | LOW    | LOW    | LOW    |
| Spento | HIGH   | HIGH   | HIGH   |

I tre canali sono PWM-capable: con `analogWrite()` si ottengono sfumature
intermedie. In PWM la logica active-low e' gia' compensata dal core (canali
dichiarati con polarita' invertita): `analogWrite(LED3_R, 255)` = massima
luminosita' rossa, `0` = LED spento. Verificato sulla scheda con il core
`arduino:zephyr` 1.0.0.

## Componenti

Nessun componente esterno: solo Arduino UNO Q e il LED RGB integrato LED3.

## Come eseguire

1. Importare la cartella in Arduino App Lab e premere **Run**.
2. LED3 cicla tra i colori di base ogni 700 ms, con una breve pausa a spento.

Codice tratto dal Capitolo 2 (Code Block 21), invariato perche' gia' corretto.
