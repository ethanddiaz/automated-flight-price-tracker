import os
import random
from datetime import datetime, timedelta, timezone
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import streamlit as st

st.set_page_config(page_title="Flight Price Tracker", page_icon="✈️", layout="wide")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "data", "flight_prices.csv")

AIRPORTS = {
    "BOG": "Bogotá, Colombia (BOG)",
    "MDE": "Medellín, Colombia (MDE)",
    "CGK": "Jakarta, Indonesia (CGK)",
    "GRU": "São Paulo, Brazil (GRU)",
}

# Precios base y metas sugeridas por par de rutas (USD)
ROUTE_BENCHMARKS = {
    ("BOG", "GRU"): (480.0, 420.0),
    ("GRU", "BOG"): (485.0, 420.0),
    ("BOG", "CGK"): (1320.0, 1150.0),
    ("CGK", "BOG"): (1310.0, 1150.0),
    ("MDE", "GRU"): (510.0, 445.0),
    ("GRU", "MDE"): (515.0, 445.0),
    ("MDE", "CGK"): (1360.0, 1190.0),
    ("CGK", "MDE"): (1350.0, 1190.0),
    ("BOG", "MDE"): (65.0, 52.0),
    ("MDE", "BOG"): (65.0, 52.0),
    ("GRU", "CGK"): (1240.0, 1080.0),
    ("CGK", "GRU"): (1235.0, 1080.0),
}


@st.cache_data
def load_or_build_route_series(origin: str, destination: str, csv_path: str) -> pd.DataFrame:
    """Usa datos reales del CSV si existen para esa ruta; de lo contrario genera la serie de 30 días."""
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        sub = df[(df["origin"] == origin) & (df["destination"] == destination)].copy()
        if len(sub) >= 10:
            sub["timestamp_utc"] = pd.to_datetime(sub["timestamp_utc"])
            return sub.sort_values("timestamp_utc")

    base_price, target_usd = ROUTE_BENCHMARKS.get((origin, destination), (600.0, 520.0))
    rng = random.Random(f"{origin}-{destination}")
    now_utc = datetime.now(timezone.utc)
    rows = []

    for days_ago in range(30, -1, -1):
        dt = now_utc - timedelta(days=days_ago)
        weekday_factor = -0.06 if dt.weekday() in (1, 2) else (0.07 if dt.weekday() in (4, 5) else 0.0)
        noise = rng.uniform(-0.08, 0.09)
        price = round(base_price * (1 + weekday_factor + noise), 2)
        rows.append({
            "timestamp_utc": dt,
            "origin": origin,
            "destination": destination,
            "price_usd": price,
            "target_usd": target_usd,
        })

    return pd.DataFrame(rows)


st.title("✈️ Automated Flight Price Tracker & Route Explorer")
st.markdown("Select any **Origin** and **Destination** airport below to analyze 30-day fare trends, moving averages, and deal alerts.")

col_ctrl1, col_ctrl2, col_ctrl3 = st.columns([1.2, 1.2, 1])

with col_ctrl1:
    origin = st.selectbox(
        "Origin Airport",
        options=list(AIRPORTS.keys()),
        index=0,
        format_func=lambda code: AIRPORTS[code],
    )

with col_ctrl2:
    available_destinations = [code for code in AIRPORTS.keys() if code != origin]
    destination = st.selectbox(
        "Destination Airport",
        options=available_destinations,
        index=1 if "CGK" in available_destinations else 0,
        format_func=lambda code: AIRPORTS[code],
    )

df_route = load_or_build_route_series(origin, destination, CSV_PATH)
default_target = float(df_route["target_usd"].iloc[-1])

with col_ctrl3:
    custom_target = st.number_input(
        "Buy Alert Threshold (USD)",
        min_value=20.0,
        max_value=5000.0,
        value=default_target,
        step=10.0,
    )

df_route["rolling_7d"] = df_route["price_usd"].rolling(window=7, min_periods=1).mean()
df_route["is_deal"] = df_route["price_usd"] <= custom_target

latest_price = float(df_route["price_usd"].iloc[-1])
min_price = float(df_route["price_usd"].min())
avg_price = float(df_route["price_usd"].mean())
deals_count = int(df_route["is_deal"].sum())

# Tarjetas KPI
m1, m2, m3, m4 = st.columns(4)
m1.metric("Latest Fare", f"${latest_price:,.2f}", delta=f"{latest_price - avg_price:+.2f} vs avg", delta_color="inverse")
m2.metric("30-Day Lowest", f"${min_price:,.2f}")
m3.metric("30-Day Average", f"${avg_price:,.2f}")
m4.metric("Deal Alerts Found", f"{deals_count} days", delta="<= Target" if deals_count > 0 else "None")

# Gráfica interactiva
fig, ax = plt.subplots(figsize=(10, 4.2))
ax.plot(df_route["timestamp_utc"], df_route["price_usd"], marker="o", markersize=4.5, linewidth=1.8, color="#0F2942", label="Observed Fare (USD)")
ax.plot(df_route["timestamp_utc"], df_route["rolling_7d"], linestyle="--", linewidth=1.5, color="#64748B", label="7-Day Moving Avg")
ax.axhline(custom_target, color="#DC2626", linestyle=":", linewidth=1.6, label=f"Buy Threshold (${custom_target:,.0f})")

deals = df_route[df_route["is_deal"]]
if not deals.empty:
    ax.scatter(deals["timestamp_utc"], deals["price_usd"], color="#16A34A", s=55, zorder=5, label="Deal Alert (<= Threshold)")

ax.set_title(f"30-Day Price Trend: {origin} → {destination}", fontsize=12, fontweight="bold", color="#0F2942", loc="left")
ax.set_ylabel("Price (USD)", fontweight="bold")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
ax.grid(True, linestyle="--", alpha=0.35)
ax.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="white")
plt.tight_layout()

st.pyplot(fig)

with st.expander("View Raw Historical Observations"):
    display_df = df_route[["timestamp_utc", "origin", "destination", "price_usd", "rolling_7d", "is_deal"]].sort_values("timestamp_utc", ascending=False)
    st.dataframe(display_df, use_container_width=True)
