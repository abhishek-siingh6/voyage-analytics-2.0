"""Validation tests for the Indian travel datasets and dashboard syntax."""

import ast
import os
import pandas as pd
import pytest


INDIAN_CITIES = {
    "Mumbai (MH)", "Delhi (DL)", "Bengaluru (KA)", "Hyderabad (TS)",
    "Chennai (TN)", "Kolkata (WB)", "Pune (MH)", "Jaipur (RJ)", "Goa (GA)",
}
INDIAN_AIRLINES = {"IndiGo", "Air India", "Vistara", "Akasa Air", "SpiceJet"}


def test_flights_dataset_is_indian():
    assert os.path.exists("artifacts/data/flights.csv")
    df = pd.read_csv("artifacts/data/flights.csv")
    assert len(df) > 10000
    assert df.isna().sum().sum() == 0
    assert set(df["from"].unique()) == INDIAN_CITIES
    assert set(df["to"].unique()) == INDIAN_CITIES
    assert set(df["agency"].unique()) == INDIAN_AIRLINES
    assert (df["price"] >= 1500).all()


def test_hotels_dataset_is_indian():
    assert os.path.exists("artifacts/data/hotels.csv")
    df = pd.read_csv("artifacts/data/hotels.csv")
    assert len(df) > 5000
    assert df.isna().sum().sum() == 0
    assert set(df["place"].unique()) == INDIAN_CITIES
    assert (df["price"] >= 3000).all()


def test_users_dataset_is_indian():
    assert os.path.exists("artifacts/data/users.csv")
    df = pd.read_csv("artifacts/data/users.csv")
    assert len(df) >= 1000
    assert df.isna().sum().sum() == 0
    assert set(df["gender"].unique()) == {"male", "female", "none"}


def test_dashboard_compiles_cleanly():
    with open("dashboard/app.py", encoding="utf-8") as f:
        source = f.read()
    ast.parse(source)
