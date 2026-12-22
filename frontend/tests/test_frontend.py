"""Unit tests for the frontend. They do not need the backend running."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import app, BACKEND_URL  # noqa: E402

client = app.test_client()


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.data == b"OK"


def test_backend_url_is_configured():
    assert BACKEND_URL.startswith("http://")


def test_templates_exist():
    folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates")
    assert os.path.exists(os.path.join(folder, "index.html"))
    assert os.path.exists(os.path.join(folder, "edit.html"))