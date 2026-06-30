"""
Capitolo 8 - Controllo accessi RFID (versione base)
Script Python (gira sull'MPU, Debian Linux) per Arduino UNO Q.

Riceve l'UID dall'MCU tramite Bridge.provide("verifica_uid", ...), lo verifica
nel database SQLite e risponde all'MCU con Bridge.call("risposta_accesso", 0|1).
Ogni tentativo viene registrato nella tabella log_accessi con timestamp ed esito.

Questa versione base NON include la dashboard web Flask: serve a verificare che il
Bridge funzioni nelle due direzioni e che il database venga popolato come atteso.
Il modulo sqlite3 e' nella libreria standard di Python: non richiede installazione.
"""

import sqlite3
import os
from datetime import datetime
from arduino.app_utils import App, Bridge

DB_PATH = os.path.expanduser("~/ArduinoApps/accessi/accessi.db")


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS utenti (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        uid TEXT UNIQUE NOT NULL,
        nome TEXT NOT NULL,
        attivo INTEGER DEFAULT 1
    )""")
    c.execute("""CREATE TABLE IF NOT EXISTS log_accessi (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        uid TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        esito TEXT NOT NULL
    )""")
    # Inserisci un utente di test (rimuovere in produzione)
    c.execute("INSERT OR IGNORE INTO utenti (uid, nome) VALUES (?, ?)",
              ("A3:4F:1C:B2", "Test Admin"))
    conn.commit()
    conn.close()


def verifica_uid(uid: str):
    """Riceve UID dall'MCU, verifica nel DB e risponde."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT nome, attivo FROM utenti WHERE uid = ?", (uid,))
    riga = c.fetchone()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if riga and riga[1] == 1:
        esito = "ok"
        print(f"[{now}] ACCESSO OK - {uid} ({riga[0]})")
        Bridge.call("risposta_accesso", 1)
    else:
        esito = "negato"
        print(f"[{now}] NEGATO - {uid}")
        Bridge.call("risposta_accesso", 0)
    c.execute("INSERT INTO log_accessi (uid, timestamp, esito) VALUES (?, ?, ?)",
              (uid, now, esito))
    conn.commit()
    conn.close()


init_db()
Bridge.provide("verifica_uid", verifica_uid)
App.run()
