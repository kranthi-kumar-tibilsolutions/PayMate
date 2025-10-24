from flask import Flask, jsonify, request
import pandas as pd
import threading
import time
import requests
from datetime import datetime
import uuid
import os

app = Flask(__name__)

# Global configuration
BATCH_SIZE = 100  # Default batch size
TRANSACTIONS = []
current_index = 0
data_lock = threading.Lock()

# Mode configuration
ENABLE_LIVE_STREAMING = True  # Send transactions one-by-one to time series
ENABLE_BATCH_API = True        # Allow batch retrieval via API

def load_and_sort_data(file_path="paymate_mock_data_enhanced.csv"):
    """
    Loads data from enhanced CSV file with all required fields
    """
    global TRANSACTIONS
    print(f"Loading and sorting data from {file_path}...")
    
    if not os.path.exists(file_path):
        print(f"ERROR: The file {file_path} was not found in the current directory.")
        print(f"Current directory: {os.getcwd()}")
        print("Available CSV files:", [f for f in os.listdir('.') if f.endswith('.csv')])
        return
    
    try:
        df = pd.read_csv(file_path, on_bad_lines='skip')
        print(f"CSV loaded with {len(df)} rows and columns: {list(df.columns)}")
        
        if 'created_at' not in df.columns:
            print(f"ERROR: 'created_at' column not found. Available columns: {list(df.columns)}")
            return
        
        # Parse timestamps
        df['created_at'] = pd.to_datetime(df['created_at'], format='%Y-%m-%d %H:%M:%S', errors='coerce')
        
        valid_dates = df['created_at'].notna().sum()
        print(f"Valid dates after parsing: {valid_dates} out of {len(df)}")
        
        if valid_dates == 0:
            print("ERROR: No valid dates could be parsed!")
            return
        
        # Drop invalid rows
        df.dropna(subset=['created_at'], inplace=True)
        
        # Sort by timestamp
        df = df.sort_values(by='created_at', ascending=True)
        TRANSACTIONS = df.to_dict('records')
        print(f"✅ Data loaded and sorted. {len(TRANSACTIONS)} transactions ready.")
        
        if len(TRANSACTIONS) > 0:
            print(f"Date range: {TRANSACTIONS[0]['created_at']} to {TRANSACTIONS[-1]['created_at']}")
            print(f"Columns available: {list(df.columns)}")
        
    except Exception as e:
        print(f"An error occurred while loading the file: {e}")
        import traceback
        traceback.print_exc()
        return


@app.route('/get_transaction', methods=['GET'])
def get_transaction():
    """
    LIVE MODE: Returns the next single transaction
    """
    global current_index
    with data_lock:
        if current_index < len(TRANSACTIONS):
            transaction = TRANSACTIONS[current_index]
            current_index += 1
            return jsonify(transaction)
        else:
            # Reset to beginning
            current_index = 0
            if TRANSACTIONS:
                transaction = TRANSACTIONS[current_index]
                current_index += 1
                return jsonify(transaction)
            else:
                return jsonify({"error": "No transactions available"}), 404


@app.route('/get_batch', methods=['GET'])
def get_batch():
    """
    BATCH MODE: Returns multiple transactions at once
    Query params:
        - size: Number of transactions to return (default: 100, max: 1000)
    """
    global current_index
    
    # Get batch size from query params
    try:
        batch_size = int(request.args.get('size', BATCH_SIZE))
        batch_size = min(batch_size, 1000)  # Cap at 1000
        batch_size = max(batch_size, 1)     # Minimum 1
    except:
        batch_size = BATCH_SIZE
    
    with data_lock:
        if current_index >= len(TRANSACTIONS):
            current_index = 0  # Reset to start
        
        # Get next batch
        end_index = min(current_index + batch_size, len(TRANSACTIONS))
        batch = TRANSACTIONS[current_index:end_index]
        current_index = end_index
        
        return jsonify({
            'batch_size': len(batch),
            'transactions': batch,
            'next_index': current_index,
            'total_available': len(TRANSACTIONS)
        })


@app.route('/')
def health_check():
    """
    Health check and status endpoint
    """
    return jsonify({
        "status": "running",
        "total_transactions": len(TRANSACTIONS),
        "current_index": current_index,
        "live_streaming_enabled": ENABLE_LIVE_STREAMING,
        "batch_api_enabled": ENABLE_BATCH_API,
        "default_batch_size": BATCH_SIZE
    })


@app.route('/reset', methods=['POST'])
def reset_index():
    """
    Reset the current index to start from beginning
    """
    global current_index
    with data_lock:
        current_index = 0
    return jsonify({"status": "success", "message": "Index reset to 0"})


def stream_transactions_to_api():
    """
    LIVE STREAMING MODE
    Simulates a live data stream by sending one transaction at a time 
    to the Time Series Decomposition Service.
    """
    global current_index
    time_series_service_url = 'http://127.0.0.1:5003/ingest_transaction'
    stream_index = 0  # Separate index for streaming
    
    while True:
        if not ENABLE_LIVE_STREAMING:
            time.sleep(5)
            continue
        
        if len(TRANSACTIONS) == 0:
            print("No transactions loaded. Waiting 10 seconds...")
            time.sleep(10)
            continue
        
        if stream_index < len(TRANSACTIONS):
            transaction = TRANSACTIONS[stream_index]
            
            # Clean transaction for JSON serialization
            clean_transaction = {}
            for key, value in transaction.items():
                if hasattr(value, 'isoformat'):
                    clean_transaction[key] = value.isoformat()
                elif hasattr(value, 'strftime'):
                    clean_transaction[key] = value.strftime('%Y-%m-%d %H:%M:%S')
                elif pd.isna(value):
                    clean_transaction[key] = ''
                else:
                    clean_transaction[key] = value
            
            # Prepare payload
            payload = {
                'id': str(uuid.uuid4()),
                'timestamp': clean_transaction['created_at'],
                'transaction': clean_transaction
            }
            
            try:
                response = requests.post(time_series_service_url, json=payload, timeout=5)
                if response.status_code == 200:
                    print(f"📤 Sent transaction {stream_index + 1}/{len(TRANSACTIONS)} to Time Series Service")
                else:
                    print(f"⚠️ Failed to send transaction {stream_index + 1}. Status: {response.status_code}")
            except requests.exceptions.RequestException as e:
                print(f"❌ Error sending data to Time Series Service: {e}")
            
            stream_index += 1
        else:
            print("✅ End of data stream. Restarting from the beginning in 10 seconds...")
            time.sleep(10)
            stream_index = 0
        
        # Wait before sending next transaction
        time.sleep(1)


if __name__ == '__main__':
    # Load data on startup
    load_and_sort_data()
    
    # Start live streaming thread if enabled and data exists
    if ENABLE_LIVE_STREAMING and len(TRANSACTIONS) > 0:
        stream_thread = threading.Thread(target=stream_transactions_to_api, daemon=True)
        stream_thread.start()
        print("✅ Live streaming thread started.")
    else:
        print("⚠️ Live streaming disabled or no data loaded.")
    
    # Start Flask server
    print("=" * 60)
    print("🚀 AW Simulator Starting...")
    print("=" * 60)
    print(f"Live Streaming: {'✅ ENABLED' if ENABLE_LIVE_STREAMING else '❌ DISABLED'}")
    print(f"Batch API: {'✅ ENABLED' if ENABLE_BATCH_API else '❌ DISABLED'}")
    print(f"Default Batch Size: {BATCH_SIZE}")
    print("=" * 60)
    print("Endpoints:")
    print("  - http://127.0.0.1:5000/             (Health Check)")
    print("  - http://127.0.0.1:5000/get_transaction  (Single Transaction)")
    print("  - http://127.0.0.1:5000/get_batch?size=N (Batch of N transactions)")
    print("  - http://127.0.0.1:5000/reset (POST)      (Reset to beginning)")
    print("=" * 60)
    
    app.run(port=5000, debug=False, use_reloader=False)








    easy for deployment with this data structure.
        

from flask import Flask, jsonify, request
import pandas as pd
import threading
import time
import requests
from datetime import datetime
import uuid
import os
import sys  # Added sys for command-line argument parsing

app = Flask(__name__)

# Global configuration
BATCH_SIZE = 100  # Default batch size
TRANSACTIONS = []
current_index = 0
data_lock = threading.Lock()

# Mode configuration
ENABLE_LIVE_STREAMING = True  # Send transactions one-by-one to time series
ENABLE_BATCH_API = True        # Allow batch retrieval via API

def load_and_sort_data(file_path):
    """
    Loads data from enhanced CSV file with all required fields.
    This function returns True on success and False on failure.
    """
    global TRANSACTIONS
    print(f"Loading and sorting data from {file_path}...")
    
    if not os.path.exists(file_path):
        print(f"ERROR: The file {file_path} was not found in the current directory.")
        print(f"Current directory: {os.getcwd()}")
        print("Available CSV files:", [f for f in os.listdir('.') if f.endswith('.csv')])
        return False
    
    try:
        # NOTE: Using on_bad_lines='skip' handles potential parsing issues in mock data
        df = pd.read_csv(file_path, on_bad_lines='skip')
        print(f"CSV loaded with {len(df)} rows and columns: {list(df.columns)}")
        
        if 'created_at' not in df.columns:
            print(f"ERROR: 'created_at' column not found. Available columns: {list(df.columns)}")
            return False
        
        # Parse timestamps
        # We try to infer the format for better flexibility, but keep the original format for robustness
        df['created_at'] = pd.to_datetime(df['created_at'], format='%Y-%m-%d %H:%M:%S', errors='coerce')
        
        valid_dates = df['created_at'].notna().sum()
        print(f"Valid dates after parsing: {valid_dates} out of {len(df)}")
        
        if valid_dates == 0:
            print("ERROR: No valid dates could be parsed!")
            return False
        
        # Drop invalid rows
        df.dropna(subset=['created_at'], inplace=True)
        
        # Sort by timestamp
        df = df.sort_values(by='created_at', ascending=True)
        TRANSACTIONS = df.to_dict('records')
        print(f"✅ Data loaded and sorted. {len(TRANSACTIONS)} transactions ready.")
        
        if len(TRANSACTIONS) > 0:
            print(f"Date range: {TRANSACTIONS[0]['created_at']} to {TRANSACTIONS[-1]['created_at']}")
            print(f"Columns available: {list(df.columns)}")
            return True
        else:
            print("ERROR: Dataset is empty after cleanup.")
            return False
        
    except Exception as e:
        print(f"An error occurred while loading the file: {e}")
        import traceback
        traceback.print_exc()
        return False


@app.route('/get_transaction', methods=['GET'])
def get_transaction():
    """
    LIVE MODE: Returns the next single transaction
    """
    global current_index
    with data_lock:
        if current_index < len(TRANSACTIONS):
            transaction = TRANSACTIONS[current_index]
            current_index += 1
            return jsonify(transaction)
        else:
            # Reset to beginning
            current_index = 0
            if TRANSACTIONS:
                transaction = TRANSACTIONS[current_index]
                current_index += 1
                return jsonify(transaction)
            else:
                return jsonify({"error": "No transactions available"}), 404


@app.route('/get_batch', methods=['GET'])
def get_batch():
    """
    BATCH MODE: Returns multiple transactions at once
    Query params:
        - size: Number of transactions to return (default: 100, max: 1000)
    """
    global current_index
    
    # Get batch size from query params
    try:
        batch_size = int(request.args.get('size', BATCH_SIZE))
        batch_size = min(batch_size, 1000)  # Cap at 1000
        batch_size = max(batch_size, 1)     # Minimum 1
    except:
        batch_size = BATCH_SIZE
    
    with data_lock:
        if current_index >= len(TRANSACTIONS):
            current_index = 0  # Reset to start
        
        # Get next batch
        end_index = min(current_index + batch_size, len(TRANSACTIONS))
        batch = TRANSACTIONS[current_index:end_index]
        current_index = end_index
        
        return jsonify({
            'batch_size': len(batch),
            'transactions': batch,
            'next_index': current_index,
            'total_available': len(TRANSACTIONS)
        })


@app.route('/')
def health_check():
    """
    Health check and status endpoint
    """
    return jsonify({
        "status": "running",
        "total_transactions": len(TRANSACTIONS),
        "current_index": current_index,
        "live_streaming_enabled": ENABLE_LIVE_STREAMING,
        "batch_api_enabled": ENABLE_BATCH_API,
        "default_batch_size": BATCH_SIZE
    })


@app.route('/reset', methods=['POST'])
def reset_index():
    """
    Reset the current index to start from beginning
    """
    global current_index
    with data_lock:
        current_index = 0
    return jsonify({"status": "success", "message": "Index reset to 0"})


def stream_transactions_to_api():
    """
    LIVE STREAMING MODE
    Simulates a live data stream by sending one transaction at a time 
    to the Time Series Decomposition Service.
    """
    global current_index
    time_series_service_url = 'http://127.0.0.1:5003/ingest_transaction'
    stream_index = 0  # Separate index for streaming
    
    while True:
        if not ENABLE_LIVE_STREAMING:
            time.sleep(5)
            continue
        
        if len(TRANSACTIONS) == 0:
            # This case should now be caught before the app starts, but included for safety
            print("No transactions loaded. Waiting 10 seconds...")
            time.sleep(10)
            continue
        
        if stream_index < len(TRANSACTIONS):
            transaction = TRANSACTIONS[stream_index]
            
            # Clean transaction for JSON serialization
            clean_transaction = {}
            for key, value in transaction.items():
                if hasattr(value, 'isoformat'):
                    clean_transaction[key] = value.isoformat()
                elif hasattr(value, 'strftime'):
                    clean_transaction[key] = value.strftime('%Y-%m-%d %H:%M:%S')
                elif pd.isna(value):
                    clean_transaction[key] = ''
                else:
                    clean_transaction[key] = value
            
            # Prepare payload
            payload = {
                'id': str(uuid.uuid4()),
                'timestamp': clean_transaction['created_at'],
                'transaction': clean_transaction
            }
            
            try:
                response = requests.post(time_series_service_url, json=payload, timeout=5)
                if response.status_code == 200:
                    print(f"📤 Sent transaction {stream_index + 1}/{len(TRANSACTIONS)} to Time Series Service")
                else:
                    print(f"⚠️ Failed to send transaction {stream_index + 1}. Status: {response.status_code}")
            except requests.exceptions.RequestException as e:
                print(f"❌ Error sending data to Time Series Service: {e}")
            
            stream_index += 1
        else:
            print("✅ End of data stream. Restarting from the beginning in 10 seconds...")
            time.sleep(10)
            stream_index = 0
        
        # Wait before sending next transaction
        time.sleep(1)


if __name__ == '__main__':
    # 1. ENFORCE COMMAND LINE ARGUMENT
    if len(sys.argv) < 2:
        print("CRITICAL ERROR: CSV file path is required as a command-line argument.")
        print("Usage: python aw_simulator_v2.py <path/to/your/mock_transaction_data.csv>")
        sys.exit(1)
        
    csv_file = sys.argv[1]
    
    # 2. Load data on startup
    load_success = load_and_sort_data(csv_file)
    
    # 3. ENFORCE DATA LOAD SUCCESS
    if not load_success or not TRANSACTIONS:
        print("CRITICAL ERROR: Data could not be loaded or contained no valid records. Exiting.")
        sys.exit(1)
    
    # Start live streaming thread if enabled and data exists
    if ENABLE_LIVE_STREAMING and len(TRANSACTIONS) > 0:
        stream_thread = threading.Thread(target=stream_transactions_to_api, daemon=True)
        stream_thread.start()
        print("✅ Live streaming thread started.")
    else:
        print("⚠️ Live streaming disabled or no data loaded.")
    
    # Start Flask server
    print("=" * 60)
    print("🚀 AW Simulator Starting...")
    print("=" * 60)
    print(f"File Loaded: {csv_file}")
    print(f"Total Transactions: {len(TRANSACTIONS)}")
    print(f"Live Streaming: {'✅ ENABLED' if ENABLE_LIVE_STREAMING else '❌ DISABLED'}")
    print(f"Batch API: {'✅ ENABLED' if ENABLE_BATCH_API else '❌ DISABLED'}")
    print(f"Default Batch Size: {BATCH_SIZE}")
    print("=" * 60)
    print("Endpoints:")
    print("  - http://127.0.0.1:5000/             (Health Check)")
    print("  - http://127.0.0.1:5000/get_transaction  (Single Transaction)")
    print("  - http://127.0.0.1:5000/get_batch?size=N (Batch of N transactions)")
    print("  - http://127.0.0.1:5000/reset (POST)      (Reset to beginning)")
    print("=" * 60)
    
    app.run(port=5000, debug=False, use_reloader=False)




