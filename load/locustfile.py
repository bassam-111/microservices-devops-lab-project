"""Locust workload (rubric 7c alternative):  locust -f load/locustfile.py --host http://localhost:5000"""
from locust import HttpUser, task, between

class ShopperUser(HttpUser):
    wait_time = between(0.5, 2)
    @task(5)
    def browse_products(self):
        self.client.get("/", name="GET / (product list)")
    @task(2)
    def search(self):
        self.client.get("/?q=mouse", name="GET /?q=mouse (search)")
    @task(1)
    def view_orders(self):
        self.client.get("/orders", name="GET /orders")
    @task(1)
    def health(self):
        self.client.get("/health", name="GET /health")
