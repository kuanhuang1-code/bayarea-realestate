"""
Real Estate Price Predictor
Time series forecasting using Prophet for median home prices
"""

import pandas as pd
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
import pickle

try:
    from prophet import Prophet
except ImportError:
    Prophet = None
    print("Prophet not installed. Run: pip install prophet")

DB_PATH = Path(__file__).parent.parent / "data" / "realestate.db"
MODELS_PATH = Path(__file__).parent.parent / "models"

def get_training_data(city, state="CA"):
    """Get historical data for a specific city."""
    conn = sqlite3.connect(DB_PATH)
    
    query = """
        SELECT period_end as ds, median_sale_price as y
        FROM median_prices
        WHERE city = ? AND state = ? AND median_sale_price IS NOT NULL
        ORDER BY period_end
    """
    
    df = pd.read_sql_query(query, conn, params=(city, state))
    conn.close()
    
    df['ds'] = pd.to_datetime(df['ds'])
    return df

def train_model(city, state="CA"):
    """Train Prophet model for a specific city."""
    if Prophet is None:
        print("Prophet not available")
        return None
    
    df = get_training_data(city, state)
    
    if len(df) < 10:
        print(f"Not enough data for {city}, {state} ({len(df)} records)")
        return None
    
    print(f"Training model for {city}, {state} with {len(df)} records")
    
    model = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=False,
        daily_seasonality=False,
        changepoint_prior_scale=0.05,
        interval_width=0.95
    )
    
    model.fit(df)
    
    # Save model
    MODELS_PATH.mkdir(parents=True, exist_ok=True)
    model_file = MODELS_PATH / f"{city.lower().replace(' ', '_')}_{state.lower()}_model.pkl"
    
    with open(model_file, 'wb') as f:
        pickle.dump(model, f)
    
    print(f"Model saved to {model_file}")
    return model

def load_model(city, state="CA"):
    """Load trained model for a city."""
    model_file = MODELS_PATH / f"{city.lower().replace(' ', '_')}_{state.lower()}_model.pkl"
    
    if not model_file.exists():
        print(f"No model found for {city}, {state}. Training new model...")
        return train_model(city, state)
    
    with open(model_file, 'rb') as f:
        model = pickle.load(f)
    
    return model

def predict(city, state="CA", periods=180):
    """Generate predictions for a city."""
    model = load_model(city, state)
    
    if model is None:
        return None
    
    future = model.make_future_dataframe(periods=periods, freq='D')
    forecast = model.predict(future)
    
    return forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']]

def store_predictions(city, state, forecast, model_version="prophet_v1"):
    """Store predictions in database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Only store future predictions
    today = datetime.now().date()
    future_forecast = forecast[forecast['ds'].dt.date > today]
    
    records_added = 0
    for _, row in future_forecast.iterrows():
        try:
            cursor.execute("""
                INSERT OR REPLACE INTO predictions 
                (city, state, prediction_date, predicted_price, lower_bound, upper_bound, model_version)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                city,
                state,
                row['ds'].strftime('%Y-%m-%d'),
                row['yhat'],
                row['yhat_lower'],
                row['yhat_upper'],
                model_version
            ))
            records_added += 1
        except Exception as e:
            print(f"Error inserting prediction: {e}")
    
    conn.commit()
    conn.close()
    print(f"Stored {records_added} predictions for {city}, {state}")
    return records_added

def update_predictions():
    """Update predictions for all target cities."""
    cities = [
        {"city": "San Mateo", "state": "CA"},
        {"city": "Albany", "state": "CA"},
    ]
    
    for target in cities:
        print(f"\nProcessing {target['city']}, {target['state']}...")
        
        # Train/update model
        model = train_model(target['city'], target['state'])
        
        if model:
            # Generate predictions (6 months out)
            forecast = predict(target['city'], target['state'], periods=180)
            
            if forecast is not None:
                store_predictions(target['city'], target['state'], forecast)

if __name__ == "__main__":
    update_predictions()
