"""Selenium fixtures: headless Chrome, screenshot-on-failure (rubric 5d)."""
import os
import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

BASE_URL = os.environ.get("BASE_URL", "http://localhost:5000")
SCREENSHOT_DIR = os.environ.get("SCREENSHOT_DIR", "screenshots")

@pytest.fixture(scope="session")
def base_url():
    return BASE_URL

@pytest.fixture()
def driver(request):
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1280,900")
    drv = webdriver.Chrome(options=opts)
    drv.implicitly_wait(5)
    yield drv
    # Capture a screenshot if the test failed (debugging evidence).
    rep = getattr(request.node, "rep_call", None)
    if rep is not None and rep.failed:
        os.makedirs(SCREENSHOT_DIR, exist_ok=True)
        path = os.path.join(SCREENSHOT_DIR, f"FAILED-{request.node.name}.png")
        drv.save_screenshot(path)
        print(f"Screenshot saved: {path}")
    drv.quit()

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, "rep_" + rep.when, rep)
