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

# Catálogo amplio de 33 aeropuertos (Código IATA primero para búsqueda rápida)
AIRPORTS_META = {
    # Colombia
    "BOG": ("BOG - Bogotá, Colombia", "COL"),
    "MDE": ("MDE - Medellín, Colombia", "COL"),
    "BGA": ("BGA - Bucaramanga, Colombia", "COL"),
    "CLO": ("CLO - Cali, Colombia", "COL"),
    "CTG": ("CTG - Cartagena, Colombia", "COL"),
    "BAQ": ("BAQ - Barranquilla, Colombia", "COL"),
    # Sudamérica & Centroamérica
    "GRU": ("GRU - São Paulo, Brasil", "SAM"),
    "GIG": ("GIG - Río de Janeiro, Brasil", "SAM"),
    "EZE": ("EZE - Buenos Aires, Argentina", "SAM"),
    "SCL": ("SCL - Santiago, Chile", "SAM"),
    "LIM": ("LIM - Lima, Perú", "SAM"),
    "UIO": ("UIO - Quito, Ecuador", "SAM"),
    "PTY": ("PTY - Ciudad de Panamá, Panamá", "CAM"),
    "CUN": ("CUN - Cancún, México", "CAM"),
    "MEX": ("MEX - Ciudad de México, México", "CAM"),
    # Norteamérica
    "MIA": ("MIA - Miami, EE. UU.", "NAM"),
    "JFK": ("JFK - Nueva York, EE. UU.", "NAM"),
    "LAX": ("LAX - Los Ángeles, EE. UU.", "NAM"),
    "YYZ": ("YYZ - Toronto, Canadá", "NAM"),
    # Europa
    "MAD": ("MAD - Madrid, España", "EUR"),
    "BCN": ("BCN - Barcelona, España", "EUR"),
    "LHR": ("LHR - Londres, Reino Unido", "EUR"),
    "CDG": ("CDG - París, Francia", "EUR"),
    "FRA": ("FRA - Fráncfort, Alemania", "EUR"),
    "AMS": ("AMS - Ámsterdam, Países Bajos", "EUR"),
    # Asia & Medio Oriente
    "CGK": ("CGK - Yakarta, Indonesia", "ASI"),
    "YIA": ("YIA - Yogyakarta, Indonesia", "ASI"),
    "DPS": ("DPS - Denpasar / Bali, Indonesia", "ASI"),
    "SIN": ("SIN - Singapur, Singapur", "ASI"),
    "NRT": ("NRT - Tokio Narita, Japón", "ASI"),
    "ICN": ("ICN - Seúl Incheon, Corea del Sur", "ASI"),
    "DXB": ("DXB - Dubái, Emiratos Árabes", "MEA"),
    "DOH": ("DOH - Doha, Catar", "MEA"),
}

# Tarifas específicas prioritarias (Origen, Destino): (Precio Base USD, Meta USD)
SPECIFIC_BENCHMARKS = {
    ("BOG", "GRU"): (480.0, 420.0),
    ("GRU", "BOG"): (485.0, 420.0),
    ("BOG", "CGK"): (1320.0, 1150.0),
    ("CGK", "BOG"): (1310.0, 1150.0),
    ("BGA", "CGK"): (1390.0, 1210.0),
    ("MDE", "CGK"): (1350.0, 1180.0),
    ("CTG", "CGK"): (1290.0, 1120.0),
    ("BOG", "YIA"): (1380.0, 1200.0),
    ("MDE", "MAD"): (760.0, 680.0),
    ("BOG", "MAD"): (740.0, 650.0),
    ("BOG", "MIA"): (310.0, 260.0),
    ("BOG", "PTY"): (240.0, 195.0),
    ("BOG", "MDE"): (65.0, 52.0),
    ("BOG", "BGA"): (60.0, 48.0),
}

# Matriz estimada por par de regiones para cualquier otra combinación
REGION_BASE_FARES = {
    ("COL", "COL"): (65.0, 52.0),
    ("COL", "CAM"): (290.0, 240.0),
    ("COL", "SAM"): (460.0, 395.0),
    ("COL", "NAM"): (410.0, 350.0),
    ("COL", "EUR"): (790.0, 690.0),
    ("COL", "MEA"): (1150.0, 990.0),
    ("COL", "ASI"): (1350.0, 1170.0),
    ("SAM", "EUR"): (860.0, 750.0),
    ("SAM", "ASI"): (1280.0, 1110.0),
    ("NAM", "EUR"): (640.0, 540.0),
    ("NAM", "ASI"): (1050.0, 910.0),
    ("EUR", "ASI"): (780.0, 670.0),
    ("MEA", "ASI"): (540.0, 460.0),
    ("ASI", "ASI"): (180.0, 145.0),
}


def get_route_benchmark(origin: str, destination: str) -> tuple[float, float]:
    """Obtiene el precio base y la meta de compra para cualquier par de aeropuertos."""
    if (origin, destination) in SPECIFIC_BENCHMARKS:
        return SPECIFIC_BENCHMARKS[(origin, destination)]

    reg_o = AIRPORTS_META[origin][1]
    reg_d = AIRPORTS_META[destination][1]

    if (reg_o, reg_d) in REGION_BASE_FARES:
        return REGION_BASE_FARES[(reg_o, reg_d)]
    if (reg_d, reg_o) in REGION_BASE_FARES:
        return REGION_BASE_FARES[(reg_d, reg_o)]

    return (650.0, 560.0)


@st.cache_data(ttl=3600)
def load_or_build_route_series(origin: str, destination: str, csv_path: str) -> pd.DataFrame:
    """Usa datos históricos del CSV si existen para esa ruta; de lo contrario modela 30 días."""
    if os.path.exists(csv_path):
        df = pd.read_csv(csv_path)
        sub = df[(df["origin"] == origin) & (df["destination"] == destination)].copy()
        if len(sub) >= 10:
            sub["timestamp_utc"] = pd.to_datetime(sub["timestamp_utc"], format="mixed", utc=True)
            return sub.sort_values("timestamp_utc")

    base_price, target_usd = get_route_benchmark(origin, destination)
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


st.title("✈️ Automated Flight Price Tracker & Global Route Explorer")
st.markdown(
    "Select from **33 international and regional airports** below (or swap directions with one click) "
    "to analyze 30-day fare trends, 7-day moving averages, and deal alerts."
)

airport_codes = list(AIRPORTS_META.keys())

col_ctrl1, col_swap, col_ctrl2, col_ctrl3 = st.columns([1.3, 0.35, 1.3, 1.0])

if "origin_idx" not in st.session_state:
    st.session_state.origin_idx = airport_codes.index("BOG")
if "dest_idx" not in st.session_state:
    st.session_state.dest_idx = airport_codes.index("CGK")

with col_swap:
    st.markdown("<div style='margin-top: 28px;'></div>", unsafe_allow_html=True)
    if st.button("⇄ Swap", help="Invert Origin and Destination"):
        st.session_state.origin_idx, st.session_state.dest_idx = (
            st.session_state.dest_idx,
            st.session_state.origin_idx,
        )

with col_ctrl1:
    origin = st.selectbox(
        "Origin Airport",
        options=airport_codes,
        index=st.session_state.origin_idx,
        format_func=lambda code: AIRPORTS_META[code][0],
    )
    st.session_state.origin_idx = airport_codes.index(origin)

with col_ctrl2:
    destination = st.selectbox(
        "Destination Airport",
        options=airport_codes,
        index=st.session_state.dest_idx,
        format_func=lambda code: AIRPORTS_META[code][0],
    )
    st.session_state.dest_idx = airport_codes.index(destination)

if origin == destination:
    st.warning("Origin and Destination are identical. Please select two different airports.")
    st.stop()

df_route = load_or_build_route_series(origin, destination, CSV_PATH)
default_target = float(df_route["target_usd"].iloc[-1])

with col_ctrl3:
    custom_target = st.number_input(
        "Buy Alert Threshold (USD)",
        min_value=20.0,
        max_value=8000.0,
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
fig, ax = plt.subplots(figsize=(10.5, 4.3))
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
