"""
Capitolo 8 - Controllo accessi RFID (progetto completo con dashboard web)
Script Python (gira sull'MPU, Debian Linux) per Arduino UNO Q.

Estende la versione base con una dashboard web Flask accessibile da qualsiasi
browser della rete locale. Dalla pagina si possono aggiungere/rimuovere utenti
autorizzati e consultare gli ultimi 20 accessi, con auto-refresh ogni 5 secondi.

Il web server gira in un thread daemon separato (porta 5003) per non bloccare il
thread principale che gestisce il Bridge. Il modulo sqlite3 e' nella libreria
standard; Flask va installato:
    pip3 install flask --break-system-packages
"""

import sqlite3
import threading
import os
from datetime import datetime
from flask import Flask, jsonify, request, render_template_string
from arduino.app_utils import App, Bridge

DB_PATH = os.path.expanduser("~/ArduinoApps/accessi/accessi.db")
PORTA = 5003

HTML = """
<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<title>Controllo Accessi RFID</title>
<style>
body { font-family: Arial; background:#1a0033; color:#eee; padding:20px; }
h1 { color:#bb88ff; }
h2 { color:#9966dd; border-bottom:1px solid #440088; padding-bottom:4px; }
table { border-collapse:collapse; width:100%; margin-bottom:24px; }
th,td { border:1px solid #440088; padding:8px 12px; text-align:left; }
th { background:#340085; color:#fff; }
tr:nth-child(even) { background:#2a0060; }
.ok { color:#44ff88; font-weight:bold; }
.negato { color:#ff4444; font-weight:bold; }
input[type=text] { background:#2a0060; color:#eee; border:1px solid #440088;
    padding:6px; border-radius:4px; width:200px; }
button { background:#340085; color:#fff; border:none; padding:8px 16px;
    border-radius:4px; cursor:pointer; margin-left:8px; }
button:hover { background:#6A0FC5; }
.del { background:#880000; }
.del:hover { background:#cc0000; }
</style></head>
<body>
<h1>🔐 Controllo Accessi RFID</h1>
<h2>Aggiungi utente</h2>
<input type="text" id="uid" placeholder="UID (es. A3:4F:1C:B2)">
<input type="text" id="nome" placeholder="Nome utente">
<button onclick="aggiungi()">Aggiungi</button>
<h2>Utenti autorizzati</h2>
<table id="tUtenti"><tr><th>UID</th><th>Nome</th><th>Attivo</th><th>Azione</th></tr></table>
<h2>Ultimi 20 accessi</h2>
<table id="tLog"><tr><th>Timestamp</th><th>UID</th><th>Esito</th></tr></table>
<script>
function carica(){ fetch("/api/utenti").then(r=>r.json()).then(d=>{
  let h="<tr><th>UID</th><th>Nome</th><th>Attivo</th><th>Azione</th></tr>";
  d.forEach(u=>{ h+=`<tr><td>${u.uid}</td><td>${u.nome}</td>
    <td>${u.attivo?"✅":"❌"}</td>
    <td><button class="del" onclick="rimuovi(${u.id})">Rimuovi</button></td></tr>`; });
  document.getElementById("tUtenti").innerHTML=h; });

  fetch("/api/log").then(r=>r.json()).then(d=>{
    let h="<tr><th>Timestamp</th><th>UID</th><th>Esito</th></tr>";
    d.forEach(r=>{ h+=`<tr><td>${r.timestamp}</td><td>${r.uid}</td>
      <td class="${r.esito}">${r.esito.toUpperCase()}</td></tr>`; });
    document.getElementById("tLog").innerHTML=h; }); }
function aggiungi(){
  const uid=document.getElementById("uid").value.trim().toUpperCase();
  const nome=document.getElementById("nome").value.trim();
  if(!uid||!nome)return alert("Compila UID e Nome");
  fetch("/api/utenti",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({uid,nome})}).then(()=>carica()); }
function rimuovi(id){
  if(!confirm("Rimuovere utente?"))return;
  fetch("/api/utenti/"+id,{method:"DELETE"}).then(()=>carica()); }
carica(); setInterval(carica, 5000);
</script></body></html>"""

app_web = Flask(__name__)


@app_web.route("/")
def index():
    return render_template_string(HTML)


@app_web.route("/api/utenti", methods=["GET"])
def get_utenti():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, uid, nome, attivo FROM utenti ORDER BY nome")
    r = [{"id": row[0], "uid": row[1], "nome": row[2], "attivo": row[3]}
         for row in c.fetchall()]
    conn.close()
    return jsonify(r)


@app_web.route("/api/utenti", methods=["POST"])
def add_utente():
    d = request.json
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("INSERT INTO utenti (uid, nome) VALUES (?, ?)",
                     (d["uid"], d["nome"]))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    conn.close()
    return jsonify({"ok": True})


@app_web.route("/api/utenti/<int:uid_id>", methods=["DELETE"])
def del_utente(uid_id):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DELETE FROM utenti WHERE id = ?", (uid_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app_web.route("/api/log")
def get_log():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT uid, timestamp, esito FROM log_accessi ORDER BY id DESC LIMIT 20")
    r = [{"uid": row[0], "timestamp": row[1], "esito": row[2]}
         for row in c.fetchall()]
    conn.close()
    return jsonify(r)


# -- Bridge e DB ----------------------------------------------------------
def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS utenti (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        uid TEXT UNIQUE NOT NULL,
        nome TEXT NOT NULL,
        attivo INTEGER DEFAULT 1)""")
    c.execute("""CREATE TABLE IF NOT EXISTS log_accessi (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        uid TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        esito TEXT NOT NULL)""")
    conn.commit()
    conn.close()


def verifica_uid(uid: str):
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

# Web server in thread separato
t = threading.Thread(target=lambda: app_web.run(host="0.0.0.0", port=PORTA),
                     daemon=True)
t.start()
print(f"Dashboard accessi: http://localhost:{PORTA}")

App.run()
