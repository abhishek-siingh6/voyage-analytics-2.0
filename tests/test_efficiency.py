"""Tests for the all-models ML efficiency endpoint and report."""

import os
import pytest
from api.app import app

REPORT_PATH = "artifacts/all_models_metrics.json"


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


@pytest.mark.skipif(not os.path.exists(REPORT_PATH), reason="Efficiency report not generated")
def test_efficiency_endpoint_returns_200(client):
    resp = client.get("/api/models/efficiency")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["currency"] == "INR"
    assert data["region"] == "India"
    assert "flight_price" in data
    assert "gender_classifier" in data
    assert "hotel_recommender" in data


@pytest.mark.skipif(not os.path.exists(REPORT_PATH), reason="Efficiency report not generated")
def test_efficiency_flight_benchmarks_valid(client):
    data = client.get("/api/models/efficiency").get_json()
    fp = data["flight_price"]
    assert fp["primary_metrics"]["r2"] > 0.9
    assert len(fp["benchmarks"]) >= 3
    for b in fp["benchmarks"]:
        assert "algorithm" in b
        assert "inference_latency_ms" in b
        assert b["inference_latency_ms"] >= 0


@pytest.mark.skipif(not os.path.exists(REPORT_PATH), reason="Efficiency report not generated")
def test_efficiency_gender_and_recommender_valid(client):
    data = client.get("/api/models/efficiency").get_json()
    gc = data["gender_classifier"]
    assert gc["primary_metrics"]["accuracy"] > 0.85
    assert len(gc["confusion_matrix"]) == 3

    hr = data["hotel_recommender"]
    assert hr["n_places"] == 9
    assert hr["primary_metrics"]["place_match_rate"] == 1.0
