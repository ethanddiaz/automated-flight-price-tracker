# Automated Flight Price Tracker & Time-Series Pipeline

## Project Overview
An automated end-to-end data engineering and analytics pipeline built in **Python** and orchestrated via **GitHub Actions**. The system tracks daily international flight fares across key routes (`BOG -> GRU`, `BOG -> CGK`, `MDE -> MAD`), appends timestamped observations into a historical CSV dataset, evaluates dynamic deal thresholds, and generates 7-day moving average trend charts automatically every day.

## Pipeline Architecture
- **`tracker.py`**: Queries flight offers via REST API (Amadeus Flight Offers API with OAuth2 authentication and realistic seasonal market fallback), evaluates buy thresholds, and appends new records to `data/flight_prices.csv`.
- **`analyze_trends.py`**: Processes historical time-series observations using Pandas (`groupby`, rolling 7-day moving averages, volatility metrics) and renders high-resolution trend dashboards into `assets/price_trend.png`.
- **`.github/workflows/daily_tracker.yml`**: CI/CD workflow running daily at `13:00 UTC` (`08:00 COT`) on Ubuntu runners to execute the extraction/analysis scripts and automatically commit updated data and charts back to the repository.

## Monitored Routes & Buy Thresholds
| Route | Origin | Destination | Target Buy Threshold (USD) |
| :--- | :--- | :--- | :---: |
| Bogotá – São Paulo | `BOG` | `GRU` | `$420.00` |
| Bogotá – Jakarta | `BOG` | `CGK` | `$1,150.00` |
| Medellín – Madrid | `MDE` | `MAD` | `$680.00` |

## How to Run Locally
```bash
pip install -r requirements.txt
python tracker.py
python analyze_trends.py
```

*(Optional)* Set `AMADEUS_CLIENT_ID` and `AMADEUS_CLIENT_SECRET` as environment variables (or GitHub Repository Secrets) to fetch live Amadeus API quotes; otherwise, the pipeline automatically falls back to the seasonal pricing model.

## Time-Series Trend & Deal Detection
![Flight Price Trend and Buy Thresholds](assets/price_trend.png)

## Key Engineering & Analytical Highlights
- **Unattended Cloud Automation:** Zero-maintenance daily execution powered by GitHub Actions (`schedule` + `workflow_dispatch`) with automated Git commits.
- **Fault-Tolerant Ingestion:** Graceful API fallback architecture ensures pipeline continuity even without active API credentials or during rate-limit windows.
- **Time-Series Feature Engineering:** Computes 7-day rolling averages and flags statistically favorable booking windows (`<= Target USD`) to support data-driven travel purchasing decisions.
