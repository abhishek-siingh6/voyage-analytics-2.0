"""Tests for Indian city location search and fuzzy matching."""

import pytest
from api.app import app
from src.services.location_search_service import reset_location_search_service


@pytest.fixture
def client():
    reset_location_search_service()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client
    reset_location_search_service()


def test_search_exact_indian_city(client):
    resp = client.get("/api/recommend/places/search?q=Mumbai")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["found"] is True
    assert "Mumbai (MH)" in data["matches"]


def test_search_fuzzy_typo_indian_city(client):
    resp = client.get("/api/recommend/places/search?q=Mumbay")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["found"] is True
    assert "Mumbai (MH)" in data["matches"]


def test_search_missing_query_returns_400(client):
    resp = client.get("/api/recommend/places/search")
    assert resp.status_code == 400
