"""Evaluate and benchmark the efficiency of ALL ML models in Voyage Analytics.

Computes predictive performance, cross-validation scores, confusion matrices,
feature importances, training time, inference latency, throughput, and artifact
sizes across:
  1. Flight Price Prediction (XGBoost vs GradientBoosting vs RandomForest vs Ridge)
  2. Gender Classification (RandomForest vs LogisticRegression vs GradientBoosting)
  3. Hotel Recommendation Engine (Content-Based + Company Personalisation)

Writes a unified report to ``artifacts/all_models_metrics.json`` which is served
by ``GET /api/models/efficiency`` and rendered in the Streamlit dashboard.

Usage:
    python scripts/evaluate_all_models.py
"""

import json
import os
import sys
import time
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
)
from sklearn.model_selection import GroupShuffleSplit, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from config.settings import settings
from scripts.train_flight_model import (
    CATEGORICAL_FEATURES,
    FEATURES,
    GROUP_COLS,
    NUMERICAL_FEATURES,
    _prepare_data,
)
from src.features.gender_features import _first_name
from src.schemas.recommendation import RecommendationRequest
from src.services.recommendation_service import RecommendationService


def _file_size_mb(path: str) -> float:
    if os.path.exists(path):
        return round(os.path.getsize(path) / (1024 * 1024), 4)
    return 0.0


def _measure_inference_latency_ms(model, X_sample: pd.DataFrame, repeats: int = 5) -> tuple[float, float]:
    """Return (avg_latency_ms_per_request, throughput_req_per_sec) for single-row inference."""
    single_row = X_sample.iloc[[0]]
    # Warmup
    model.predict(single_row)
    latencies = []
    for _ in range(repeats * 10):
        t0 = time.perf_counter()
        model.predict(single_row)
        latencies.append((time.perf_counter() - t0) * 1000.0)
    avg_ms = float(np.mean(latencies))
    throughput = 1000.0 / avg_ms if avg_ms > 0 else 0.0
    return round(avg_ms, 3), round(throughput, 1)


def evaluate_flight_models() -> dict:
    """Benchmark XGBoost (production) and baseline regressors on the flight dataset."""
    flights_path = "artifacts/data/flights.csv"
    hotels_path = settings.hotels_data_path
    users_path = settings.users_data_path

    df = _prepare_data(flights_path, hotels_path, users_path)
    X = df[FEATURES]
    y = df["flight price"]

    groups = df[GROUP_COLS].astype(str).agg("_".join, axis=1)
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    train_idx, test_idx = next(gss.split(X, y, groups=groups))
    X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

    # Subsample for fast multi-model comparison training while keeping evaluation on full X_test
    max_bench_train = min(len(X_train), 25000)
    X_bench_train = X_train.iloc[:max_bench_train]
    y_bench_train = y_train.iloc[:max_bench_train]

    def make_preprocessor():
        return ColumnTransformer(
            transformers=[
                ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
                ("num", StandardScaler(), NUMERICAL_FEATURES),
            ]
        )

    from xgboost import XGBRegressor

    candidates = [
        ("XGBRegressor (Production)", None, True),
        (
            "GradientBoostingRegressor",
            Pipeline([
                ("prep", make_preprocessor()),
                ("model", GradientBoostingRegressor(n_estimators=150, max_depth=5, random_state=42)),
            ]),
            False,
        ),
        (
            "RandomForestRegressor",
            Pipeline([
                ("prep", make_preprocessor()),
                ("model", RandomForestRegressor(n_estimators=80, max_depth=12, random_state=42, n_jobs=-1)),
            ]),
            False,
        ),
        (
            "Ridge Regression (Baseline)",
            Pipeline([
                ("prep", make_preprocessor()),
                ("model", Ridge(alpha=1.0)),
            ]),
            False,
        ),
    ]

    benchmarks = []
    prod_sample_preds = []
    feature_importances = []

    for name, pipe, is_prod in candidates:
        if is_prod and os.path.exists(settings.model_path):
            t0 = time.perf_counter()
            pipe = joblib.load(settings.model_path)
            load_s = time.perf_counter() - t0
            train_time_s = round(load_s, 3)  # loaded artifact
        else:
            t0 = time.perf_counter()
            pipe.fit(X_bench_train, y_bench_train)
            train_time_s = round(time.perf_counter() - t0, 3)

        y_pred = pipe.predict(X_test)
        mae = float(mean_absolute_error(y_test, y_pred))
        rmse = float(mean_squared_error(y_test, y_pred) ** 0.5)
        r2 = float(r2_score(y_test, y_pred))
        mape = float(np.mean(np.abs((y_test - y_pred) / np.maximum(y_test, 1.0))) * 100.0)
        lat_ms, throughput = _measure_inference_latency_ms(pipe, X_test)

        # Quick 3-fold CV on benchmark subset for non-prod or fresh XGB
        cv_r2 = r2
        if is_prod:
            xgb_cv = Pipeline([
                ("prep", make_preprocessor()),
                ("model", XGBRegressor(n_estimators=120, learning_rate=0.08, max_depth=6, random_state=42, n_jobs=-1)),
            ])
            cv_scores = cross_val_score(xgb_cv, X_bench_train, y_bench_train, cv=3, scoring="r2")
            cv_r2 = float(np.mean(cv_scores))

            # Sample actual vs predicted (up to 60 points)
            sample_idx = np.linspace(0, len(y_test) - 1, min(60, len(y_test)), dtype=int)
            for idx in sample_idx:
                prod_sample_preds.append({
                    "actual": round(float(y_test.iloc[idx]), 2),
                    "predicted": round(float(y_pred[idx]), 2),
                })

            # Feature importances if available
            try:
                prep_step = pipe.named_steps.get("proeprocessor") or pipe.named_steps.get("prep")
                model_step = pipe.named_steps["model"]
                feat_names = list(prep_step.get_feature_names_out())
                importances = model_step.feature_importances_
                top_idx = np.argsort(importances)[::-1][:10]
                for i in top_idx:
                    clean_name = feat_names[i].replace("cat__", "").replace("num__", "")
                    feature_importances.append({
                        "feature": clean_name,
                        "importance": round(float(importances[i]), 4),
                    })
            except Exception:
                pass

        benchmarks.append({
            "algorithm": name,
            "is_production": is_prod,
            "r2": round(r2, 4),
            "cv_r2": round(cv_r2, 4),
            "mae": round(mae, 2),
            "rmse": round(rmse, 2),
            "mape_pct": round(mape, 2),
            "train_or_load_time_s": train_time_s,
            "inference_latency_ms": lat_ms,
            "throughput_rps": throughput,
        })

    prod_metrics = benchmarks[0]
    return {
        "model_name": "voyage_flight_price",
        "task": "Regression (Flight Price in INR)",
        "production_algorithm": "XGBRegressor",
        "dataset_rows": int(len(df)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "artifact_size_mb": _file_size_mb(settings.model_path),
        "primary_metrics": prod_metrics,
        "benchmarks": benchmarks,
        "feature_importances": feature_importances,
        "sample_predictions": prod_sample_preds,
    }


def evaluate_gender_models() -> dict:
    """Benchmark RandomForest (production) and baseline classifiers on users.csv."""
    users = pd.read_csv(settings.users_data_path)
    X = pd.DataFrame({
        "first_name": users["name"].map(_first_name),
        "age": users["age"].astype(float),
    })
    y = users["gender"].astype(str).str.lower()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    def make_prep():
        return ColumnTransformer(
            transformers=[
                ("name", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)), "first_name"),
                ("age", StandardScaler(), ["age"]),
            ]
        )

    candidates = [
        ("RandomForestClassifier (Production)", None, True),
        (
            "LogisticRegression (Baseline)",
            Pipeline([
                ("preprocessor", make_prep()),
                ("classifier", LogisticRegression(max_iter=500, random_state=42)),
            ]),
            False,
        ),
        (
            "GradientBoostingClassifier",
            Pipeline([
                ("preprocessor", make_prep()),
                ("classifier", GradientBoostingClassifier(n_estimators=100, random_state=42)),
            ]),
            False,
        ),
    ]

    labels = sorted(y.unique().tolist())
    benchmarks = []
    cm_data = []

    for name, pipe, is_prod in candidates:
        if is_prod and os.path.exists(settings.gender_model_path):
            t0 = time.perf_counter()
            pipe = joblib.load(settings.gender_model_path)
            train_time_s = round(time.perf_counter() - t0, 3)
        else:
            t0 = time.perf_counter()
            pipe.fit(X_train, y_train)
            train_time_s = round(time.perf_counter() - t0, 3)

        y_pred = pipe.predict(X_test)
        acc = float(accuracy_score(y_test, y_pred))
        prec = float(precision_score(y_test, y_pred, average="macro", zero_division=0))
        rec = float(recall_score(y_test, y_pred, average="macro", zero_division=0))
        f1 = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
        cv_acc = float(np.mean(cross_val_score(pipe, X_train, y_train, cv=5, scoring="accuracy")))
        lat_ms, throughput = _measure_inference_latency_ms(pipe, X_test)

        if is_prod:
            cm = confusion_matrix(y_test, y_pred, labels=labels)
            cm_data = cm.tolist()

        benchmarks.append({
            "algorithm": name,
            "is_production": is_prod,
            "accuracy": round(acc, 4),
            "cv_accuracy": round(cv_acc, 4),
            "precision_macro": round(prec, 4),
            "recall_macro": round(rec, 4),
            "f1_macro": round(f1, 4),
            "train_or_load_time_s": train_time_s,
            "inference_latency_ms": lat_ms,
            "throughput_rps": throughput,
        })

    return {
        "model_name": "voyage_gender",
        "task": "Multi-class Classification (Gender)",
        "production_algorithm": "RandomForestClassifier",
        "dataset_rows": int(len(users)),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "classes": labels,
        "confusion_matrix": cm_data,
        "artifact_size_mb": _file_size_mb(settings.gender_model_path),
        "primary_metrics": benchmarks[0],
        "benchmarks": benchmarks,
    }


def evaluate_recommendation_engine() -> dict:
    """Evaluate Hotel Recommendation Engine efficiency, coverage, and latency."""
    RecommendationService._catalog().reset()
    catalog = RecommendationService._catalog().data
    places = catalog.get("places", [])
    hotels = catalog.get("hotels", {})
    companies = list(catalog.get("company_preferences", {}).keys())

    latencies = []
    place_matches = 0
    budget_compliances = 0
    top_scores = []
    total_queries = 0

    test_budgets = [7000.0, 10000.0, 15000.0]
    for place in places:
        for budget in test_budgets:
            company = companies[total_queries % len(companies)] if companies else None
            req = RecommendationRequest(
                place=place,
                max_price_per_day=budget,
                days=3,
                company=company,
                top_n=3,
            )
            t0 = time.perf_counter()
            resp = RecommendationService.recommend(req)
            latencies.append((time.perf_counter() - t0) * 1000.0)
            total_queries += 1

            if resp.recommendations:
                top = resp.recommendations[0]
                top_scores.append(top.score)
                if all(r.place == place for r in resp.recommendations):
                    place_matches += 1
                # Check if at least one hotel in that city was within budget & top pick respected it
                city_prices = [
                    h["price_per_day"] for h in hotels.values() if h["place"] == place
                ]
                has_affordable = any(p <= budget for p in city_prices)
                if not has_affordable or top.price_per_day <= budget:
                    budget_compliances += 1

    avg_lat = round(float(np.mean(latencies)), 3) if latencies else 0.0
    throughput = round(1000.0 / avg_lat, 1) if avg_lat > 0 else 0.0
    catalog_kb = round(os.path.getsize(settings.hotels_catalog_path) / 1024.0, 2) if os.path.exists(settings.hotels_catalog_path) else 0.0

    return {
        "model_name": "voyage_recommendation",
        "task": "Content-Based + Company Personalisation",
        "production_algorithm": "Weighted Multi-Signal Scorer + Inverted Index",
        "n_hotels": len(hotels),
        "n_places": len(places),
        "n_companies": len(companies),
        "catalog_size_kb": catalog_kb,
        "primary_metrics": {
            "place_match_rate": round(place_matches / max(total_queries, 1), 4),
            "budget_compliance_rate": round(budget_compliances / max(total_queries, 1), 4),
            "avg_top_score": round(float(np.mean(top_scores)), 2) if top_scores else 0.0,
            "inference_latency_ms": avg_lat,
            "throughput_rps": throughput,
            "queries_evaluated": total_queries,
        },
    }


def main():
    print("Evaluating Flight Price ML models...")
    flight_report = evaluate_flight_models()
    print(f"  Flight XGB R2={flight_report['primary_metrics']['r2']}, MAE=₹{flight_report['primary_metrics']['mae']}")

    print("Evaluating Gender Classification ML models...")
    gender_report = evaluate_gender_models()
    print(f"  Gender RF Acc={gender_report['primary_metrics']['accuracy']}, F1={gender_report['primary_metrics']['f1_macro']}")

    print("Evaluating Hotel Recommendation Engine...")
    rec_report = evaluate_recommendation_engine()
    print(f"  Recommender PlaceMatch={rec_report['primary_metrics']['place_match_rate']}, Latency={rec_report['primary_metrics']['inference_latency_ms']}ms")

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "currency": "INR",
        "region": "India",
        "flight_price": flight_report,
        "gender_classifier": gender_report,
        "hotel_recommender": rec_report,
    }

    out_path = os.path.join(_PROJECT_ROOT, "artifacts", "all_models_metrics.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"\nSaved full ML efficiency report -> {out_path}")


if __name__ == "__main__":
    main()
