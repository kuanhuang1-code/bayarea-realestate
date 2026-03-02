#!/usr/bin/env python3
"""
Daily Update Script
Fetches latest data and updates predictions
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from data_collector import update_data
from predictor import update_predictions

def main():
    print("=" * 50)
    print("Daily Real Estate Data Update")
    print("=" * 50)
    
    print("\n1. Fetching latest data from Redfin...")
    data_success = update_data()
    
    if data_success:
        print("\n2. Updating price predictions...")
        update_predictions()
        print("\n✅ Daily update complete!")
    else:
        print("\n❌ Data fetch failed. Predictions not updated.")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
