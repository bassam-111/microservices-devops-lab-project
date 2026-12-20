def test_health_and_seed_user(client):
    assert client.get("/health").json["status"] == "ok"
    users = client.get("/users").json["users"]
    assert any(u["email"] == "demo@example.com" for u in users)

def test_get_user_and_404(client):
    assert client.get("/users/1").status_code == 200
    assert client.get("/users/99999").status_code == 404

def test_create_user_validation_and_duplicate(client):
    assert client.post("/users", json={"name": "A", "email": "not-an-email"}).status_code == 400
    r = client.post("/users", json={"name": "Ali Raza", "email": "ali@example.com"})
    assert r.status_code == 201
    assert client.post("/users", json={"name": "Ali Again", "email": "ali@example.com"}).status_code == 409

def test_metrics(client):
    assert "http_requests_total" in client.get("/metrics").get_data(as_text=True)
