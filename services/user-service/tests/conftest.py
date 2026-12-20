import os, sys, tempfile
# Isolated throwaway SQLite DB per test session, set BEFORE importing the app.
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "test.db")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest
@pytest.fixture()
def client():
    import app as svc
    svc.app.config.update(TESTING=True)
    return svc.app.test_client()
