#!/bin/bash
# Real Estate Dashboard Runner

cd "$(dirname "$0")"

echo "=== Real Estate Dashboard Setup ==="

# Install dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt

# Initialize and fetch data
echo "Fetching latest real estate data..."
python src/data_collector.py

# Train models and generate predictions
echo "Training ML models and generating predictions..."
python src/predictor.py

# Launch dashboard
echo "Starting dashboard..."
echo "Dashboard will be available at http://localhost:8501"
streamlit run src/dashboard.py --server.port 8501 --server.address 0.0.0.0
