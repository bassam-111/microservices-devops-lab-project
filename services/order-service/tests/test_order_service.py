import app as svc

class FakeResp:
    def __init__(self, code, payload): self.status_code, self._p = code, payload
    def json(self): return self._p

def mock_downstream(monkeypatch, user_code=200, product_code=200):
    def fake_get(url, timeout=None):
        return FakeResp(user_code, {"id": 1, "name": "Demo"} if user_code == 200 else {"error": "user not found"})
    def fake_post(url, json=None, timeout=None):
        if product_code == 200:
            return FakeResp(200, {"product": {"id": 1, "name": "Wireless Mouse", "price": 2499, "stock": 48}, "reserved": json["quantity"]})
        return FakeResp(product_code, {"error": "insufficient stock" if product_code == 409 else "product not found"})
    monkeypatch.setattr(svc.requests, "get", fake_get)
    monkeypatch.setattr(svc.requests, "post", fake_post)

def test_health(client):
    assert client.get("/health").json["status"] == "ok"
    assert client.get("/ready").status_code == 200

def test_create_order_happy_path(client, monkeypatch):
    mock_downstream(monkeypatch)
    r = client.post("/orders", json={"user_id": 1, "product_id": 1, "quantity": 2})
    assert r.status_code == 201
    assert r.json["total_price"] == 4998 and r.json["status"] == "CONFIRMED"
    assert client.get(f"/orders/{r.json['id']}").status_code == 200
    assert len(client.get("/orders").json["orders"]) >= 1

def test_create_order_validation(client):
    assert client.post("/orders", json={"user_id": 1}).status_code == 400
    assert client.post("/orders", json={"user_id": 1, "product_id": 1, "quantity": 0}).status_code == 400

def test_unknown_user_and_product(client, monkeypatch):
    mock_downstream(monkeypatch, user_code=404)
    assert client.post("/orders", json={"user_id": 99, "product_id": 1}).status_code == 404
    mock_downstream(monkeypatch, product_code=404)
    assert client.post("/orders", json={"user_id": 1, "product_id": 99}).status_code == 404

def test_insufficient_stock_propagates_409(client, monkeypatch):
    mock_downstream(monkeypatch, product_code=409)
    assert client.post("/orders", json={"user_id": 1, "product_id": 1, "quantity": 999}).status_code == 409

def test_downstream_outage_returns_503(client, monkeypatch):
    def boom(url, timeout=None): raise svc.requests.ConnectionError("down")
    monkeypatch.setattr(svc.requests, "get", boom)
    assert client.post("/orders", json={"user_id": 1, "product_id": 1}).status_code == 503

def test_order_404_and_metrics(client):
    assert client.get("/orders/99999").status_code == 404
    assert "http_requests_total" in client.get("/metrics").get_data(as_text=True)
