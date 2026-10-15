import sqlite3
import datetime
import os
from arduino.app_utils import App, Bridge
import time

# ora italiana (la scheda usa il fuso UTC)
os.environ["TZ"] = "Europe/Rome"
time.tzset()

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ambiente.db")

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS misurazioni (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            temp REAL,
            umidita REAL,
            pressione REAL
        )
    """)
    conn.commit()
    conn.close()

def dati_sensore(temperatura, umidita, pressione):
    ts = datetime.datetime.now().isoformat()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO misurazioni (timestamp, temp, umidita, pressione)"
        " VALUES (?, ?, ?, ?)",
        (ts, temperatura, umidita, pressione)
    )
    conn.commit()
    conn.close()
    print(f"[{ts}] T={temperatura:.1f}\u00b0C U={umidita:.1f}% P={pressione:.1f} hPa")

init_db()
Bridge.provide("dati_sensore", dati_sensore)
App.run()
