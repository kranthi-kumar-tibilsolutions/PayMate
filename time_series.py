from flask import Flask, request, jsonify
import pandas as pd
import numpy as np
from collections import defaultdict
from datetime import datetime

app = Flask(__name__)

# Storage for merchant transaction data
merchant_data = defaultdict(list)
residuals_data = []

def parse_datetime(date_str):
    """Parse datetime from various formats"""
    formats = [
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%dT%H:%M:%S',
        '%a, %d %b %Y %H:%M:%S GMT',
        '%Y-%m-%d %H:%M:%S.%f',
        '%d-%m-%Y %H:%M'
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    
    # Fallback: try pandas parsing
    try:
        return pd.to_datetime(date_str)
    except:
        return datetime.now()

def calculate_residuals(merchant_id):
    """
    Enhanced residual calculation using STL decomposition.
    Falls back to simpler methods if insufficient data.
    """
    history = merchant_data.get(merchant_id, [])
    
    if len(history) < 7:  # Need minimum data
        return
    
    try:
        # Convert to DataFrame
        df = pd.DataFrame(history)
        df['timestamp'] = df['timestamp'].apply(parse_datetime)
        df['date'] = df['timestamp'].dt.date
        
        # Aggregate by day
        daily_amounts = df.groupby('date')['amount'].sum().reset_index()
        daily_amounts['date'] = pd.to_datetime(daily_amounts['date'])
        daily_amounts = daily_amounts.set_index('date').sort_index()
        daily_amounts = daily_amounts['amount']
        
        # Fill missing dates
        full_date_range = pd.date_range(start=daily_amounts.index.min(), 
                                      end=daily_amounts.index.max(), freq='D')
        daily_amounts = daily_amounts.reindex(full_date_range, fill_value=0)
        
        residual = None
        
        # Method 1: STL Decomposition (requires 14+ days)
        if len(daily_amounts) >= 14:
            try:
                from statsmodels.tsa.seasonal import STL
                stl = STL(daily_amounts, period=7, robust=True)
                result = stl.fit()
                residual = float(result.resid.iloc[-1])
            except Exception as e:
                print(f"STL failed for {merchant_id}: {e}")
                residual = None
        
        # Method 2: Day-of-week deseasonalization (requires 7+ days)
        if residual is None and len(daily_amounts) >= 7:
            try:
                dow_data = daily_amounts.copy()
                dow_data.index = pd.to_datetime(dow_data.index)
                
                # Get seasonal pattern
                seasonal_pattern = dow_data.groupby(dow_data.index.dayofweek).median()
                
                # Get trend
                trend = daily_amounts.rolling(window=7, center=True).mean()
                
                # Calculate residual
                today_dow = daily_amounts.index[-1].dayofweek
                seasonal_component = float(seasonal_pattern.get(today_dow, 0))
                trend_component = float(trend.iloc[-1]) if not pd.isna(trend.iloc[-1]) else float(daily_amounts.mean())
                
                residual = float(daily_amounts.iloc[-1] - trend_component - seasonal_component)
            except Exception as e:
                print(f"Day-of-week method failed for {merchant_id}: {e}")
                residual = None
        
        # Method 3: Simple moving average (fallback)
        if residual is None:
            try:
                window_size = min(7, len(daily_amounts))
                if window_size >= 3:
                    trend = daily_amounts.rolling(window=window_size).mean()
                    residual = float(daily_amounts.iloc[-1] - trend.iloc[-1])
                else:
                    residual = float(daily_amounts.iloc[-1])
            except:
                residual = float(daily_amounts.iloc[-1])
        
        # Store residual
        latest_transaction = history[-1]['raw_transaction']
        
        new_residual_point = {
            'timestamp': latest_transaction['timestamp'],
            'residual': residual,
            'original_transaction': latest_transaction
        }
        
        residuals_data.append(new_residual_point)
        
        # Keep residuals data from growing indefinitely
        if len(residuals_data) > 200:
            residuals_data.pop(0)
            
    except Exception as e:
        print(f"Error in calculate_residuals for {merchant_id}: {e}")
        return

@app.route('/ingest_transaction', methods=['POST'])
def ingest_transaction():
    """Ingest transaction and calculate residuals"""
    try:
        new_transaction = request.get_json()
        merchant_id = new_transaction['transaction']['connected_account_id']
        amount = new_transaction['transaction']['transaction_amount']
        timestamp = new_transaction['timestamp']
        
        if merchant_id not in merchant_data:
            merchant_data[merchant_id] = []
        
        # Store transaction data
        merchant_data[merchant_id].append({
            'amount': amount,
            'timestamp': timestamp,
            'raw_transaction': new_transaction
        })
        
        # Keep only last 100 transactions per merchant
        if len(merchant_data[merchant_id]) > 100:
            merchant_data[merchant_id].pop(0)
        
        # Calculate residuals
        calculate_residuals(merchant_id)
        
        return jsonify({
            'status': 'success',
            'message': 'Transaction ingested successfully',
            'merchant_id': merchant_id,
            'history_size': len(merchant_data[merchant_id])
        }), 200
        
    except Exception as e:
        print(f"Error in ingest_transaction: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/get_residuals', methods=['GET'])
def get_residuals():
    """Return all calculated residuals"""
    return jsonify(residuals_data), 200

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'merchants_tracked': len(merchant_data),
        'residuals_calculated': len(residuals_data)
    }), 200

@app.route('/stats', methods=['GET'])
def get_stats():
    """Get statistics about tracked merchants"""
    stats = {
        'total_merchants': len(merchant_data),
        'total_transactions': sum(len(history) for history in merchant_data.values()),
        'total_residuals': len(residuals_data),
        'merchants': {}
    }
    
    for merchant_id, history in merchant_data.items():
        stats['merchants'][merchant_id] = {
            'transaction_count': len(history),
            'total_amount': sum(t['amount'] for t in history),
            'avg_amount': sum(t['amount'] for t in history) / len(history) if history else 0
        }
    
    return jsonify(stats), 200

if __name__ == '__main__':
    print("=" * 60)
    print("ðŸ“Š TIME SERIES SERVICE STARTING")
    print("=" * 60)
    print("ðŸ”— Endpoints:")
    print("   POST /ingest_transaction - Ingest new transactions")
    print("   GET  /get_residuals     - Get calculated residuals")
    print("   GET  /health            - Health check")
    print("   GET  /stats             - Get statistics")
    print("=" * 60)
    print("âš ï¸  This service should be started BEFORE:")
    print("   - aw_simulator_v2.py (will send data here)")
    print("   - anomaly_detection_engine_v2.py (will read from here)")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5003, debug=True, use_reloader=False)