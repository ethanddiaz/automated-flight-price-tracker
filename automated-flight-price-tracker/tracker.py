import os
import random
from datetime import datetime, timedelta, timezone
import requests
import pandas as pd

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
CSV_PATH = os.path.join(DATA_DIR, "flight_prices.csv")
os.makedirs(DATA_DIR, exist_ok=True)

ROUTES = [
    {"origin": "BOG", "destination": "GRU", "target_usd": 420.0, "base_price": 480.0},
    {"origin": "BOG", "destination": "CGK", "target_usd": 1150.0, "base_price": 1320.0},
    {"origin": "MDE", "destination": "MAD", "target_usd": 680.0, "base_price": 760.0},
]


def get_amadeus_token(client_id: str, client_secret: str) -> str:
    url = "https://test.api.amadeus.com/v1/security/oauth2/token"
    payload = {
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
    }
    response = requests.post(url, data=payload, timeout=15)
    response.raise_for_status()
    return response.json()["access_token"]


def fetch_amadeus_price(token: str, origin: str, destination: str, departure_date: str) -> float:
    url = "https://test.api.amadeus.com/v2/shopping/flight-offers"
    headers = {"Authorization": f"Bearer {token}"}
    params = {
        "originLocationCode": origin,
        "destinationLocationCode": destination,
        "departureDate": departure_date,
        "adults": 1,
        "currencyCode": "USD",
        "max": 1,
    }
    response = requests.get(url, headers=headers, params=params, timeout=20)
    response.raise_for_status()
    offers = response.json().get("data", [])
    if not offers:
        raise ValueError("No flight offers returned by API.")
    return float(offers[0]["price"]["total"])


def simulate_market_price(base_price: float, run_date: datetime) -> float:
    # Aplica variación realista según día de la semana (martes/miércoles suelen ser más bajos)
    weekday_factor = -0.06 if run_date.weekday() in (1, 2) else (0.07 if run_date.weekday() in (4, 5) else 0.0)
    noise = random.uniform(-0.08, 0.09)
    return round(base_price * (1 + weekday_factor + noise), 2)


def run_tracker():
    client_id = os.getenv("AMADEUS_CLIENT_ID")
    client_secret = os.getenv("AMADEUS_CLIENT_SECRET")
    now_utc = datetime.now(timezone.utc)
    departure_date = (now_utc + timedelta(days=45)).strftime("%Y-%m-%d")

    token = None
    if client_id and client_secret:
        try:
            token = get_amadeus_token(client_id, client_secret)
            print("Connected to Amadeus Flight Offers API.")
        except Exception as exc:
            print(f"API auth fallback triggered: {exc}")

    records = []
    for route in ROUTES:
        source = "Amadeus_API"
        if token:
            try:
                price = fetch_amadeus_price(token, route["origin"], route["destination"], departure_date)
            except Exception:
                price = simulate_market_price(route["base_price"], now_utc)
                source = "Simulated_Market_Model"
        else:
            price = simulate_market_price(route["base_price"], now_utc)
            source = "Simulated_Market_Model"

        is_deal = price <= route["target_usd"]
        records.append({
            "timestamp_utc": now_utc.strftime("%Y-%m-%d %H:%M:%S"),
            "origin": route["origin"],
            "destination": route["destination"],
            "departure_date": departure_date,
            "price_usd": price,
            "target_usd": route["target_usd"],
            "is_deal": is_deal,
            "data_source": source,
        })

        status = "DEAL ALERT!" if is_deal else "Monitoring"
        print(f"[{status}] {route['origin']}->{route['destination']} ({departure_date}): ${price:.2f} USD (Target: ${route['target_usd']:.2f})")

    df_new = pd.DataFrame(records)
    if os.path.exists(CSV_PATH):
        df_existing = pd.read_csv(CSV_PATH)
        df_combined = pd.concat([df_existing, df_new], ignore_index=True)
    else:
        df_combined = df_new

    df_combined.to_csv(CSV_PATH, index=False)
    print(f"\nSaved {len(df_new)} records to {CSV_PATH} (Total historical rows: {len(df_combined)}).")


if __name__ == "__main__":
    run_tracker()