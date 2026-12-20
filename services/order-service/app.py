"""Order Service - places orders. Calls product-service to reserve stock
(inter-service communication) and user-service to validate the customer."""
import os, requests
from flask import Flask, request, jsonify
from common import DB, install_common, log

db = DB("orders.db")
app = Flask(__name__)
PRODUCT_URL = os.environ.get("PRODUCT_SERVICE_URL", "http://localhost:5001")
USER_URL = os.environ.get("USER_SERVICE_URL", "http://localhost:5003")
TIMEOUT = float(os.environ.get("DOWNSTREAM_TIMEOUT", "3"))

def init_db():
    pk = "SERIAL PRIMARY KEY" if db.pg else "INTEGER PRIMARY KEY AUTOINCREMENT"
    db.execute(f"""CREATE TABLE IF NOT EXISTS orders (
        id {pk}, user_id INTEGER NOT NULL, product_id INTEGER NOT NULL,
        product_name TEXT DEFAULT '', quantity INTEGER NOT NULL,
        total_price REAL NOT NULL, status TEXT NOT NULL DEFAULT 'CONFIRMED')""")

install_common(app, ready_check=db.ping)

@app.route("/")
def index(): return jsonify(service="order-service", endpoints=["/orders","/orders/<id>","/health","/ready","/metrics","/version"])

@app.route("/orders", methods=["GET"])
def list_orders(): return jsonify(orders=db.execute("SELECT * FROM orders ORDER BY id DESC", fetch="all"))

@app.route("/orders/<int:oid>")
def get_order(oid):
    row = db.execute("SELECT * FROM orders WHERE id=?", (oid,), fetch="one")
    return (jsonify(row), 200) if row else (jsonify(error="order not found"), 404)

@app.route("/orders", methods=["POST"])
def create_order():
    d = request.get_json(silent=True) or {}
    try:
        user_id, product_id, qty = int(d["user_id"]), int(d["product_id"]), int(d.get("quantity", 1))
        if qty <= 0: raise ValueError
    except (KeyError, TypeError, ValueError):
        return jsonify(error="user_id, product_id and positive quantity are required"), 400
    # 1) validate customer via user-service
    try:
        u = requests.get(f"{USER_URL}/users/{user_id}", timeout=TIMEOUT)
    except requests.RequestException as e:
        log.error(f"user-service unreachable: {e}")
        return jsonify(error="user-service unavailable"), 503
    if u.status_code == 404: return jsonify(error="user not found"), 404
    if u.status_code != 200: return jsonify(error="user-service error"), 502
    # 2) reserve stock via product-service (atomic decrement there)
    try:
        r = requests.post(f"{PRODUCT_URL}/products/{product_id}/reserve",
                          json={"quantity": qty}, timeout=TIMEOUT)
    except requests.RequestException as e:
        log.error(f"product-service unreachable: {e}")
        return jsonify(error="product-service unavailable"), 503
    if r.status_code == 404: return jsonify(error="product not found"), 404
    if r.status_code == 409: return jsonify(r.json()), 409
    if r.status_code != 200: return jsonify(error="product-service error"), 502
    product = r.json()["product"]
    total = round(product["price"] * qty, 2)
    db.execute("""INSERT INTO orders(user_id,product_id,product_name,quantity,total_price,status)
                  VALUES(?,?,?,?,?,'CONFIRMED')""",
               (user_id, product_id, product["name"], qty, total))
    row = db.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 1", fetch="one")
    log.info(f"order {row['id']} confirmed: {qty} x {product['name']} = {total}")
    return jsonify(row), 201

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
    safe_init_db(); app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5002)))
else:
    safe_init_db()
