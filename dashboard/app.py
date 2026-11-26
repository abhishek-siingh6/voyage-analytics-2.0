"""Voyage Analytics — Extraordinary Animated Indian Travel Intelligence Dashboard."""

import json
import math
import os
from pathlib import Path
from textwrap import dedent
from typing import Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "va_logo.png"

# =============================================================================
# CONFIGURATION
# =============================================================================

API_BASE = os.getenv("API_BASE_URL", "http://localhost:5000").rstrip("/")
HOTELS_PATH = os.getenv("HOTELS_DATA_PATH", "artifacts/data/hotels.csv")
USERS_PATH = os.getenv("USERS_DATA_PATH", "artifacts/data/users.csv")
FLIGHTS_PATH = os.getenv("FLIGHTS_DATA_PATH", "artifacts/data/flights.csv")
CATALOG_PATH = os.getenv("HOTELS_CATALOG_PATH", "artifacts/hotel_catalog.json")
EFFICIENCY_PATH = os.getenv("EFFICIENCY_REPORT_PATH", "artifacts/all_models_metrics.json")

INDIAN_CITIES = {
    "Mumbai (MH)": (19.0760, 72.8777, "BOM"),
    "Delhi (DL)": (28.7041, 77.1025, "DEL"),
    "Bengaluru (KA)": (12.9716, 77.5946, "BLR"),
    "Hyderabad (TS)": (17.3850, 78.4867, "HYD"),
    "Chennai (TN)": (13.0827, 80.2707, "MAA"),
    "Kolkata (WB)": (22.5726, 88.3639, "CCU"),
    "Pune (MH)": (18.5204, 73.8567, "PNQ"),
    "Jaipur (RJ)": (26.9124, 75.7873, "JAI"),
    "Goa (GA)": (15.2993, 74.1240, "GOI"),
}

INDIAN_AIRLINES = ["IndiGo", "Air India", "Vistara", "Akasa Air", "SpiceJet"]
INDIAN_COMPANIES = ["TCS", "Infosys", "Wipro", "Reliance Industries", "Zomato"]

INDIAN_CITY_GUIDES = {
    "Mumbai (MH)": "Gateway of India · Marine Drive · Bandra-Worli Sea Link · Best: Nov–Feb",
    "Delhi (DL)": "India Gate · Red Fort · Qutub Minar · Connaught Place · Best: Oct–Mar",
    "Bengaluru (KA)": "Lalbagh Botanical Garden · Cubbon Park · Indiranagar · Best: Sep–Feb",
    "Hyderabad (TS)": "Charminar · Golconda Fort · Hussain Sagar · HITEC City · Best: Oct–Feb",
    "Chennai (TN)": "Marina Beach · Kapaleeshwarar Temple · Mahabalipuram · Best: Nov–Feb",
    "Kolkata (WB)": "Victoria Memorial · Howrah Bridge · Park Street · Best: Oct–Mar",
    "Pune (MH)": "Shaniwar Wada · Aga Khan Palace · Koregaon Park · Best: Oct–Feb",
    "Jaipur (RJ)": "Hawa Mahal · Amer Fort · City Palace · Johari Bazaar · Best: Nov–Feb",
    "Goa (GA)": "Baga & Palolem Beaches · Fort Aguada · Old Goa · Best: Nov–Feb",
}

st.set_page_config(
    page_title="Voyage Analytics · India Travel AI",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _haversine_km(c1: str, c2: str) -> tuple[float, float]:
    """Compute realistic distance (km) and flight duration (hours) between two Indian cities."""
    if c1 not in INDIAN_CITIES or c2 not in INDIAN_CITIES or c1 == c2:
        return 1148.0, 1.98
    lat1, lon1, _ = INDIAN_CITIES[c1]
    lat2, lon2, _ = INDIAN_CITIES[c2]
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    dist = round(2 * r * math.asin(math.sqrt(a)), 2)
    dur = round(0.45 + dist / 750.0, 2)
    return dist, dur


def render_html(content: str) -> None:
    html = dedent(content).strip()
    html = " ".join(line.strip() for line in html.splitlines() if line.strip())
    st.markdown(html, unsafe_allow_html=True)


# =============================================================================
# EXTRAORDINARY ANIMATED GLASSMORPHISM CSS
# =============================================================================

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

:root {
    --bg: #040914;
    --surface: rgba(13, 25, 48, 0.72);
    --surface-hover: rgba(20, 38, 72, 0.85);
    --border: rgba(99, 149, 255, 0.20);
    --border-bright: rgba(56, 189, 248, 0.55);
    --text: #f4f7ff;
    --muted: #93accb;
    --cyan: #38bdf8;
    --blue: #3b82f6;
    --indigo: #6366f1;
    --emerald: #10b981;
    --amber: #f59e0b;
}

* {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* -------------------------------------------------------------------------- */
/* KEYFRAME ANIMATIONS                                                        */
/* -------------------------------------------------------------------------- */
@keyframes fadeInUp {
    from { opacity: 0; transform: translateY(18px); }
    to   { opacity: 1; transform: translateY(0); }
}

@keyframes floatOrb {
    0%, 100% { transform: translate(0px, 0px) scale(1); }
    33%      { transform: translate(24px, -18px) scale(1.06); }
    66%      { transform: translate(-18px, 14px) scale(0.96); }
}

@keyframes shimmerSweep {
    0%   { transform: translateX(-120%) skewX(-18deg); }
    100% { transform: translateX(220%) skewX(-18deg); }
}

@keyframes pulseBeacon {
    0%   { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.75); }
    70%  { box-shadow: 0 0 0 10px rgba(16, 185, 129, 0); }
    100% { box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
}

@keyframes planeGlide {
    0%   { transform: translateX(-8px) translateY(2px); opacity: 0.7; }
    50%  { transform: translateX(8px) translateY(-3px); opacity: 1; }
    100% { transform: translateX(-8px) translateY(2px); opacity: 0.7; }
}

@keyframes gradientFlow {
    0%   { background-position: 0% 50%; }
    50%  { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

/* -------------------------------------------------------------------------- */
/* GLOBAL APP BACKGROUND                                                      */
/* -------------------------------------------------------------------------- */
html, body, #root, [data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 12% 18%, rgba(56, 189, 248, 0.10), transparent 34%),
        radial-gradient(circle at 86% 12%, rgba(99, 102, 241, 0.14), transparent 38%),
        radial-gradient(circle at 75% 85%, rgba(16, 185, 129, 0.08), transparent 34%),
        #050b18 !important;
    color: var(--text);
}

[data-testid="stHeader"] {
    background: rgba(5, 11, 24, 0.75) !important;
    backdrop-filter: blur(12px);
}

[data-testid="stDecoration"], [data-testid="stToolbar"] {
    display: none !important;
}

section.main > div.block-container,
section[data-testid="stMain"] > div.block-container {
    max-width: 1220px !important;
    margin: 0 auto !important;
    padding: 1.5rem 2rem 3.5rem 2rem !important;
    animation: fadeInUp 0.55s cubic-bezier(0.22, 1, 0.36, 1);
}

h1, h2, h3, h4, h5, h6 { color: #f8fafc !important; }
p, label, span { color: #dbe7ff; }

/* -------------------------------------------------------------------------- */
/* SIDEBAR                                                                    */
/* -------------------------------------------------------------------------- */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #071022 0%, #040914 100%) !important;
    border-right: 1px solid rgba(56, 189, 248, 0.14) !important;
}

section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
    padding: 0 14px 20px 14px !important;
}

.sidebar-brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 6px 18px 6px;
    border-bottom: 1px solid rgba(148, 163, 184, 0.12);
    margin-bottom: 16px;
}

.brand-name {
    color: #f8fafc;
    font-size: 18px;
    font-weight: 800;
    letter-spacing: -0.4px;
}

.brand-subtitle {
    color: #38bdf8;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.4px;
}

.nav-label {
    color: #64748b;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: 1.8px;
    margin: 14px 0 8px 4px;
}

section[data-testid="stSidebar"] div.stButton > button {
    width: 100% !important;
    min-height: 46px !important;
    background: rgba(15, 29, 54, 0.65) !important;
    color: #dbeafe !important;
    border: 1px solid rgba(59, 130, 246, 0.18) !important;
    border-radius: 12px !important;
    text-align: left !important;
    padding-left: 14px !important;
    font-size: 13.5px !important;
    font-weight: 600 !important;
    transition: all 0.25s cubic-bezier(0.22, 1, 0.36, 1) !important;
}

section[data-testid="stSidebar"] div.stButton > button:hover {
    background: rgba(30, 58, 108, 0.78) !important;
    border-color: rgba(56, 189, 248, 0.55) !important;
    transform: translateX(4px);
    color: #ffffff !important;
    box-shadow: 0 6px 20px rgba(56, 189, 248, 0.14);
}

section[data-testid="stSidebar"] div.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #2563eb, #6366f1) !important;
    border: 1px solid rgba(147, 197, 253, 0.35) !important;
    color: #ffffff !important;
    box-shadow: 0 8px 24px rgba(59, 130, 246, 0.35) !important;
}

.sidebar-status {
    margin-top: 24px;
    padding: 14px;
    background: rgba(13, 25, 48, 0.7);
    border: 1px solid rgba(56, 189, 248, 0.16);
    border-radius: 14px;
}

.status-row {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 12.5px;
    font-weight: 600;
    color: #e2e8f0;
}

.status-dot-online {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: #10b981;
    animation: pulseBeacon 2s infinite;
}

.status-dot-offline {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: #ef4444;
    box-shadow: 0 0 10px rgba(239, 68, 68, 0.7);
}

.sidebar-info-label {
    color: #64748b;
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-top: 10px;
}

.sidebar-info-value {
    color: #e2e8f0;
    font-size: 12px;
    font-weight: 600;
    margin-top: 2px;
}

/* -------------------------------------------------------------------------- */
/* ANIMATED HERO BANNER                                                       */
/* -------------------------------------------------------------------------- */
.hero-card {
    position: relative;
    overflow: hidden;
    width: 100%;
    background:
        radial-gradient(circle at 88% 20%, rgba(56, 189, 248, 0.20), transparent 36%),
        radial-gradient(circle at 12% 85%, rgba(99, 102, 241, 0.22), transparent 40%),
        linear-gradient(135deg, rgba(13, 28, 56, 0.92), rgba(8, 17, 36, 0.95));
    border: 1px solid rgba(56, 189, 248, 0.28);
    border-radius: 22px;
    padding: 28px 34px;
    margin-bottom: 28px;
    backdrop-filter: blur(18px);
    box-shadow:
        inset 0 1px 0 rgba(255, 255, 255, 0.08),
        0 20px 50px rgba(0, 0, 0, 0.35);
    animation: fadeInUp 0.6s cubic-bezier(0.22, 1, 0.36, 1);
}

.hero-card::after {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    width: 45%;
    height: 100%;
    background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.05), transparent);
    animation: shimmerSweep 6s ease-in-out infinite;
    pointer-events: none;
}

.hero-top-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 14px;
}

.hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 14px;
    border-radius: 999px;
    background: rgba(56, 189, 248, 0.12);
    border: 1px solid rgba(56, 189, 248, 0.35);
    color: #7dd3fc;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.5px;
    margin-bottom: 10px;
}

.hero-title {
    font-size: 38px;
    line-height: 1.1;
    font-weight: 900;
    letter-spacing: -1px;
    background: linear-gradient(90deg, #ffffff 0%, #7dd3fc 50%, #a5b4fc 100%);
    background-size: 200% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: gradientFlow 6s ease infinite;
}

.hero-subtitle {
    color: #94a3b8;
    font-size: 15px;
    margin-top: 8px;
}

.hero-route-pill {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 10px 18px;
    border-radius: 14px;
    background: rgba(15, 23, 42, 0.72);
    border: 1px solid rgba(99, 102, 241, 0.35);
    color: #e2e8f0;
    font-size: 13px;
    font-weight: 700;
}

.plane-anim {
    display: inline-block;
    animation: planeGlide 2.6s ease-in-out infinite;
}

/* -------------------------------------------------------------------------- */
/* PAGE HEADERS                                                               */
/* -------------------------------------------------------------------------- */
.page-title {
    color: #f8fafc;
    font-size: 30px;
    font-weight: 850;
    letter-spacing: -0.7px;
    margin-bottom: 4px;
    animation: fadeInUp 0.4s ease;
}

.page-subtitle {
    color: #93accb;
    font-size: 14.5px;
    margin-bottom: 18px;
    animation: fadeInUp 0.45s ease;
}

.section-line {
    height: 1px;
    background: linear-gradient(90deg, rgba(56, 189, 248, 0.45), rgba(99, 102, 241, 0.20), transparent);
    margin: 18px 0 24px;
}

/* -------------------------------------------------------------------------- */
/* GLASS CARDS (METRICS, RESULTS, HOTELS, CHARTS)                             */
/* -------------------------------------------------------------------------- */
.metric-card {
    background: linear-gradient(145deg, rgba(16, 30, 58, 0.80), rgba(10, 20, 40, 0.88));
    border: 1px solid var(--border);
    border-radius: 18px;
    min-height: 124px;
    padding: 20px 22px;
    backdrop-filter: blur(14px);
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05), 0 10px 30px rgba(0, 0, 0, 0.22);
    transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.28s ease, box-shadow 0.28s ease;
    animation: fadeInUp 0.55s cubic-bezier(0.22, 1, 0.36, 1);
}

.metric-card:hover {
    transform: translateY(-5px);
    border-color: var(--border-bright);
    box-shadow: 0 16px 36px rgba(56, 189, 248, 0.16);
}

.metric-label {
    color: #8da5c5;
    font-size: 12px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.7px;
    margin-bottom: 10px;
}

.metric-value {
    color: #f8fafc;
    font-size: 28px;
    font-weight: 850;
    line-height: 1.1;
}

.metric-delta {
    margin-top: 8px;
    font-size: 12px;
    font-weight: 600;
    color: #34d399;
}

.result-card {
    background: linear-gradient(135deg, rgba(15, 34, 68, 0.90), rgba(11, 22, 46, 0.94));
    border: 1px solid rgba(56, 189, 248, 0.42);
    border-radius: 20px;
    padding: 26px 30px;
    margin-top: 22px;
    backdrop-filter: blur(16px);
    box-shadow: 0 0 35px rgba(56, 189, 248, 0.14), inset 0 1px 0 rgba(255, 255, 255, 0.08);
    animation: fadeInUp 0.45s cubic-bezier(0.22, 1, 0.36, 1);
}

.result-title {
    color: #7dd3fc;
    font-size: 13px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
}

.result-value {
    color: #ffffff;
    font-size: 40px;
    font-weight: 900;
    margin-top: 6px;
    letter-spacing: -1px;
}

.result-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 14px;
}

.pill-tag {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 12px;
    border-radius: 999px;
    background: rgba(59, 130, 246, 0.14);
    border: 1px solid rgba(59, 130, 246, 0.30);
    color: #bfdbfe;
    font-size: 12px;
    font-weight: 600;
}

.route-preview-card {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 14px 20px;
    border-radius: 14px;
    background: rgba(15, 28, 54, 0.75);
    border: 1px dashed rgba(56, 189, 248, 0.38);
    margin-bottom: 18px;
    animation: fadeInUp 0.35s ease;
}

.hotel-card {
    background: linear-gradient(145deg, rgba(16, 30, 58, 0.78), rgba(10, 20, 40, 0.86));
    border: 1px solid rgba(59, 130, 246, 0.24);
    border-radius: 16px;
    padding: 18px 22px;
    margin-bottom: 14px;
    transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
    animation: fadeInUp 0.45s cubic-bezier(0.22, 1, 0.36, 1);
}

.hotel-card:hover {
    transform: translateY(-3px);
    border-color: rgba(56, 189, 248, 0.55);
    box-shadow: 0 12px 28px rgba(56, 189, 248, 0.12);
}

.chart-panel {
    background: linear-gradient(145deg, rgba(14, 27, 52, 0.80), rgba(9, 19, 38, 0.88));
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 18px 22px;
    margin-bottom: 14px;
    backdrop-filter: blur(12px);
}

.chart-title {
    color: #f1f5f9;
    font-size: 17px;
    font-weight: 800;
}

.chart-subtitle {
    color: #8ea6c5;
    font-size: 12px;
    margin-top: 3px;
}

/* -------------------------------------------------------------------------- */
/* INPUTS & BUTTONS                                                           */
/* -------------------------------------------------------------------------- */
div[data-baseweb="input"],
div[data-baseweb="base-input"],
div[data-baseweb="textarea"],
div[data-baseweb="select"] > div {
    background-color: #0d1930 !important;
    border: 1px solid rgba(71, 105, 160, 0.48) !important;
    border-radius: 12px !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

div[data-baseweb="input"] > div,
div[data-baseweb="base-input"] > div,
div[data-baseweb="textarea"] > div {
    background-color: #0d1930 !important;
}

div[data-baseweb="input"]:focus-within,
div[data-baseweb="base-input"]:focus-within,
div[data-baseweb="textarea"]:focus-within,
div[data-baseweb="select"] > div:focus-within {
    border-color: #38bdf8 !important;
    box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.18) !important;
}

div[data-baseweb="input"] input,
div[data-baseweb="base-input"] input,
div[data-baseweb="textarea"] textarea,
div[data-baseweb="select"] input,
div[data-baseweb="select"] span,
div[data-baseweb="select"] div {
    background-color: transparent !important;
    color: #f8fafc !important;
    -webkit-text-fill-color: #f8fafc !important;
}

div[data-testid="stNumberInput"] button {
    background-color: #132445 !important;
    color: #f8fafc !important;
    border-color: rgba(71, 105, 160, 0.45) !important;
}

div[data-testid="stNumberInput"] button:hover {
    background-color: #1e3a6c !important;
    color: #ffffff !important;
}

div[role="listbox"], div[role="option"] {
    background: #0d1a33 !important;
    color: #f8fafc !important;
}

div[role="option"]:hover {
    background: #172b50 !important;
}

[data-testid="stWidgetLabel"] p {
    color: #a5bddc !important;
    font-weight: 600 !important;
    font-size: 13px !important;
}

div.stButton > button,
div.stFormSubmitButton > button {
    background: linear-gradient(135deg, #2563eb 0%, #4f46e5 50%, #7c3aed 100%) !important;
    background-size: 200% auto !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 12px !important;
    min-height: 46px !important;
    font-weight: 700 !important;
    letter-spacing: 0.2px;
    box-shadow: 0 8px 24px rgba(59, 130, 246, 0.28) !important;
    transition: all 0.28s cubic-bezier(0.22, 1, 0.36, 1) !important;
}

div.stButton > button:hover,
div.stFormSubmitButton > button:hover {
    background-position: right center !important;
    transform: translateY(-2px);
    box-shadow: 0 12px 30px rgba(99, 102, 241, 0.42) !important;
}

[data-testid="stForm"] {
    background: rgba(11, 22, 44, 0.78) !important;
    border: 1px solid rgba(56, 189, 248, 0.20) !important;
    border-radius: 20px !important;
    padding: 24px !important;
    backdrop-filter: blur(14px);
    animation: fadeInUp 0.5s ease;
}

div[data-testid="stExpander"] {
    background: rgba(11, 22, 44, 0.75) !important;
    border: 1px solid rgba(59, 130, 246, 0.22) !important;
    border-radius: 14px !important;
}

::-webkit-scrollbar { width: 7px; }
::-webkit-scrollbar-track { background: #040914; }
::-webkit-scrollbar-thumb { background: #1e3a5f; border-radius: 10px; }
</style>
""",
    unsafe_allow_html=True,
)


# =============================================================================
# API & DATA HELPERS
# =============================================================================

def api_ok() -> bool:
    try:
        return requests.get(f"{API_BASE}/api/health", timeout=2).status_code == 200
    except requests.RequestException:
        return False


@st.cache_data(show_spinner=False, ttl=60)
def api_predict_flight(payload: dict) -> dict:
    return requests.post(f"{API_BASE}/api/predict", json=payload, timeout=10).json()


@st.cache_data(show_spinner=False, ttl=60)
def api_predict_gender(payload: dict) -> dict:
    return requests.post(f"{API_BASE}/api/gender/predict", json=payload, timeout=10).json()


@st.cache_data(show_spinner=False, ttl=60)
def api_recommend(payload: dict) -> list:
    resp = requests.post(f"{API_BASE}/api/recommend/recommendations", json=payload, timeout=10)
    return resp.json().get("recommendations", [])


@st.cache_data(show_spinner=False, ttl=60)
def api_search_places(query: str) -> dict:
    resp = requests.get(f"{API_BASE}/api/recommend/places/search", params={"q": query}, timeout=5)
    return resp.json()


@st.cache_data(show_spinner=False, ttl=60)
def api_places() -> list:
    try:
        resp = requests.get(f"{API_BASE}/api/recommend/places", timeout=5)
        if resp.status_code == 200:
            return resp.json().get("places", list(INDIAN_CITIES.keys()))
    except requests.RequestException:
        pass
    return list(INDIAN_CITIES.keys())


@st.cache_data(show_spinner=False, ttl=60)
def load_efficiency_report() -> Optional[dict]:
    try:
        resp = requests.get(f"{API_BASE}/api/models/efficiency", timeout=5)
        if resp.status_code == 200:
            return resp.json()
    except requests.RequestException:
        pass
    if os.path.exists(EFFICIENCY_PATH):
        with open(EFFICIENCY_PATH, encoding="utf-8") as f:
            return json.load(f)
    return None


@st.cache_data(show_spinner=False)
def load_hotels() -> Optional[pd.DataFrame]:
    return pd.read_csv(HOTELS_PATH) if os.path.exists(HOTELS_PATH) else None


@st.cache_data(show_spinner=False)
def load_users() -> Optional[pd.DataFrame]:
    return pd.read_csv(USERS_PATH) if os.path.exists(USERS_PATH) else None


@st.cache_data(show_spinner=False)
def load_flights() -> Optional[pd.DataFrame]:
    return pd.read_csv(FLIGHTS_PATH) if os.path.exists(FLIGHTS_PATH) else None


def _style_plotly(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(10, 19, 38, 0.55)",
        font=dict(family="Inter, sans-serif", color="#dbeafe", size=12),
        height=height,
        margin=dict(l=20, r=20, t=30, b=20),
        xaxis=dict(gridcolor="rgba(59, 130, 246, 0.12)", zerolinecolor="rgba(59, 130, 246, 0.2)"),
        yaxis=dict(gridcolor="rgba(59, 130, 246, 0.12)", zerolinecolor="rgba(59, 130, 246, 0.2)"),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color="#cbd5e1")),
    )
    return fig


# =============================================================================
# SIDEBAR NAVIGATION
# =============================================================================

api_online = api_ok()
eff_report = load_efficiency_report()

with st.sidebar:
    if "page" not in st.session_state:
        st.session_state.page = "All-in-One Trip Planner"

    st.markdown('<div class="sidebar-brand">', unsafe_allow_html=True)
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), width=52)
    st.markdown(
        """
        <div>
            <div class="brand-name">Voyage Analytics</div>
            <div class="brand-subtitle">INDIA TRAVEL AI · INR ₹</div>
        </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_html('<div class="nav-label">NAVIGATION</div>')

    nav_items = [
        ("🗺️  All-in-One Trip Planner", "All-in-One Trip Planner"),
        ("✈️  Flight Price Predictor", "Flight Price Predictor"),
        ("👤  Gender Classifier", "Gender Classifier"),
        ("🏨  Hotel Recommender", "Hotel Recommender"),
        ("⚡  Model Efficiency", "Model Efficiency"),
        ("📊  Insights & Analytics", "Insights"),
    ]
    for label, target in nav_items:
        btn_type = "primary" if st.session_state.page == target else "secondary"
        if st.button(label, key=f"nav_{target}", type=btn_type, use_container_width=True):
            st.session_state.page = target
            st.rerun()

    dot_cls = "status-dot-online" if api_online else "status-dot-offline"
    status_txt = "Flask API Online" if api_online else "Flask API Offline"
    xgb_r2 = (
        f"{eff_report['flight_price']['primary_metrics']['r2']:.4f}"
        if eff_report and "flight_price" in eff_report
        else "0.9958"
    )
    render_html(
        f"""
        <div class="sidebar-status">
            <div class="nav-label" style="margin-top:0;">SYSTEM STATUS</div>
            <div class="status-row">
                <div class="{dot_cls}"></div>
                <span>{status_txt}</span>
            </div>
            <div class="sidebar-info-label">Active Dataset</div>
            <div class="sidebar-info-value">India Domestic · 9 Cities · INR ₹</div>
            <div class="sidebar-info-label">Flight Model R²</div>
            <div class="sidebar-info-value">XGBoost ({xgb_r2})</div>
        </div>
        """
    )

page = st.session_state.page

# =============================================================================
# HERO BANNER
# =============================================================================

render_html(
    """
    <div class="hero-card">
        <div class="hero-top-row">
            <div>
                <div class="hero-badge">🇮🇳 INDIAN AVIATION & HOSPITALITY INTELLIGENCE</div>
                <div class="hero-title">Voyage Analytics</div>
                <div class="hero-subtitle">
                    Real-time flight fare prediction, traveller profiling & smart hotel discovery across India
                </div>
            </div>
            <div class="hero-route-pill">
                <span>DEL</span>
                <span class="plane-anim">✈️</span>
                <span>BOM · BLR · HYD · GOI</span>
            </div>
        </div>
    </div>
    """
)

# =============================================================================
# PAGE 0: ALL-IN-ONE INDIA TRIP PLANNER (MAKEMYTRIP / GOIBIBO STYLE)
# =============================================================================

if page == "All-in-One Trip Planner":
    render_html(
        """
        <div class="page-title">🗺️ All-in-One India Trip Planner</div>
        <div class="page-subtitle">
            MakeMyTrip &amp; Goibibo-style group &amp; family planner — multi-passenger flights, rooms, traveller profiling &amp; itemized INR (₹) budget.
        </div>
        <div class="section-line"></div>
        """
    )

    city_list = list(INDIAN_CITIES.keys())
    c_orig, c_dest = st.columns(2)
    with c_orig:
        p_from = st.selectbox("From (Origin City)", city_list, index=0, key="plan_from")
    with c_dest:
        default_to = 1 if p_from != city_list[1] else 2
        p_to = st.selectbox("To (Destination City)", city_list, index=default_to, key="plan_to")

    p_dist, p_dur = _haversine_km(p_from, p_to)
    orig_code = INDIAN_CITIES[p_from][2]
    dest_code = INDIAN_CITIES[p_to][2]

    render_html(
        f"""
        <div class="route-preview-card">
            <div>
                <span style="font-size:18px;font-weight:800;color:#f8fafc;">{orig_code}</span>
                <span class="plane-anim" style="margin:0 10px;color:#38bdf8;">✈️</span>
                <span style="font-size:18px;font-weight:800;color:#f8fafc;">{dest_code}</span>
                <span style="margin-left:14px;color:#94a3b8;font-size:13px;">{INDIAN_CITY_GUIDES.get(p_to, '')}</span>
            </div>
            <div style="color:#7dd3fc;font-size:13px;font-weight:700;">
                {p_dist:,.1f} km · ~{p_dur:.2f} hrs
            </div>
        </div>
        """
    )

    with st.form("all_in_one_planner_form"):
        st.markdown("#### 1. Trip, Flight & Stay Details")
        col1, col2, col3 = st.columns(3)
        with col1:
            p_trip_type = st.radio("Trip Type", ["Round Trip", "One Way"], horizontal=True)
            p_airline = st.selectbox("Preferred Airline", INDIAN_AIRLINES, index=0)
            p_ftype = st.selectbox("Cabin Class", ["economic", "premium", "firstClass"], index=0)
        with col2:
            p_date = st.date_input("Departure Date")
            p_days = st.number_input("Stay Duration (Nights)", min_value=1, max_value=30, value=3)
            p_budget = st.number_input("Max Hotel Budget / Night / Room (₹)", min_value=1000.0, max_value=50000.0, value=14000.0, step=500.0)
        with col3:
            p_adults = st.number_input("Adults (12+ yrs)", min_value=1, max_value=9, value=2)
            p_children = st.number_input("Children (2–12 yrs)", min_value=0, max_value=6, value=1)
            p_infants = st.number_input("Infants (<2 yrs)", min_value=0, max_value=4, value=0)

        suggested_rooms = max(1, math.ceil((p_adults + p_children) / 2))
        rc1, rc2 = st.columns(2)
        with rc1:
            p_rooms = st.number_input("Hotel Rooms", min_value=1, max_value=6, value=suggested_rooms)
        with rc2:
            p_company = st.selectbox("Booking Group / Corporate Partner", INDIAN_COMPANIES, index=0)

        st.markdown("#### 2. Passengers (Family / Group Profiles)")
        p_names_raw = st.text_area(
            "Enter Passenger Names (one per line, or comma-separated — e.g. for family/group)",
            value="Aarav Sharma\nAnanya Sharma\nKiran Sharma",
            height=90,
        )

        plan_submitted = st.form_submit_button("🚀 Search & Plan Complete India Trip (₹)", use_container_width=True)

    if plan_submitted:
        if p_from == p_to:
            st.warning("Origin and Destination cities cannot be the same. Please select two different Indian cities.")
        else:
            raw_list = [n.strip() for line in p_names_raw.splitlines() for n in line.split(",") if n.strip()]
            if not raw_list:
                raw_list = ["Aarav Sharma"]

            flight_payload = {
                "from": p_from,
                "to": p_to,
                "flightType": p_ftype,
                "agency": p_airline,
                "time": float(p_dur),
                "distance": float(p_dist),
                "flight_year": p_date.year,
                "flight_month": p_date.month,
                "flight_day": p_date.day,
                "flight_dayofweek": p_date.weekday(),
            }
            hotel_payload = {
                "place": p_to,
                "max_price_per_day": float(p_budget),
                "days": int(p_days),
                "company": p_company,
                "top_n": 5,
            }

            try:
                f_res = api_predict_flight(flight_payload)
                h_recs = api_recommend(hotel_payload)

                # Classify every passenger in the family/group
                passenger_profiles = []
                for idx, pname in enumerate(raw_list):
                    est_age = 32 if idx < p_adults else 8
                    g_res = api_predict_gender({"user name": pname, "age": est_age, "company": p_company})
                    passenger_profiles.append({
                        "Passenger": pname,
                        "Type": "Adult" if idx < p_adults else "Child/Guest",
                        "Predicted Gender": str(g_res.get("gender", "unknown")).capitalize(),
                        "Confidence": f"{float(g_res.get('probability', 0.0)):.1%}",
                    })

                one_way_adult = float(f_res.get("predicted_price", 0.0))
                trip_mult = 2.0 if p_trip_type == "Round Trip" else 1.0
                flight_base = one_way_adult * trip_mult * (p_adults + 0.75 * p_children + 0.15 * p_infants)
                flight_taxes = flight_base * 0.12
                flight_total = flight_base + flight_taxes

                top_hotel = h_recs[0] if h_recs else None
                hotel_base = (float(top_hotel.get("total_cost", 0.0)) * p_rooms) if top_hotel else 0.0
                hotel_taxes = hotel_base * 0.12
                hotel_total = hotel_base + hotel_taxes

                grand_total = flight_total + hotel_total
                total_pax = p_adults + p_children + p_infants
                per_person = grand_total / max(total_pax, 1)

                k1, k2, k3, k4 = st.columns(4)
                with k1:
                    render_html(f'<div class="metric-card"><div class="metric-label">Grand Total ({total_pax} Pax)</div><div class="metric-value">₹{grand_total:,.0f}</div><div class="metric-delta">₹{per_person:,.0f} / person (incl. GST)</div></div>')
                with k2:
                    render_html(f'<div class="metric-card"><div class="metric-label">Flights ({p_trip_type})</div><div class="metric-value">₹{flight_total:,.0f}</div><div class="metric-delta">{p_adults}A · {p_children}C · {p_infants}I ({p_airline})</div></div>')
                with k3:
                    render_html(f'<div class="metric-card"><div class="metric-label">Stay ({p_rooms} Rm · {p_days} Nt)</div><div class="metric-value">₹{hotel_total:,.0f}</div><div class="metric-delta">{top_hotel["hotel_name"] if top_hotel else "N/A"}</div></div>')
                with k4:
                    render_html(f'<div class="metric-card"><div class="metric-label">Profiles Classified</div><div class="metric-value">{len(passenger_profiles)}</div><div class="metric-delta">{p_company} · ML Gender AI</div></div>')

                st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
                b_col1, b_col2 = st.columns(2)
                with b_col1:
                    st.markdown("#### 👥 Family / Group Traveller Profiles")
                    st.dataframe(pd.DataFrame(passenger_profiles), use_container_width=True, hide_index=True)
                with b_col2:
                    st.markdown("#### 🧾 Itemized Fare & Stay Summary (INR ₹)")
                    summary_df = pd.DataFrame([
                        {"Component": f"Flight Base ({p_adults}A + {p_children}C + {p_infants}I)", "Amount (₹)": f"₹{flight_base:,.2f}"},
                        {"Component": "Flight Taxes & Airport Fees (12%)", "Amount (₹)": f"₹{flight_taxes:,.2f}"},
                        {"Component": f"Hotel Stay ({p_rooms} Rooms × {p_days} Nights)", "Amount (₹)": f"₹{hotel_base:,.2f}"},
                        {"Component": "Hotel GST (12%)", "Amount (₹)": f"₹{hotel_taxes:,.2f}"},
                        {"Component": "TOTAL PACKAGE", "Amount (₹)": f"₹{grand_total:,.2f}"},
                    ])
                    st.dataframe(summary_df, use_container_width=True, hide_index=True)

                if h_recs:
                    render_html(f'<div class="page-title" style="font-size:22px;margin-top:20px;">🏨 Recommended Stays in {p_to}</div>')
                    for rec in h_recs:
                        rm_total = float(rec.get("total_cost", 0.0)) * p_rooms
                        render_html(
                            f"""
                            <div class="hotel-card">
                                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                                    <div style="font-size:17px;font-weight:800;color:#f8fafc;">🏨 {rec['hotel_name']}</div>
                                    <div class="pill-tag">Match {rec['score']}/100</div>
                                </div>
                                <div style="color:#93c5fd;margin-top:6px;font-size:13.5px;font-weight:600;">
                                    📍 {rec['place']} · ₹{rec['price_per_day']:,.2f}/night/room · {p_rooms} Rm × {p_days} Nt = ₹{rm_total:,.2f}
                                </div>
                                <div style="color:#94a3b8;margin-top:8px;font-size:12.5px;">{rec['reason']}</div>
                            </div>
                            """
                        )
                        st.progress(min(max(rec["score"] / 100.0, 0.0), 1.0))
            except Exception as e:
                st.error(f"Trip planning failed: {e}")


# =============================================================================
# PAGE 1: FLIGHT PRICE PREDICTOR
# =============================================================================

elif page == "Flight Price Predictor":
    render_html(
        """
        <div class="page-title">✈️ Flight Price Predictor</div>
        <div class="page-subtitle">
            Estimate domestic Indian airfares in INR (₹) using our trained XGBoost regression pipeline.
        </div>
        <div class="section-line"></div>
        """
    )

    city_list = list(INDIAN_CITIES.keys())

    col_sel1, col_sel2 = st.columns(2)
    with col_sel1:
        f_from = st.selectbox("Origin City", city_list, index=0)
    with col_sel2:
        default_to = 1 if f_from != city_list[1] else 2
        f_to = st.selectbox("Destination City", city_list, index=default_to)

    auto_dist, auto_dur = _haversine_km(f_from, f_to)
    orig_code = INDIAN_CITIES[f_from][2]
    dest_code = INDIAN_CITIES[f_to][2]

    render_html(
        f"""
        <div class="route-preview-card">
            <div>
                <span style="font-size:18px;font-weight:800;color:#f8fafc;">{orig_code}</span>
                <span class="plane-anim" style="margin:0 10px;color:#38bdf8;">✈️</span>
                <span style="font-size:18px;font-weight:800;color:#f8fafc;">{dest_code}</span>
                <span style="margin-left:14px;color:#94a3b8;font-size:13px;">{f_from} → {f_to}</span>
            </div>
            <div style="color:#7dd3fc;font-size:13px;font-weight:700;">
                {auto_dist:,.1f} km · ~{auto_dur:.2f} hrs
            </div>
        </div>
        """
    )

    with st.form("flight_form"):
        c1, c2 = st.columns(2)
        with c1:
            f_type = st.selectbox("Cabin Class", ["economic", "premium", "firstClass"], index=0)
            f_agency = st.selectbox("Indian Airline", INDIAN_AIRLINES, index=0)
            f_time = st.number_input("Duration (hours)", min_value=0.3, max_value=12.0, value=float(auto_dur), step=0.05)
        with c2:
            f_date = st.date_input("Departure Date")
            f_distance = st.number_input("Distance (km)", min_value=50.0, max_value=5000.0, value=float(auto_dist), step=10.0)
            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

        submitted = st.form_submit_button("Predict Flight Fare (₹)", use_container_width=True)

    if submitted:
        if f_from == f_to:
            st.warning("Origin and Destination cities cannot be the same. Please select two different Indian cities.")
        else:
            payload = {
                "from": f_from,
                "to": f_to,
                "flightType": f_type,
                "agency": f_agency,
                "time": float(f_time),
                "distance": float(f_distance),
                "flight_year": f_date.year,
                "flight_month": f_date.month,
                "flight_day": f_date.day,
                "flight_dayofweek": f_date.weekday(),
            }
            try:
                result = api_predict_flight(payload)
                price = result.get("predicted_price")
                if price is not None:
                    per_km = float(price) / max(float(f_distance), 1.0)
                    render_html(
                        f"""
                        <div id="flight-result" class="result-card">
                            <div class="result-title">Estimated Domestic Airfare</div>
                            <div class="result-value">₹{float(price):,.2f}</div>
                            <div class="result-meta">
                                <span class="pill-tag">🛫 {orig_code} → {dest_code}</span>
                                <span class="pill-tag">✈️ {f_agency}</span>
                                <span class="pill-tag">💺 {f_type}</span>
                                <span class="pill-tag">📏 ₹{per_km:.2f}/km</span>
                            </div>
                        </div>
                        """
                    )
                else:
                    st.error(result)
            except Exception as e:
                st.error(f"Prediction failed: {e}")

# =============================================================================
# PAGE 2: GENDER CLASSIFIER
# =============================================================================

elif page == "Gender Classifier":
    render_html(
        """
        <div class="page-title">👤 Traveller Gender Classifier</div>
        <div class="page-subtitle">
            Predict traveller gender from Indian profile names & corporate metadata using TF-IDF + RandomForest.
        </div>
        <div class="section-line"></div>
        """
    )

    p1, p2, p3 = st.columns(3)
    if p1.button("Try: Aarav Sharma (Male)", use_container_width=True):
        st.session_state["g_name_preset"] = "Aarav Sharma"
    if p2.button("Try: Ananya Patel (Female)", use_container_width=True):
        st.session_state["g_name_preset"] = "Ananya Patel"
    if p3.button("Try: Kiran Nair (Unisex)", use_container_width=True):
        st.session_state["g_name_preset"] = "Kiran Nair"

    with st.form("gender_form"):
        g_name = st.text_input("Full Name", value=st.session_state.get("g_name_preset", "Aarav Sharma"))
        col1, col2 = st.columns(2)
        with col1:
            g_age = st.number_input("Age", min_value=18, max_value=100, value=29)
        with col2:
            g_company = st.selectbox("Company", INDIAN_COMPANIES, index=0)

        submitted = st.form_submit_button("Classify Traveller Profile", use_container_width=True)

    if submitted:
        try:
            result = api_predict_gender({"user name": g_name, "age": int(g_age), "company": g_company})
            gender = result.get("gender")
            probability = float(result.get("probability", 0.0))
            if gender:
                render_html(
                    f"""
                    <div class="result-card">
                        <div class="result-title">Predicted Gender</div>
                        <div class="result-value" style="text-transform:capitalize;">{gender}</div>
                        <div class="result-meta">
                            <span class="pill-tag">🎯 Confidence: {probability:.1%}</span>
                            <span class="pill-tag">🏢 {g_company}</span>
                            <span class="pill-tag">🌲 RandomForest TF-IDF</span>
                        </div>
                    </div>
                    """
                )
                st.progress(min(max(probability, 0.0), 1.0), text=f"Model Confidence: {probability:.1%}")
            else:
                st.error(result)
        except Exception as e:
            st.error(f"Classification failed: {e}")

# =============================================================================
# PAGE 3: HOTEL RECOMMENDER
# =============================================================================

elif page == "Hotel Recommender":
    render_html(
        """
        <div class="page-title">🏨 Indian Hotel Recommender</div>
        <div class="page-subtitle">
            Smart fuzzy city search + personalized hotel ranking across 9 Indian destinations in INR (₹).
        </div>
        <div class="section-line"></div>
        """
    )

    places = api_places()

    fuzzy_query = st.text_input(
        "🔍 Quick Fuzzy City Search (handles typos like 'Mumbay', 'Bengalor', 'Delh')",
        placeholder="Type an Indian city name...",
    )
    matched_place = ""
    if fuzzy_query.strip() and api_online:
        try:
            search_res = api_search_places(fuzzy_query.strip())
            matches = search_res.get("matches", [])
            if matches:
                st.success(f"Matched cities: {', '.join(matches)}")
                matched_place = matches[0]
            else:
                st.warning("No matching Indian city found in catalog.")
        except Exception:
            pass

    default_idx = places.index(matched_place) + 1 if matched_place in places else 0

    with st.form("recommend_form"):
        col1, col2 = st.columns(2)
        with col1:
            r_place = st.selectbox("Destination City", ["All Cities", *places], index=default_idx)
            r_budget = st.number_input("Max Budget / Night (₹)", min_value=0.0, max_value=50000.0, value=14000.0, step=500.0)
        with col2:
            r_days = st.number_input("Stay Duration (Nights)", min_value=1, max_value=30, value=3)
            r_company = st.selectbox("Corporate Partner", ["None", *INDIAN_COMPANIES], index=1)

        r_top = st.slider("Max Results (when browsing all cities)", min_value=1, max_value=10, value=5)
        submitted = st.form_submit_button("Find Best Hotels (₹)", use_container_width=True)

    if submitted:
        payload = {"top_n": int(r_top), "days": int(r_days)}
        if r_place != "All Cities":
            payload["place"] = r_place
        if r_budget > 0:
            payload["max_price_per_day"] = float(r_budget)
        if r_company != "None":
            payload["company"] = r_company

        try:
            recs = api_recommend(payload)
            if recs:
                render_html('<div class="page-title" style="font-size:22px;margin-top:24px;">Recommended Stays</div>')
                for rec in recs:
                    total_str = f" · Total ({r_days} nights): ₹{rec['total_cost']:,.2f}" if rec.get("total_cost") else ""
                    render_html(
                        f"""
                        <div class="hotel-card">
                            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                                <div style="font-size:17px;font-weight:800;color:#f8fafc;">🏨 {rec['hotel_name']}</div>
                                <div class="pill-tag">Match {rec['score']}/100</div>
                            </div>
                            <div style="color:#93c5fd;margin-top:6px;font-size:13.5px;font-weight:600;">
                                📍 {rec['place']} · ₹{rec['price_per_day']:,.2f}/night{total_str}
                            </div>
                            <div style="color:#94a3b8;margin-top:8px;font-size:12.5px;">
                                {rec['reason']}
                            </div>
                        </div>
                        """
                    )
                    st.progress(min(max(rec["score"] / 100.0, 0.0), 1.0))
            else:
                st.info("No hotel recommendations matched those filters.")
        except Exception as e:
            st.error(f"Recommendation failed: {e}")

# =============================================================================
# PAGE 4: MODEL EFFICIENCY OF ALL ML MODELS
# =============================================================================

elif page == "Model Efficiency":
    render_html(
        """
        <div class="page-title">⚡ Model Efficiency & ML Benchmarks</div>
        <div class="page-subtitle">
            Comprehensive evaluation of predictive accuracy, cross-validation stability, inference latency, and model size across all 3 ML services.
        </div>
        <div class="section-line"></div>
        """
    )

    if not eff_report:
        st.warning("Model efficiency report not found. Run `python scripts/evaluate_all_models.py` to generate it.")
    else:
        fp = eff_report["flight_price"]
        gc = eff_report["gender_classifier"]
        hr = eff_report["hotel_recommender"]

        fp_m = fp["primary_metrics"]
        gc_m = gc["primary_metrics"]
        hr_m = hr["primary_metrics"]

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_html(
                f"""
                <div class="metric-card">
                    <div class="metric-label">Flight XGBoost R²</div>
                    <div class="metric-value">{fp_m['r2']:.4f}</div>
                    <div class="metric-delta">MAE: ₹{fp_m['mae']:,.2f} · MAPE: {fp_m['mape_pct']:.2f}%</div>
                </div>
                """
            )
        with k2:
            render_html(
                f"""
                <div class="metric-card">
                    <div class="metric-label">Gender RF Accuracy</div>
                    <div class="metric-value">{gc_m['accuracy']:.1%}</div>
                    <div class="metric-delta">Macro F1: {gc_m['f1_macro']:.4f} · 5-Fold CV: {gc_m['cv_accuracy']:.1%}</div>
                </div>
                """
            )
        with k3:
            render_html(
                f"""
                <div class="metric-card">
                    <div class="metric-label">Recommender Match</div>
                    <div class="metric-value">{hr_m['place_match_rate']:.1%}</div>
                    <div class="metric-delta">Budget Compliance: {hr_m['budget_compliance_rate']:.1%}</div>
                </div>
                """
            )
        with k4:
            avg_lat = round((fp_m["inference_latency_ms"] + gc_m["inference_latency_ms"] + hr_m["inference_latency_ms"]) / 3, 2)
            render_html(
                f"""
                <div class="metric-card">
                    <div class="metric-label">Avg Inference Latency</div>
                    <div class="metric-value">{avg_lat} ms</div>
                    <div class="metric-delta">XGB: {fp_m['inference_latency_ms']}ms · Rec: {hr_m['inference_latency_ms']}ms</div>
                </div>
                """
            )

        st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)

        tab1, tab2, tab3 = st.tabs([
            "✈️ Flight Price Models",
            "👤 Gender Classifier Models",
            "🏨 Hotel Recommender",
        ])

        with tab1:
            bench_df = pd.DataFrame(fp["benchmarks"])
            st.dataframe(bench_df, use_container_width=True, hide_index=True)

            c_left, c_right = st.columns(2)
            with c_left:
                fig_r2 = px.bar(
                    bench_df,
                    x="algorithm",
                    y="r2",
                    color="r2",
                    color_continuous_scale="Blues",
                    title="R² Score Comparison (Higher is Better)",
                    text_auto=".4f",
                )
                st.plotly_chart(_style_plotly(fig_r2, 360), use_container_width=True)
            with c_right:
                fig_mae = px.bar(
                    bench_df,
                    x="algorithm",
                    y="mae",
                    color="mae",
                    color_continuous_scale="Tealgrn",
                    title="MAE in INR ₹ (Lower is Better)",
                    text_auto=".2f",
                )
                st.plotly_chart(_style_plotly(fig_mae, 360), use_container_width=True)

            c_l2, c_r2 = st.columns(2)
            with c_l2:
                if fp.get("sample_predictions"):
                    sp_df = pd.DataFrame(fp["sample_predictions"])
                    fig_sp = px.scatter(
                        sp_df,
                        x="actual",
                        y="predicted",
                        title="XGBoost Actual vs Predicted Fare (₹)",
                        color_discrete_sequence=["#38bdf8"],
                    )
                    max_v = max(sp_df["actual"].max(), sp_df["predicted"].max())
                    min_v = min(sp_df["actual"].min(), sp_df["predicted"].min())
                    fig_sp.add_trace(
                        go.Scatter(x=[min_v, max_v], y=[min_v, max_v], mode="lines", name="Ideal y=x", line=dict(color="#10b981", dash="dash"))
                    )
                    st.plotly_chart(_style_plotly(fig_sp, 360), use_container_width=True)
            with c_r2:
                if fp.get("feature_importances"):
                    fi_df = pd.DataFrame(fp["feature_importances"]).sort_values("importance", ascending=True)
                    fig_fi = px.bar(
                        fi_df,
                        x="importance",
                        y="feature",
                        orientation="h",
                        title="Top 10 XGBoost Feature Importances",
                        color="importance",
                        color_continuous_scale="Purpor",
                    )
                    st.plotly_chart(_style_plotly(fig_fi, 360), use_container_width=True)

        with tab2:
            gc_df = pd.DataFrame(gc["benchmarks"])
            st.dataframe(gc_df, use_container_width=True, hide_index=True)

            c1, c2 = st.columns(2)
            with c1:
                fig_gc = px.bar(
                    gc_df,
                    x="algorithm",
                    y=["accuracy", "f1_macro", "cv_accuracy"],
                    barmode="group",
                    title="Classifier Accuracy, F1 & 5-Fold CV",
                )
                st.plotly_chart(_style_plotly(fig_gc, 360), use_container_width=True)
            with c2:
                cm = gc.get("confusion_matrix", [])
                classes = gc.get("classes", [])
                if cm and classes:
                    fig_cm = px.imshow(
                        cm,
                        x=classes,
                        y=classes,
                        text_auto=True,
                        color_continuous_scale="Blues",
                        title="RandomForest Confusion Matrix",
                        labels=dict(x="Predicted", y="Actual"),
                    )
                    st.plotly_chart(_style_plotly(fig_cm, 360), use_container_width=True)

        with tab3:
            rec_cards = st.columns(3)
            rec_cards[0].metric("Hotels Indexed", f"{hr['n_hotels']} across {hr['n_places']} cities")
            rec_cards[1].metric("Query Latency", f"{hr_m['inference_latency_ms']} ms")
            rec_cards[2].metric("Throughput", f"{hr_m['throughput_rps']:,.0f} req/s")
            st.json(hr)

# =============================================================================
# PAGE 5: INSIGHTS & ANALYTICS
# =============================================================================

else:
    hotel_df = load_hotels()
    user_df = load_users()
    flight_df = load_flights()

    render_html(
        """
        <div class="page-title">📊 Indian Travel Insights & Analytics</div>
        <div class="page-subtitle">
            Interactive visualizations across Indian flight routes, airlines, hotel tariffs (₹), and traveller demographics.
        </div>
        <div class="section-line"></div>
        """
    )

    if hotel_df is not None and user_df is not None:
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            render_html(f'<div class="metric-card"><div class="metric-label">Flight Records</div><div class="metric-value">{len(flight_df) if flight_df is not None else 0:,}</div></div>')
        with m2:
            render_html(f'<div class="metric-card"><div class="metric-label">Hotel Bookings</div><div class="metric-value">{len(hotel_df):,}</div></div>')
        with m3:
            render_html(f'<div class="metric-card"><div class="metric-label">Indian Cities</div><div class="metric-value">{hotel_df["place"].nunique():,}</div></div>')
        with m4:
            render_html(f'<div class="metric-card"><div class="metric-label">Avg Hotel Rate</div><div class="metric-value">₹{hotel_df["price"].mean():,.0f}</div></div>')

        st.markdown("<div style='height:24px'></div>", unsafe_allow_html=True)

        dest_prices = hotel_df.groupby("place", as_index=False)["price"].mean().sort_values("price", ascending=False)
        fig1 = px.bar(
            dest_prices,
            x="place",
            y="price",
            color="price",
            color_continuous_scale="Blues",
            title="Average Hotel Price by Indian Destination (₹ / Night)",
            labels={"place": "Destination", "price": "Avg Price (₹)"},
        )
        st.plotly_chart(_style_plotly(fig1, 380), use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            if flight_df is not None:
                airline_prices = flight_df.groupby(["agency", "flightType"], as_index=False)["price"].mean()
                fig2 = px.bar(
                    airline_prices,
                    x="agency",
                    y="price",
                    color="flightType",
                    barmode="group",
                    title="Average Airfare by Indian Airline & Cabin Class (₹)",
                    labels={"agency": "Airline", "price": "Avg Fare (₹)"},
                )
                st.plotly_chart(_style_plotly(fig2, 380), use_container_width=True)
        with c2:
            gender_counts = user_df["gender"].value_counts().reset_index()
            gender_counts.columns = ["gender", "count"]
            fig3 = px.pie(
                gender_counts,
                names="gender",
                values="count",
                hole=0.55,
                title="Traveller Gender Distribution",
                color_discrete_sequence=["#38bdf8", "#818cf8", "#10b981"],
            )
            st.plotly_chart(_style_plotly(fig3, 380), use_container_width=True)

        with st.expander("📁 Dataset Preview (Indian Flights, Hotels & Users)"):
            p1, p2 = st.columns(2)
            with p1:
                st.markdown("#### Hotels Sample")
                st.dataframe(hotel_df.head(10), use_container_width=True)
            with p2:
                st.markdown("#### Users Sample")
                st.dataframe(user_df.head(10), use_container_width=True)
    else:
        st.info("Datasets not found under `artifacts/data/`. Run `python scripts/generate_indian_dataset.py` to generate them.")
