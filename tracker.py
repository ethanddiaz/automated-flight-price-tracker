import os
import csv
import random
from datetime import datetime, timedelta, timezone
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
CSV_PATH = os.path.join(DATA_DIR, "flight_prices.csv")

ROUTES = [
    {"origin": "BOG", "destination": "GRU", "target_usd": 420.0, "base_price": 480.0},
    {"origin": "BOG", "destination": "CGK", "target_usd": 1150.0, "base_price": 1320.0},
    {"origin": "MDE", "destination": "MAD", "target_usd": 680.0, "base_price": 760.0},
]

CSV_HEADERS = [
    "timestamp_utc",
    "route",
    "origin",
    "destination",
    "departure_date",
    "price_usd",
    "target_usd",
    "deal_alert",
    "data_source",
]


def fetch_google_flights_price(origin: str, destination: str, departure_date: str) -> float | None:
    """Consulta tarifas reales en Google Flights mediante SerpApi."""
    api_key = os.getenv("SERPAPI_KEY")
    if not api_key:
        return None

    params = {
        "engine": "google_flights",
        "departure_id": origin,
        "arrival_id": destination,
        "outbound_date": departure_date,
        "type": "2",  # 2 = Solo ida (One-way)
        "currency": "USD",
        "hl": "en",
        "api_key": api_key,
    }

    try:
        response = requests.get("https://serpapi.com/search.json", params=params, timeout=25)
        response.raise_for_status()
        data = response.json()

        flights = data.get("best_flights") or data.get("other_flights") or []
        prices = [float(f["price"]) for f in flights if "price" in f]
        return round(min(prices), 2) if prices else None
    except Exception as exc:
        print(f"[WARN] SerpApi falló para {origin}->{destination}: {exc}")
        return None


def simulate_market_price(base_price: float, date_obj: datetime) -> float:
    """Respaldo estadístico si no hay clave API o se alcanzó el límite mensual."""
    weekday_factor = -0.06 if date_obj.weekday() in (1, 2) else (0.07 if date_obj.weekday() in (4, 5) else 0.0)
    noise = random.uniform(-0.08, 0.09)
    return round(base_price * (1 + weekday_factor + noise), 2)


def run_tracker() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    file_exists = os.path.exists(CSV_PATH) and os.path.getsize(CSV_PATH) > 0

    now_utc = datetime.now(timezone.utc)
    timestamp_str = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    departure_date = (now_utc + timedelta(days=45)).strftime("%Y-%m-%d")

    with open(CSV_PATH, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADERS)
        if not file_exists:
            writer.writeheader()

        for r in ROUTES:
            origin = r["origin"]
            destination = r["destination"]
            target = r["target_usd"]

            real_price = fetch_google_flights_price(origin, destination, departure_date)

            if real_price is not None:
                price = real_price
                source = "Google_Flights_SerpApi"
            else:
                price = simulate_market_price(r["base_price"], now_utc)
                source = "Simulated_Market_Model"

            is_deal = price <= target

            writer.writerow({
                "timestamp_utc": timestamp_str,
                "route": f"{origin}->{destination}",
                "origin": origin,
                "destination": destination,
                "departure_date": departure_date,
                "price_usd": price,
                "target_usd": target,
                "deal_alert": is_deal,
                "data_source": source,
            })

            print(f"[{timestamp_str}] {origin}->{destination} | ${price:.2f} USD | Source: {source} | Deal: {is_deal}")


if __name__ == "__main__":
    run_tracker()
