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


@st.cache_data
def load_or_build_route_series(origin: str, destination: str, csv_path: str) -> pd.DataFrame:
    """Usa datos históricos del CSV si existen para esa ruta; de lo contrario modela 30 días."""
    if os.path.exists(csv_path):
        df = pd.
