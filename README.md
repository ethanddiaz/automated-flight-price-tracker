# ✈️ Automated Flight Price Tracker & Analytics Pipeline

An end-to-end automated data engineering and analytics pipeline that tracks daily international flight fares from **Google Flights (via SerpApi)**, stores historical time-series observations, computes statistical buy-alert thresholds, and serves an interactive route explorer on **Streamlit Community Cloud**.

🔗 **Live Interactive Dashboard:** [https://ed-flight-price-tracker.streamlit.app/](https://ed-flight-price-tracker.streamlit.app/)

---

## 📊 Automated Daily Price Trend
![Daily Flight Price Trend](assets/price_trend.png)
*(Automatically updated every day at 13:00 UTC / 08:00 COT via GitHub Actions)*

---

## 🏗️ System Architecture

1. **Automated Ingestion (`tracker.py`):**
   - Queries real-time lowest fares from **Google Flights** via **SerpApi** (`SERPAPI_KEY`) for target corridors (`BOG → GRU`, `BOG → CGK`, `MDE → MAD`) at a 45-day forward booking window.
   - Includes a statistical seasonality fallback engine (`Simulated_Market_Model`) to ensure uninterrupted pipeline execution if API quotas are reached.
   - Appends structured observations to `data/flight_prices.csv` with source lineage tracking (`Google_Flights_SerpApi` vs. `Simulated_Market_Model`).

2. **Statistical Analysis & Visualization (`analyze_trends.py`):**
   - Computes 7-day rolling averages, historical minimums, and target-price deal flags using `Pandas`.
   - Generates and refreshes the static multi-route trend chart (`assets/price_trend.png`) with `Matplotlib`.

3. **CI/CD Orchestration (`.github/workflows/daily_tracker.yml`):**
   - Scheduled `cron` job running daily via **GitHub Actions** (`workflow_dispatch` also enabled for on-demand runs).
   - Automatically commits and pushes updated CSV records and trend charts back to the repository.

4. **Interactive Web Application (`app.py`):**
   - Built with **Streamlit**, featuring **33 international and regional airports** across Latin America, North America, Europe, Asia, and the Middle East.
   - Supports one-click origin/destination swapping (`⇄ Swap`), custom buy-alert thresholds, KPI delta cards, and raw historical data inspection.

---

## 🛠️ Tech Stack

- **Language:** Python 3.11
- **Data Processing & Visualization:** Pandas, Matplotlib
- **External Data Source:** Google Flights API (via SerpApi)
- **Web App & Deployment:** Streamlit, Streamlit Community Cloud
- **Automation / CI/CD:** GitHub Actions

---

## ⚙️ Local Setup & Configuration

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/ethanddiaz/automated-flight-price-tracker.git](https://github.com/ethanddiaz/automated-flight-price-tracker.git)
   cd automated-flight-price-tracker
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure your SerpApi key (optional — falls back to statistical model if omitted):**
   ```bash
   export SERPAPI_KEY="your_serpapi_key_here"
   ```

4. **Run the pipeline and launch the dashboard locally:**
   ```bash
   python tracker.py
   python analyze_trends.py
   streamlit run app.py
   ```
