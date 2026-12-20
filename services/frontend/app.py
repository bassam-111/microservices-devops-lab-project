"""Frontend - server-rendered web UI. Talks to product/order/user services.
Stable element IDs are the Selenium contract (see tests/functional)."""
import os, requests
from flask import Flask, request, redirect, url_for, render_template_string
from common import install_common, log

app = Flask(__name__)
PRODUCT_URL = os.environ.get("PRODUCT_SERVICE_URL", "http://localhost:5001")
ORDER_URL = os.environ.get("ORDER_SERVICE_URL", "http://localhost:5002")
USER_URL = os.environ.get("USER_SERVICE_URL", "http://localhost:5003")
VERSION = os.environ.get("APP_VERSION", "1.0.0")
install_common(app)

PAGE = """<!doctype html><html><head><title>ShopMicro - Microservices Store</title>
<style>body{font-family:Arial,sans-serif;margin:40px;background:#f6f7fb;color:#1c2430}
.card{background:#fff;border:1px solid #dde2ea;border-radius:10px;padding:18px;margin:12px 0}
h1{color:#1450b4}button{background:#1450b4;color:#fff;border:0;padding:9px 16px;border-radius:6px;cursor:pointer}
input,select{padding:8px;margin:4px;border:1px solid #c6cedb;border-radius:6px}
.badge{background:#e3ecfd;color:#1450b4;padding:2px 8px;border-radius:10px;font-size:12px}</style></head>
<body><h1 id="page-title">ShopMicro</h1>
<p>Automated, scalable, resilient microservices store <span class="badge" id="app-version">v{{version}}</span></p>
<nav><a href="/">Home</a> | <a href="/orders">Orders</a> | <a href="/service-health">Service Health</a></nav>
{% if message %}<div class="card" id="flash-message">{{message}}</div>{% endif %}
{{body|safe}}</body></html>"""

def call(method, url, **kw):
    try:
        r = requests.request(method, url, timeout=3, **kw)
        return r.status_code, (r.json() if r.headers.get("content-type","").startswith("application/json") else {})
    except requests.RequestException as e:
        log.error(f"downstream {url} failed: {e}"); return 503, {"error": "service unavailable"}

def render(body, message=None):
    return render_template_string(PAGE, body=body, message=message, version=VERSION)

@app.route("/")
def home():
    q = request.args.get("q", "")
    if q:
        _, data = call("GET", f"{PRODUCT_URL}/products/search", params={"q": q})
    else:
        _, data = call("GET", f"{PRODUCT_URL}/products")
    products = data.get("products", [])
    rows = "".join(
        f'<div class="card product-card"><h3 class="product-name">{p["name"]}</h3>'
        f'<p>{p.get("description","")}</p><p>Price: PKR {p["price"]} | Stock: '
        f'<span class="product-stock">{p["stock"]}</span></p>'
        f'<form method="post" action="/order"><input type="hidden" name="product_id" value="{p["id"]}">'
        f'<label>Qty <input type="number" name="quantity" value="1" min="1"></label>'
        f'<button type="submit" class="order-button" id="order-btn-{p["id"]}">Place Order</button></form></div>'
        for p in products) or '<div class="card" id="no-products">No products found.</div>'
    body = f"""
    <div class="card"><h2>Search products</h2>
      <form method="get" action="/"><input id="search-input" name="q" value="{q}" placeholder="Search...">
      <button id="search-button" type="submit">Search</button></form></div>
    <h2 id="product-list-heading">Products</h2><div id="product-list">{rows}</div>
    <div class="card"><h2>Add a product</h2>
      <form method="post" action="/add-product">
        <input id="new-product-name" name="name" placeholder="Name" required>
        <input id="new-product-description" name="description" placeholder="Description">
        <input id="new-product-price" name="price" type="number" step="0.01" placeholder="Price" required>
        <input id="new-product-stock" name="stock" type="number" placeholder="Stock" value="10">
        <button id="add-product-button" type="submit">Add Product</button></form></div>"""
    return render(body, request.args.get("message"))

@app.route("/add-product", methods=["POST"])
def add_product():
    status, data = call("POST", f"{PRODUCT_URL}/products", json={
        "name": request.form.get("name"), "description": request.form.get("description",""),
        "price": request.form.get("price"), "stock": request.form.get("stock", 0)})
    msg = f'Product "{data.get("name")}" added successfully.' if status == 201 else f'Error: {data.get("error","could not add product")}'
    return redirect(url_for("home", message=msg))

@app.route("/order", methods=["POST"])
def place_order():
    status, data = call("POST", f"{ORDER_URL}/orders", json={
        "user_id": 1, "product_id": int(request.form["product_id"]),
        "quantity": int(request.form.get("quantity", 1))})
    if status == 201:
        body = f"""<div class="card" id="order-confirmation"><h2>Order Confirmed</h2>
        <p>Order ID: <span id="confirmed-order-id">{data["id"]}</span></p>
        <p>{data["quantity"]} x {data["product_name"]} - Total: PKR {data["total_price"]}</p>
        <p>Status: <span id="confirmed-order-status">{data["status"]}</span></p>
        <a href="/">Continue shopping</a></div>"""
        return render(body)
    return render(f'<div class="card" id="order-error">Order failed: {data.get("error","unknown error")}</div>')

@app.route("/orders")
def orders():
    _, data = call("GET", f"{ORDER_URL}/orders")
    rows = "".join(f'<div class="card order-card">#{o["id"]} - {o["quantity"]} x {o["product_name"]} '
                   f'- PKR {o["total_price"]} - {o["status"]}</div>' for o in data.get("orders", [])) \
           or '<div class="card" id="no-orders">No orders yet.</div>'
    return render(f'<h2 id="orders-heading">Orders</h2><div id="order-list">{rows}</div>')

@app.route("/service-health")
def service_health():
    parts = []
    for name, url in [("frontend", None), ("product-service", PRODUCT_URL),
                      ("order-service", ORDER_URL), ("user-service", USER_URL)]:
        if url is None: status = "ok"
        else:
            code, data = call("GET", f"{url}/health"); status = data.get("status", "down") if code == 200 else "down"
        parts.append(f'<div class="card service-status" id="health-{name}">{name}: <b>{status}</b></div>')
    return render('<h2 id="health-heading">Service Health</h2>' + "".join(parts))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
