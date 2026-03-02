"""
Real Estate Data Collector
Fetches median home prices for San Mateo and Albany, CA from Redfin Data Center
"""

import pandas as pd
import sqlite3
from datetime import datetime
from pathlib import Path
import requests
import io

REDFIN_DATA_URL = "https://redfin-public-data.s3.us-west-2.amazonaws.com/redfin_market_tracker/city_market_tracker.tsv000.gz"

DB_PATH = Path(__file__).parent.parent / "data" / "realestate.db"
TARGET_CITIES = [
    {"city": "San Mateo", "state": "CA"},
    {"city": "Albany", "state": "CA"},
]

def init_db():
    """Initialize SQLite database."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS median_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            period_begin DATE NOT NULL,
            period_end DATE NOT NULL,
            median_sale_price REAL,
            median_list_price REAL,
            median_ppsf REAL,
            homes_sold INTEGER,
            inventory INTEGER,
            days_on_market INTEGER,
            fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(city, state, period_end)
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL,
            state TEXT NOT NULL,
            prediction_date DATE NOT NULL,
            predicted_price REAL NOT NULL,
            lower_bound REAL,
            upper_bound REAL,
            model_version TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(city, state, prediction_date, model_version)
        )
    """)
    
    conn.commit()
    conn.close()
    print(f"Database initialized at {DB_PATH}")

def fetch_redfin_data():
    """Fetch latest data from Redfin Data Center."""
    print("Fetching data from Redfin...")
    
    response = requests.get(REDFIN_DATA_URL, timeout=120)
    response.raise_for_status()
    
    df = pd.read_csv(
        io.BytesIO(response.content),
        compression='gzip',
        sep='\t',
        low_memory=False
    )
    
    print(f"Fetched {len(df)} rows")
    return df

def filter_target_cities(df):
    """Filter for target cities with single-family homes."""
    filtered_dfs = []
    
    for target in TARGET_CITIES:
        city_df = df[
            (df['CITY'].str.lower() == target['city'].lower()) &
            (df['STATE_CODE'] == target['state']) &
            (df['PROPERTY_TYPE'] == 'Single Family Residential')
        ].copy()
        
        if not city_df.empty:
            filtered_dfs.append(city_df)
            print(f"Found {len(city_df)} records for {target['city']}, {target['state']}")
        else:
            print(f"No data found for {target['city']}, {target['state']}")
    
    if filtered_dfs:
        return pd.concat(filtered_dfs, ignore_index=True)
    return pd.DataFrame()

def store_data(df):
    """Store filtered data in SQLite database."""
    if df.empty:
        print("No data to store")
        return 0
    
    conn = sqlite3.connect(DB_PATH)
    
    records_added = 0
    for _, row in df.iterrows():
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO median_prices 
                (city, state, period_begin, period_end, median_sale_price, 
                 median_list_price, median_ppsf, homes_sold, inventory, days_on_market)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                row['CITY'],
                row['STATE_CODE'],
                row['PERIOD_BEGIN'],
                row['PERIOD_END'],
                row.get('MEDIAN_SALE_PRICE'),
                row.get('MEDIAN_LIST_PRICE'),
                row.get('MEDIAN_PPSF'),
                row.get('HOMES_SOLD'),
                row.get('INVENTORY'),
                row.get('MEDIAN_DOM')
            ))
            records_added += 1
        except Exception as e:
            print(f"Error inserting row: {e}")
    
    conn.commit()
    conn.close()
    print(f"Stored {records_added} records")
    return records_added

def update_data():
    """Main function to fetch and store latest data."""
    init_db()
    df = fetch_redfin_data()
    filtered_df = filter_target_cities(df)
    store_data(filtered_df)
    print("Data update complete!")

if __name__ == "__main__":
    update_data()
