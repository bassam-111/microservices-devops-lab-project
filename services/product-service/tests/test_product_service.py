def test_health_ready_version(client):
    assert client.get("/health").json["status"] == "ok"
    assert client.get("/ready").status_code == 200
    assert client.get("/version").json["version"]

def test_seeded_products_listed(client):
    products = client.get("/products").json["products"]
    assert len(products) >= 5
    assert any(p["name"] == "Wireless Mouse" for p in products)

def test_get_product_and_404(client):
    assert client.get("/products/1").status_code == 200
    assert client.get("/products/99999").status_code == 404

def test_create_product_validation(client):
    assert client.post("/products", json={"name": "X"}).status_code == 400
    assert client.post("/products", json={"name": "X", "price": -5}).status_code == 400
    r = client.post("/products", json={"name": "Test Widget", "price": 999, "stock": 7})
    assert r.status_code == 201 and r.json["stock"] == 7

def test_search(client):
    r = client.get("/products/search?q=mouse")
    assert r.json["count"] >= 1
    assert client.get("/products/search").status_code == 400
    assert client.get("/products/search?q=zzzznope").json["count"] == 0

def test_reserve_decrements_stock_and_blocks_oversell(client):
    before = client.get("/products/1").json["stock"]
    r = client.post("/products/1/reserve", json={"quantity": 2})
    assert r.status_code == 200 and r.json["product"]["stock"] == before - 2
    assert client.post("/products/1/reserve", json={"quantity": 100000}).status_code == 409
    assert client.post("/products/99999/reserve", json={"quantity": 1}).status_code == 404
    assert client.post("/products/1/reserve", json={"quantity": 0}).status_code == 400

def test_metrics_exposed(client):
    client.get("/products")
    body = client.get("/metrics").get_data(as_text=True)
    assert "http_requests_total" in body and "http_request_duration_seconds_bucket" in body
