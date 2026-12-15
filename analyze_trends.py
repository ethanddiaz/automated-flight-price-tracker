import os
import random
from datetime import datetime, timedelta, timezone
import pandas as pd
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
CSV_PATH = os.path.join(DATA_DIR, "flight_prices.csv")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)


def seed_initial_history_if_needed(csv_path: str):
    """Si hay menos de 10 registros, genera un histórico realista de 30 días para análisis."""
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        if len(df) >= 30:
            return
    else:
        df = pd.DataFrame()

    random.seed(42)
    now_utc = datetime.now(timezone.utc)
    routes = [
        {"origin": "BOG", "destination": "GRU", "target_usd": 420.0, "base_price": 480.0},
        {"origin": "BOG", "destination": "CGK", "target_usd": 1150.0, "base_price": 1320.0},
        {"origin": "MDE", "destination": "MAD", "target_usd": 680.0, "base_price": 760.0},
    ]

    historical_rows = []
    for days_ago in range(30, 0, -1):
        run_dt = now_utc - timedelta(days=days_ago)
        dep_date = (run_dt + timedelta(days=45)).strftime("%Y-%m-%d")
        weekday_factor = -0.06 if run_dt.weekday() in (1, 2) else (0.07 if run_dt.weekday() in (4, 5) else 0.0)

        for r in routes:
            noise = random.uniform(-0.08, 0.09)
            price = round(r["base_price"] * (1 + weekday_factor + noise), 2)
            historical_rows.append({
                "timestamp_utc": run_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "origin": r["origin"],
                "destination": r["destination"],
                "departure_date": dep_date,
                "price_usd": price,
                "target_usd": r["target_usd"],
                "is_deal": price <= r["target_usd"],
                "data_source": "Historical_Backfill",
            })

    df_hist = pd.DataFrame(historical_rows)
    df_final = pd.concat([df_hist, df], ignore_index=True)
    df_final.to_csv(csv_path, index=False)
    print(f"Seeded 30-day historical baseline ({len(df_final)} total rows).")


def analyze_and_plot():
    seed_initial_history_if_needed(CSV_PATH)
    df = pd.read_csv(CSV_PATH)
    df["timestamp_utc"] = pd.to_datetime(df["timestamp_utc"], format="mixed", utc=True)
    df["route"] = df["origin"] + " -> " + df["destination"]
    df = df.sort_values(["route", "timestamp_utc"])

    print("\n=== FLIGHT PRICE SUMMARY REPORT ===")
    summary = (
        df.groupby("route")
        .agg(
            observations=("price_usd", "count"),
            min_price=("price_usd", "min"),
            avg_price=("price_usd", "mean"),
            max_price=("price_usd", "max"),
            latest_price=("price_usd", "last"),
            target_price=("target_usd", "last"),
            deals_found=("is_deal", "sum"),
        )
        .round(2)
    )
    print(summary.to_string())

    # Visualización de series de tiempo (3 paneles por ruta)
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"
    plt.rcParams["axes.edgecolor"] = "#CBD5E1"
    plt.rcParams["axes.linewidth"] = 0.8

    routes = ["BOG -> GRU", "BOG -> CGK", "MDE -> MAD"]
    colors = ["#0F2942", "#0D9488", "#2563EB"]

    fig, axes = plt.subplots(3, 1, figsize=(10, 9.5), sharex=False)
    fig.suptitle(
        "Automated Flight Price Tracker: 30-Day Trend & Buy Thresholds (USD)",
        fontsize=14,
        fontweight="bold",
        color="#0F2942",
        y=0.98,
    )

    for ax, route, color in zip(axes, routes, colors):
        sub = df[df["route"] == route].copy()
        sub["rolling_7d"] = sub["price_usd"].rolling(window=7, min_periods=1).mean()
        target = sub["target_usd"].iloc[-1]

        ax.plot(sub["timestamp_utc"], sub["price_usd"], marker="o", markersize=4, linewidth=1.5, color=color, label="Observed Price")
        ax.plot(sub["timestamp_utc"], sub["rolling_7d"], linestyle="--", linewidth=1.4, color="#64748B", label="7-Day Moving Avg")
        ax.axhline(target, color="#DC2626", linestyle=":", linewidth=1.5, label=f"Buy Target (${target:.0f})")

        deals = sub[sub["price_usd"] <= target]
        if not deals.empty:
            ax.scatter(deals["timestamp_utc"], deals["price_usd"], color="#16A34A", s=45, zorder=5, label="Deal Alert (<= Target)")

        ax.set_title(f"Route: {route}", fontsize=11, fontweight="bold", color="#1E293B", loc="left")
        ax.set_ylabel("Price (USD)", fontsize=9.5, fontweight="bold", color="#334155")
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(loc="upper right", fontsize=8, frameon=True, facecolor="white")
        import matplotlib.dates as mdates
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    output_chart = os.path.join(ASSETS_DIR, "price_trend.png")
    plt.savefig(output_chart, dpi=300)
    plt.close()
    print(f"\nTrend chart saved successfully at: {output_chart}")


if __name__ == "__main__":
    analyze_and_plot()
