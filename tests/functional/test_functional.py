"""End-to-end user workflows through the real UI (rubric stage 5)."""
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def wait_id(driver, element_id, timeout=10):
    return WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.ID, element_id)))

def test_homepage_loads(driver, base_url):
    driver.get(base_url)
    assert "ShopMicro" in driver.title
    assert wait_id(driver, "page-title").text == "ShopMicro"

def test_product_list_shows_seeded_products(driver, base_url):
    driver.get(base_url)
    wait_id(driver, "product-list")
    names = [e.text for e in driver.find_elements(By.CLASS_NAME, "product-name")]
    assert len(names) >= 5
    assert "Wireless Mouse" in names

def test_search_filters_products(driver, base_url):
    driver.get(base_url)
    wait_id(driver, "search-input").send_keys("keyboard")
    driver.find_element(By.ID, "search-button").click()
    wait_id(driver, "product-list")
    names = [e.text for e in driver.find_elements(By.CLASS_NAME, "product-name")]
    assert names and all("keyboard" in n.lower() for n in names)

def test_add_product_workflow(driver, base_url):
    unique = f"Selenium Widget {int(time.time())}"
    driver.get(base_url)
    wait_id(driver, "new-product-name").send_keys(unique)
    driver.find_element(By.ID, "new-product-description").send_keys("Added by Selenium")
    driver.find_element(By.ID, "new-product-price").send_keys("1234")
    driver.find_element(By.ID, "new-product-stock").clear()
    driver.find_element(By.ID, "new-product-stock").send_keys("9")
    driver.find_element(By.ID, "add-product-button").click()
    wait_id(driver, "product-list")
    names = [e.text for e in driver.find_elements(By.CLASS_NAME, "product-name")]
    assert unique in names

def test_place_order_end_to_end(driver, base_url):
    driver.get(base_url)
    wait_id(driver, "order-btn-1").click()
    confirmation = wait_id(driver, "order-confirmation")
    assert "Order Confirmed" in confirmation.text
    assert driver.find_element(By.ID, "confirmed-order-status").text == "CONFIRMED"
    order_id = driver.find_element(By.ID, "confirmed-order-id").text
    assert order_id.isdigit()

def test_orders_page_lists_orders(driver, base_url):
    driver.get(base_url + "/orders")
    wait_id(driver, "orders-heading")
    assert driver.find_elements(By.CLASS_NAME, "order-card")

def test_service_health_page(driver, base_url):
    driver.get(base_url + "/service-health")
    wait_id(driver, "health-heading")
    for svc in ["frontend", "product-service", "order-service", "user-service"]:
        assert "ok" in driver.find_element(By.ID, f"health-{svc}").text
