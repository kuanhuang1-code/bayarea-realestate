"""
Real Estate Dashboard
Streamlit dashboard for viewing historical prices and predictions
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

DB_PATH = Path(__file__).parent.parent / "data" / "realestate.db"

st.set_page_config(
    page_title="Bay Area Real Estate Dashboard",
    page_icon="🏠",
    layout="wide"
)

@st.cache_data(ttl=3600)
def load_historical_data():
    """Load historical price data from database."""
    if not DB_PATH.exists():
        return pd.DataFrame()
    
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("""
        SELECT city, state, period_end, median_sale_price, 
               median_list_price, homes_sold, inventory, days_on_market
        FROM median_prices
        WHERE median_sale_price IS NOT NULL
        ORDER BY city, period_end
    """, conn)
    conn.close()
    
    df['period_end'] = pd.to_datetime(df['period_end'])
    return df

@st.cache_data(ttl=3600)
def load_predictions():
    """Load predictions from database."""
    if not DB_PATH.exists():
        return pd.DataFrame()
    
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("""
        SELECT city, state, prediction_date, predicted_price, 
               lower_bound, upper_bound
        FROM predictions
        ORDER BY city, prediction_date
    """, conn)
    conn.close()
    
    if not df.empty:
        df['prediction_date'] = pd.to_datetime(df['prediction_date'])
    return df

def main():
    st.title("🏠 Bay Area Real Estate Dashboard")
    st.markdown("**Tracking median single-family home prices in San Mateo and Albany, CA**")
    
    # Load data
    historical_df = load_historical_data()
    predictions_df = load_predictions()
    
    if historical_df.empty:
        st.warning("No data available yet. Run the data collector first.")
        st.code("python src/data_collector.py", language="bash")
        return
    
    # Sidebar filters
    st.sidebar.header("Filters")
    cities = historical_df['city'].unique().tolist()
    selected_cities = st.sidebar.multiselect(
        "Select Cities",
        options=cities,
        default=cities
    )
    
    # Date range
    min_date = historical_df['period_end'].min()
    max_date = historical_df['period_end'].max()
    
    date_range = st.sidebar.date_input(
        "Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
    
    # Filter data
    if len(date_range) == 2:
        mask = (
            (historical_df['city'].isin(selected_cities)) &
            (historical_df['period_end'] >= pd.Timestamp(date_range[0])) &
            (historical_df['period_end'] <= pd.Timestamp(date_range[1]))
        )
        filtered_df = historical_df[mask]
    else:
        filtered_df = historical_df[historical_df['city'].isin(selected_cities)]
    
    # Key metrics
    st.header("📊 Current Market Snapshot")
    
    col1, col2 = st.columns(2)
    
    for i, city in enumerate(selected_cities[:2]):
        city_data = filtered_df[filtered_df['city'] == city]
        if not city_data.empty:
            latest = city_data.iloc[-1]
            prev = city_data.iloc[-2] if len(city_data) > 1 else latest
            
            price_change = ((latest['median_sale_price'] - prev['median_sale_price']) 
                          / prev['median_sale_price'] * 100) if prev['median_sale_price'] else 0
            
            with [col1, col2][i]:
                st.subheader(f"{city}, CA")
                st.metric(
                    "Median Sale Price",
                    f"${latest['median_sale_price']:,.0f}" if pd.notna(latest['median_sale_price']) else "N/A",
                    f"{price_change:+.1f}%" if price_change else None
                )
                
                subcol1, subcol2 = st.columns(2)
                with subcol1:
                    st.metric("Homes Sold", f"{latest['homes_sold']:,.0f}" if pd.notna(latest['homes_sold']) else "N/A")
                with subcol2:
                    st.metric("Days on Market", f"{latest['days_on_market']:.0f}" if pd.notna(latest['days_on_market']) else "N/A")
    
    # Historical price chart
    st.header("📈 Historical Price Trends")
    
    fig = px.line(
        filtered_df,
        x='period_end',
        y='median_sale_price',
        color='city',
        title='Median Sale Price Over Time',
        labels={
            'period_end': 'Date',
            'median_sale_price': 'Median Sale Price ($)',
            'city': 'City'
        }
    )
    fig.update_layout(hovermode='x unified')
    fig.update_traces(mode='lines+markers')
    st.plotly_chart(fig, use_container_width=True)
    
    # Predictions section
    if not predictions_df.empty:
        st.header("🔮 Price Predictions (6-Month Forecast)")
        
        pred_filtered = predictions_df[predictions_df['city'].isin(selected_cities)]
        
        if not pred_filtered.empty:
            for city in selected_cities:
                city_hist = filtered_df[filtered_df['city'] == city]
                city_pred = pred_filtered[pred_filtered['city'] == city]
                
                if not city_pred.empty:
                    fig = go.Figure()
                    
                    # Historical data
                    fig.add_trace(go.Scatter(
                        x=city_hist['period_end'],
                        y=city_hist['median_sale_price'],
                        mode='lines+markers',
                        name='Historical',
                        line=dict(color='blue')
                    ))
                    
                    # Predictions
                    fig.add_trace(go.Scatter(
                        x=city_pred['prediction_date'],
                        y=city_pred['predicted_price'],
                        mode='lines',
                        name='Predicted',
                        line=dict(color='red', dash='dash')
                    ))
                    
                    # Confidence interval
                    fig.add_trace(go.Scatter(
                        x=pd.concat([city_pred['prediction_date'], city_pred['prediction_date'][::-1]]),
                        y=pd.concat([city_pred['upper_bound'], city_pred['lower_bound'][::-1]]),
                        fill='toself',
                        fillcolor='rgba(255,0,0,0.1)',
                        line=dict(color='rgba(255,255,255,0)'),
                        name='95% Confidence Interval'
                    ))
                    
                    fig.update_layout(
                        title=f'{city}, CA - Price Forecast',
                        xaxis_title='Date',
                        yaxis_title='Median Sale Price ($)',
                        hovermode='x unified'
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No predictions available yet. Run the predictor to generate forecasts.")
        st.code("python src/predictor.py", language="bash")
    
    # Side-by-side comparison
    st.header("⚖️ City Comparison")
    
    if len(selected_cities) >= 2:
        comparison_df = filtered_df.pivot_table(
            index='period_end',
            columns='city',
            values='median_sale_price'
        ).reset_index()
        
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        
        colors = ['blue', 'red', 'green', 'orange']
        for i, city in enumerate(selected_cities):
            if city in comparison_df.columns:
                fig.add_trace(
                    go.Scatter(
                        x=comparison_df['period_end'],
                        y=comparison_df[city],
                        name=city,
                        line=dict(color=colors[i % len(colors)])
                    )
                )
        
        fig.update_layout(
            title='Side-by-Side Price Comparison',
            xaxis_title='Date',
            yaxis_title='Median Sale Price ($)',
            hovermode='x unified'
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    # Data table
    st.header("📋 Raw Data")
    
    with st.expander("View Historical Data"):
        st.dataframe(
            filtered_df.sort_values('period_end', ascending=False),
            use_container_width=True
        )
    
    # Footer
    st.markdown("---")
    st.markdown(
        f"*Data source: Redfin Data Center | Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}*"
    )

if __name__ == "__main__":
    main()
