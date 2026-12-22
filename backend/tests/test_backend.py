"""Unit tests for the backend. They do not need a database."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import app, validate  # noqa: E402

client = app.test_client()


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_options_endpoint():
    data = client.get("/api/options").get_json()
    assert "DevOps" in data["courses"]
    assert "Bug" in data["categories"]


def test_validate_accepts_good_input():
    assert validate("Noor", "Great course!", "Praise", "DevOps", 5) is None


def test_validate_rejects_empty_input():
    assert "required" in validate("", "", "Bug", "DevOps", 3)


def test_validate_rejects_bad_rating():
    assert validate("Noor", "Hello there", "Bug", "DevOps", 9) is not None


def test_create_rejects_invalid_json_without_touching_db():
    resp = client.post("/api/feedback", json={"name": "", "message": ""})
    assert resp.status_code == 400
    assert "required" in resp.get_json()["error"]