"""User Service - customer accounts. Owns the `users` table."""
import os, re
from flask import Flask, request, jsonify
from common import DB, install_common, log

db = DB("users.db")
app = Flask(__name__)
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def init_db():
    pk = "SERIAL PRIMARY KEY" if db.pg else "INTEGER PRIMARY KEY AUTOINCREMENT"
    db.execute(f"""CREATE TABLE IF NOT EXISTS users (
        id {pk}, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE)""")
    if not db.execute("SELECT id FROM users LIMIT 1", fetch="one"):
        db.execute("INSERT INTO users(name,email) VALUES(?,?)", ("Demo Customer", "demo@example.com"))
        log.info("seeded demo user")

install_common(app, ready_check=db.ping)

@app.route("/")
def index(): return jsonify(service="user-service", endpoints=["/users","/users/<id>","/health","/ready","/metrics","/version"])

@app.route("/users", methods=["GET"])
def list_users(): return jsonify(users=db.execute("SELECT * FROM users ORDER BY id", fetch="all"))

@app.route("/users/<int:uid>")
def get_user(uid):
    row = db.execute("SELECT * FROM users WHERE id=?", (uid,), fetch="one")
    return (jsonify(row), 200) if row else (jsonify(error="user not found"), 404)

@app.route("/users", methods=["POST"])
def create_user():
    d = request.get_json(silent=True) or {}
    name, email = (d.get("name") or "").strip(), (d.get("email") or "").strip().lower()
    if not name or not EMAIL.match(email):
        return jsonify(error="valid name and email are required"), 400
    if db.execute("SELECT id FROM users WHERE email=?", (email,), fetch="one"):
        return jsonify(error="email already registered"), 409
    db.execute("INSERT INTO users(name,email) VALUES(?,?)", (name, email))
    return jsonify(db.execute("SELECT * FROM users WHERE email=?", (email,), fetch="one")), 201

def safe_init_db():
    """Retry init: concurrent gunicorn workers/replicas race CREATE TABLE on fresh DB."""
    import time
    for attempt in range(10):
        try:
            init_db(); return
        except Exception as e:
            log.warning(f"init_db attempt {attempt+1} failed ({e}); retrying")
            time.sleep(2)
    init_db()

if __name__ == "__main__":
    safe_init_db(); app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5003)))
else:
    safe_init_db()
