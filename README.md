# Arduino UNO Q — codici del libro

Codici di esempio (sketch Arduino per l'MCU + script Python per Linux) del libro
**_Arduino UNO Q – programma, sperimenta, crea_** (Boris Landoni, Futura Group).

Ogni esempio e' un'**app Arduino App Lab** pronta all'uso: cartella con `app.yaml`,
`python/` (codice Linux) e, quando serve, `sketch/` (codice MCU), piu' un file `.zip`
per l'import diretto. Le app sono state compilate e avviate su Arduino UNO Q.

## Come importare un esempio in Arduino App Lab
- **App Lab desktop:** menu *Import*, quindi selezionare il file **`.zip`** dell'app.
- **Sulla scheda (modalita' SBC):** copiare la cartella dell'app in `/home/arduino/ArduinoApps/`;
  App Lab la rileva automaticamente in *My Apps*.

## Struttura
Una cartella per capitolo; dentro, una sottocartella (e uno `.zip`) per ogni esempio.
Il repository viene aggiornato man mano che i capitoli del libro vengono completati.

## Requisiti
Scheda **Arduino UNO Q** e **Arduino App Lab**. I dettagli di cablaggio e d'uso sono nel libro.

## Componenti di terze parti
`Capitolo-04-IoT-ambientale/IotAmbientale/python/static/chart.umd.min.js` e'
[Chart.js](https://www.chartjs.org) 4.5.1 (licenza MIT, avviso di copyright in testa al
file), incluso perche' la dashboard funzioni anche senza Internet.
