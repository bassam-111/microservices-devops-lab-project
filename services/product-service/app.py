"""Product Service - catalogue + stock. Owns the `products` table."""
import os
from flask import Flask, request, jsonify
from common import DB, install_common, log

db = DB("products.db")
app = Flask(__name__)

def init_db():
    pk = "SERIAL PRIMARY KEY" if db.pg else "INTEGER PRIMARY KEY AUTOINCREMENT"
    db.execute(f"""CREATE TABLE IF NOT EXISTS products (
        id {pk}, name TEXT NOT NULL, description TEXT DEFAULT '',
        price REAL NOT NULL, stock INTEGER NOT NULL DEFAULT 0)""")
    if not db.execute("SELECT id FROM products LIMIT 1", fetch="one"):
        for name, desc, price, stock in [
            ("Wireless Mouse", "2.4GHz ergonomic mouse", 2499, 50),
            ("Mechanical Keyboard", "Hot-swappable RGB keyboard", 8999, 30),
            ("USB-C Hub", "7-in-1 USB-C hub with HDMI", 5499, 40),
            ("Laptop Stand", "Aluminium adjustable stand", 3999, 25),
            ("Noise-Cancelling Headphones", "Bluetooth ANC headphones", 14999, 15)]:
            db.execute("INSERT INTO products(name,description,price,stock) VALUES(?,?,?,?)",
                       (name, desc, price, stock))
        log.info("seeded 5 products")

install_common(app, ready_check=db.ping)

@app.route("/")
def index(): return jsonify(service="product-service", endpoints=["/products","/products/<id>","/products/search?q=","/health","/ready","/metrics","/version"])

@app.route("/products", methods=["GET"])
def list_products():
    return jsonify(products=db.execute("SELECT * FROM products ORDER BY id", fetch="all"))

@app.route("/products/search")
def search():
    q = (request.args.get("q") or "").strip()
    if not q: return jsonify(error="query parameter q is required"), 400
    rows = db.execute("SELECT * FROM products WHERE LOWER(name) LIKE ? ORDER BY id",
                      (f"%{q.lower()}%",), fetch="all")
    return jsonify(products=rows, query=q, count=len(rows))

@app.route("/products/<int:pid>")
def get_product(pid):
    row = db.execute("SELECT * FROM products WHERE id=?", (pid,), fetch="one")
    return (jsonify(row), 200) if row else (jsonify(error="product not found"), 404)

@app.route("/products", methods=["POST"])
def create_product():
    d = request.get_json(silent=True) or {}
    name, price = (d.get("name") or "").strip(), d.get("price")
    if not name or price is None:
        return jsonify(error="name and price are required"), 400
    try:
        price = float(price); stock = int(d.get("stock", 0))
        if price < 0 or stock < 0: raise ValueError
    except (TypeError, ValueError):
        return jsonify(error="price and stock must be non-negative numbers"), 400
    db.execute("INSERT INTO products(name,description,price,stock) VALUES(?,?,?,?)",
               (name, d.get("description",""), price, stock))
    row = db.execute("SELECT * FROM products WHERE name=? ORDER BY id DESC LIMIT 1", (name,), fetch="one")
    return jsonify(row), 201

@app.route("/products/<int:pid>/reserve", methods=["POST"])
def reserve(pid):
    """Atomically decrement stock for an order (called by order-service)."""
    qty = int((request.get_json(silent=True) or {}).get("quantity", 1))
    if qty <= 0: return jsonify(error="quantity must be positive"), 400
    row = db.execute("SELECT * FROM products WHERE id=?", (pid,), fetch="one")
    if not row: return jsonify(error="product not found"), 404
    if row["stock"] < qty:
        return jsonify(error="insufficient stock", available=row["stock"]), 409
    db.execute("UPDATE products SET stock = stock - ? WHERE id=? AND stock >= ?", (qty, pid, qty))
    row = db.execute("SELECT * FROM products WHERE id=?", (pid,), fetch="one")
    return jsonify(product=row, reserved=qty)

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
    safe_init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5001)))
else:
    safe_init_db()
