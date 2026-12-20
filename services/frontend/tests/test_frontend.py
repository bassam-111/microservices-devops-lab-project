import app as svc

PRODUCTS = [{"id": 1, "name": "Wireless Mouse", "description": "2.4GHz", "price": 2499, "stock": 50}]

def mock_call(monkeypatch, order_status=201):
    def fake(method, url, **kw):
        if url.endswith("/products") and method == "GET": return 200, {"products": PRODUCTS}
        if "/products/search" in url: return 200, {"products": PRODUCTS, "count": 1}
        if url.endswith("/products") and method == "POST": return 201, {"name": kw["json"]["name"]}
        if url.endswith("/orders") and method == "POST":
            return order_status, ({"id": 7, "quantity": 1, "product_name": "Wireless Mouse",
                                   "total_price": 2499, "status": "CONFIRMED"}
                                  if order_status == 201 else {"error": "insufficient stock"})
        if url.endswith("/orders"): return 200, {"orders": []}
        if url.endswith("/health"): return 200, {"status": "ok"}
        return 404, {}
    monkeypatch.setattr(svc, "call", fake)

def test_homepage_lists_products_with_selenium_ids(client, monkeypatch):
    mock_call(monkeypatch)
    html = client.get("/").get_data(as_text=True)
    assert 'id="page-title"' in html and "Wireless Mouse" in html
    assert 'id="search-input"' in html and 'id="add-product-button"' in html
    assert 'id="order-btn-1"' in html

def test_search(client, monkeypatch):
    mock_call(monkeypatch)
    assert "Wireless Mouse" in client.get("/?q=mouse").get_data(as_text=True)

def test_add_product_redirects_with_message(client, monkeypatch):
    mock_call(monkeypatch)
    r = client.post("/add-product", data={"name": "New Thing", "price": "100", "stock": "3"})
    assert r.status_code == 302 and "added" in r.headers["Location"]

def test_place_order_confirmation(client, monkeypatch):
    mock_call(monkeypatch)
    html = client.post("/order", data={"product_id": "1", "quantity": "1"}).get_data(as_text=True)
    assert 'id="order-confirmation"' in html and 'id="confirmed-order-id">7<' in html

def test_place_order_failure_shows_error(client, monkeypatch):
    mock_call(monkeypatch, order_status=409)
    assert 'id="order-error"' in client.post("/order", data={"product_id": "1"}).get_data(as_text=True)

def test_health_page_and_metrics(client, monkeypatch):
    mock_call(monkeypatch)
    html = client.get("/service-health").get_data(as_text=True)
    assert 'id="health-product-service"' in html
    assert client.get("/health").json["status"] == "ok"
    assert "http_requests_total" in client.get("/metrics").get_data(as_text=True)
