# Bay Area Real Estate Dashboard 🏠

Track and predict median single-family home prices in San Mateo and Albany, CA.

## Features

- **Historical Price Tracking**: View median sale prices over time from Redfin data
- **ML Price Predictions**: 6-month forecasts using Facebook Prophet
- **City Comparison**: Side-by-side analysis of both markets
- **Daily Updates**: Automated data refresh

## Quick Start

```bash
# One-command setup and launch
chmod +x run.sh
./run.sh
```

Dashboard will be available at: **http://localhost:8501**

## Manual Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Fetch initial data
python src/data_collector.py

# Train models and generate predictions
python src/predictor.py

# Launch dashboard
streamlit run src/dashboard.py
```

## Project Structure

```
realestate-dashboard/
├── data/                  # SQLite database
├── models/               # Trained Prophet models
├── src/
│   ├── data_collector.py # Redfin data fetcher
│   ├── predictor.py      # ML forecasting
│   └── dashboard.py      # Streamlit dashboard
├── requirements.txt
├── run.sh               # One-click runner
└── README.md
```

## Data Source

- **Redfin Data Center**: Free city-level market data updated weekly
- Filtered for single-family residential properties only

## Daily Updates

To set up daily automated updates, add this cron job:

```bash
0 6 * * * cd /path/to/realestate-dashboard && python src/data_collector.py && python src/predictor.py
```

## Tech Stack

- **Data**: Redfin Data Center (free CSV)
- **Storage**: SQLite
- **ML**: Facebook Prophet (time series forecasting)
- **Dashboard**: Streamlit + Plotly
