"""Generate realistic Indian Travel Dataset (flights.csv, hotels.csv, users.csv).

Replaces the legacy South American dataset with Indian cities, Indian airlines,
Indian hotels, Indian corporate users, and realistic INR (₹) pricing.

Usage:
    python scripts/generate_indian_dataset.py
"""

import math
import os
import sys
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

_PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)


INDIAN_CITIES = {
    "Mumbai (MH)": (19.0760, 72.8777),
    "Delhi (DL)": (28.7041, 77.1025),
    "Bengaluru (KA)": (12.9716, 77.5946),
    "Hyderabad (TS)": (17.3850, 78.4867),
    "Chennai (TN)": (13.0827, 80.2707),
    "Kolkata (WB)": (22.5726, 88.3639),
    "Pune (MH)": (18.5204, 73.8567),
    "Jaipur (RJ)": (26.9124, 75.7873),
    "Goa (GA)": (15.2993, 74.1240),
}

INDIAN_AIRLINES = {
    "IndiGo": 0.92,
    "Air India": 1.08,
    "Vistara": 1.15,
    "Akasa Air": 0.90,
    "SpiceJet": 0.94,
}

FLIGHT_TYPES = {
    "economic": 1.00,
    "premium": 1.45,
    "firstClass": 2.15,
}

INDIAN_HOTELS = {
    "Mumbai (MH)": [
        ("Taj Mahal Palace Mumbai", 14500.0),
        ("Trident Nariman Point", 9200.0),
    ],
    "Delhi (DL)": [
        ("The Oberoi New Delhi", 13800.0),
        ("ITC Maurya New Delhi", 8900.0),
    ],
    "Bengaluru (KA)": [
        ("The Leela Palace Bengaluru", 13200.0),
        ("ITC Gardenia Bengaluru", 10500.0),
    ],
    "Hyderabad (TS)": [
        ("Taj Falaknuma Palace", 15500.0),
        ("Novotel Hyderabad", 6400.0),
    ],
    "Chennai (TN)": [
        ("ITC Grand Chola Chennai", 11200.0),
        ("Taj Coromandel Chennai", 8700.0),
    ],
    "Kolkata (WB)": [
        ("The Oberoi Grand Kolkata", 10800.0),
        ("JW Marriott Kolkata", 7900.0),
    ],
    "Pune (MH)": [
        ("Conrad Pune", 9600.0),
        ("JW Marriott Pune", 8400.0),
    ],
    "Jaipur (RJ)": [
        ("Rambagh Palace Jaipur", 16800.0),
        ("Fairmont Jaipur", 8200.0),
    ],
    "Goa (GA)": [
        ("Taj Fort Aguada Resort", 12400.0),
        ("W Goa Vagator", 11500.0),
    ],
}

INDIAN_COMPANIES = [
    "TCS",
    "Infosys",
    "Wipro",
    "Reliance Industries",
    "Zomato",
]

MALE_FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Reyansh", "Ayaan",
    "Krishna", "Ishaan", "Rohan", "Vikram", "Rahul", "Siddharth", "Karan",
    "Nikhil", "Rajesh", "Amit", "Suresh", "Deepak", "Pranav", "Varun",
    "Gaurav", "Manish", "Ankit", "Kabir", "Devansh", "Raghav", "Harish",
]

FEMALE_FIRST_NAMES = [
    "Aadhya", "Ananya", "Diya", "Saanvi", "Pari", "Anika", "Navya",
    "Myra", "Sara", "Priya", "Neha", "Pooja", "Sneha", "Riya",
    "Kavya", "Meera", "Shreya", "Divya", "Tanvi", "Aditi", "Nisha",
    "Swati", "Aishwarya", "Kriti", "Nandini", "Ishita", "Sakshi", "Radhika",
]

NONE_FIRST_NAMES = [
    "Kiran", "Samar", "Arya", "Noor", "Manpreet", "Jashan",
    "Simran", "Harpreet", "Gurpreet", "Sukhdeep", "Navjot", "Kamal",
]

LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Reddy", "Nair", "Iyer", "Kulkarni",
    "Deshmukh", "Gupta", "Mehta", "Joshi", "Singh", "Kapoor", "Malhotra",
    "Chatterjee", "Banerjee", "Das", "Rao", "Menon", "Agarwal",
]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 2)


def generate_users(n_users: int = 2000, rng: np.random.Generator = None) -> pd.DataFrame:
    """Generate Indian users dataset."""
    rows = []
    genders = ["male", "female", "none"]
    probs = [0.42, 0.42, 0.16]

    for code in range(n_users):
        gender = rng.choice(genders, p=probs)
        if gender == "male":
            first = rng.choice(MALE_FIRST_NAMES)
        elif gender == "female":
            first = rng.choice(FEMALE_FIRST_NAMES)
        else:
            first = rng.choice(NONE_FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        company = rng.choice(INDIAN_COMPANIES)
        age = int(rng.integers(21, 63))
        rows.append(
            {
                "code": code,
                "company": company,
                "name": f"{first} {last}",
                "gender": gender,
                "age": age,
            }
        )
    return pd.DataFrame(rows)


def generate_flights_and_hotels(
    users_df: pd.DataFrame,
    n_trips: int = 40000,
    rng: np.random.Generator = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate paired Indian flights and hotel bookings."""
    cities = list(INDIAN_CITIES.keys())
    airlines = list(INDIAN_AIRLINES.keys())
    ftypes = list(FLIGHT_TYPES.keys())

    # Precompute route distances and durations
    route_info = {}
    for c1 in cities:
        for c2 in cities:
            if c1 != c2:
                dist = haversine_km(*INDIAN_CITIES[c1], *INDIAN_CITIES[c2])
                dur = round(0.45 + dist / 750.0, 2)
                route_info[(c1, c2)] = (dist, dur)

    start_date = datetime(2023, 1, 1)
    total_days = 1095  # 3 years: 2023-2025

    user_codes = users_df["code"].values
    user_companies = users_df.set_index("code")["company"].to_dict()

    # Company-specific hotel tier affinity for realistic personalisation
    company_hotel_bias = {
        "TCS": 0,           # prefers index 0 (luxury) slightly
        "Infosys": 1,       # prefers index 1 (business)
        "Wipro": 1,
        "Reliance Industries": 0,
        "Zomato": 1,
    }

    flight_rows = []
    hotel_rows = []

    for travel_code in range(n_trips):
        user_code = int(rng.choice(user_codes))
        origin = rng.choice(cities)
        dest_choices = [c for c in cities if c != origin]
        dest = rng.choice(dest_choices)

        day_offset = int(rng.integers(0, total_days))
        trip_date = start_date + timedelta(days=day_offset)
        date_str = trip_date.strftime("%m/%d/%Y")

        month = trip_date.month
        dow = trip_date.weekday()
        seasonal = 1.14 if month in (5, 6, 10, 11, 12) else 1.0
        weekend = 1.09 if dow in (4, 5, 6) else 1.0

        # Outbound + return legs (like the original dataset)
        for leg_origin, leg_dest in [(origin, dest), (dest, origin)]:
            dist, dur = route_info[(leg_origin, leg_dest)]
            airline = rng.choice(airlines)
            ftype = rng.choice(ftypes, p=[0.60, 0.25, 0.15])

            base_price = 1800.0 + dist * 4.2
            noise = float(rng.normal(1.0, 0.025))
            price = round(
                max(
                    1500.0,
                    base_price
                    * FLIGHT_TYPES[ftype]
                    * INDIAN_AIRLINES[airline]
                    * seasonal
                    * weekend
                    * noise,
                ),
                2,
            )

            flight_rows.append(
                {
                    "travelCode": travel_code,
                    "userCode": user_code,
                    "from": leg_origin,
                    "to": leg_dest,
                    "flightType": ftype,
                    "price": price,
                    "time": dur,
                    "distance": dist,
                    "agency": airline,
                    "date": date_str,
                }
            )

        # Hotel booking at destination
        comp = user_companies.get(user_code, "TCS")
        pref_idx = company_hotel_bias.get(comp, 0)
        p_pref = 0.72 if pref_idx == 0 else 0.28
        hotel_idx = 0 if rng.random() < p_pref else 1
        hotel_name, hotel_price = INDIAN_HOTELS[dest][hotel_idx]
        days = int(rng.integers(1, 6))
        total = round(hotel_price * days, 2)

        hotel_rows.append(
            {
                "travelCode": travel_code,
                "userCode": user_code,
                "name": hotel_name,
                "place": dest,
                "days": days,
                "price": hotel_price,
                "total": total,
                "date": date_str,
            }
        )

    return pd.DataFrame(flight_rows), pd.DataFrame(hotel_rows)


def main():
    rng = np.random.default_rng(42)
    out_dir = os.path.join(_PROJECT_ROOT, "artifacts", "data")
    os.makedirs(out_dir, exist_ok=True)

    print("Generating Indian users dataset...")
    users_df = generate_users(n_users=2000, rng=rng)
    users_path = os.path.join(out_dir, "users.csv")
    users_df.to_csv(users_path, index=False)
    print(f"  Saved {len(users_df):,} users -> {users_path}")

    print("Generating Indian flights & hotels datasets...")
    flights_df, hotels_df = generate_flights_and_hotels(
        users_df, n_trips=40000, rng=rng
    )
    flights_path = os.path.join(out_dir, "flights.csv")
    hotels_path = os.path.join(out_dir, "hotels.csv")
    flights_df.to_csv(flights_path, index=False)
    hotels_df.to_csv(hotels_path, index=False)
    print(f"  Saved {len(flights_df):,} flights -> {flights_path}")
    print(f"  Saved {len(hotels_df):,} hotels  -> {hotels_path}")


if __name__ == "__main__":
    main()
