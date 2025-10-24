import requests
import json
import time
import math
from collections import defaultdict
from enhance_detection_modules_with_merchant_learning import run_all_detections, sanitize_dict

# API endpoints
TIME_SERIES_URL = "http://127.0.0.1:5003/get_residuals"
BATCH_API_URL = "http://127.0.0.1:5000/get_batch"
DB_API_URL = "http://127.0.0.1:5002/store_data"
MODE_API_URL = "http://127.0.0.1:5002/get_mode"

# Merchant transaction history (for all detections)
merchant_histories = defaultdict(list)
HISTORY_SIZE = 100  # Keep last 100 transactions per merchant

# Track processed transactions
processed_transactions = set()

# Mode configuration - will be fetched from DB API
current_mode = 'live'  # Default mode
BATCH_SIZE = 50                # Transactions per batch
BATCH_INTERVAL = 60            # Seconds between batch pulls (increased to avoid overload)
MODE_CHECK_INTERVAL = 5        # Seconds between mode checks


def sanitize_value(value):
    """
    Sanitize a single value to be JSON-safe
    """
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return 0.0
        return value
    return value


def fetch_current_mode():
    """
    Fetch current detection mode from DB API
    """
    global current_mode
    try:
        response = requests.get(MODE_API_URL, timeout=2)
        if response.status_code == 200:
            data = response.json()
            new_mode = data.get('mode', 'live')
            if new_mode != current_mode:
                print(f"🔄 Mode changed: {current_mode.upper()} → {new_mode.upper()}")
                current_mode = new_mode
    except:
        pass  # Silent fail, keep current mode


def process_transaction(transaction_data):
    """
    Process a single transaction through all detection modules
    Returns list of detected anomalies
    """
    transaction = transaction_data['transaction']
    merchant_id = transaction['connected_account_id']
    
    # Get merchant history
    history = merchant_histories[merchant_id]
    
    # Run all detection modules with merchant_id
    anomalies = run_all_detections(transaction, history, merchant_id=merchant_id)
    
    # Update merchant history
    merchant_histories[merchant_id].append(transaction)
    if len(merchant_histories[merchant_id]) > HISTORY_SIZE:
        merchant_histories[merchant_id].pop(0)
    
    return anomalies


def store_anomaly_result(transaction, anomalies):
    """
    Store anomaly detection results in database
    If multiple anomalies detected, stores as single record with multiple tags
    """
    if not anomalies:
        return
    
    # Calculate highest confidence safely
    confidences = []
    for a in anomalies:
        conf = a.get('confidence', 0)
        if isinstance(conf, (int, float)) and math.isfinite(conf):
            confidences.append(conf)
    
    highest_confidence = max(confidences) if confidences else 0.0
    
    anomaly_record = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()),
        "transaction": transaction,
        "anomalies": anomalies,  # List of all detected anomaly types
        "anomaly_count": len(anomalies),
        "highest_risk_level": get_highest_risk_level(anomalies),
        "highest_confidence": highest_confidence,
        "detection_mode": current_mode  # Tag with current mode for Task 2
    }
    
    # CRITICAL: Sanitize the entire record before sending
    anomaly_record = sanitize_dict(anomaly_record)
    
    try:
        # Test JSON serialization before sending
        test_json = json.dumps(anomaly_record)
        
        response = requests.post(DB_API_URL, json={
            'type': 'anomaly',
            'payload': anomaly_record
        }, timeout=5)
        
        if response.status_code == 200:
            print("=" * 80)
            print("🚨 ANOMALY DETECTED!")
            print("=" * 80)
            print(f"Transaction ID: {transaction['transaction_id']}")
            print(f"Merchant: {transaction['connected_account_id']}")
            print(f"Amount: {transaction['transaction_amount']} {transaction['currency']}")
            print(f"Timestamp: {transaction['created_at']}")
            print(f"Detected Anomalies: {len(anomalies)}")
            print("-" * 80)
            for i, anomaly in enumerate(anomalies, 1):
                print(f"{i}. {anomaly['anomaly_type']} [{anomaly['risk_level']}]")
                print(f"   Method: {anomaly['detection_method']}")
                print(f"   Reason: {anomaly['comment']}")
                conf = anomaly.get('confidence', 0)
                print(f"   Confidence: {conf:.2%}" if isinstance(conf, (int, float)) else f"   Confidence: {conf}")
                if anomaly.get('metrics'):
                    print(f"   Metrics: {anomaly['metrics']}")
                print()
            print("=" * 80)
    except (ValueError, TypeError) as e:
        print(f"❌ Error storing anomaly (JSON serialization): {e}")
        print(f"   Transaction ID: {transaction.get('transaction_id', 'unknown')}")
    except Exception as e:
        print(f"❌ Error storing anomaly: {e}")


def store_transaction(transaction):
    """
    Store all transactions in database (for audit trail)
    """
    try:
        # Sanitize transaction before storing
        transaction = sanitize_dict(transaction)
        requests.post(DB_API_URL, json={
            'type': 'transaction',
            'payload': transaction
        }, timeout=5)
    except Exception as e:
        pass  # Silent fail for transaction storage


def get_highest_risk_level(anomalies):
    """
    Determine highest risk level from multiple anomalies
    """
    risk_priority = {'High': 3, 'Moderate': 2, 'Low': 1}
    highest = 'Low'
    highest_priority = 0
    
    for anomaly in anomalies:
        risk = anomaly.get('risk_level', 'Low')
        priority = risk_priority.get(risk, 0)
        if priority > highest_priority:
            highest_priority = priority
            highest = risk
    
    return highest


def run_live_detection():
    """
    LIVE MODE: Continuously fetch and process from Time Series Service
    (One transaction at a time)
    """
    print("🔴 Starting LIVE Detection Mode...")
    last_mode_check = time.time()
    
    while True:
        # Check mode periodically (for logging only)
        if time.time() - last_mode_check > MODE_CHECK_INTERVAL:
            fetch_current_mode()
            last_mode_check = time.time()
        
        try:
            response = requests.get(TIME_SERIES_URL, timeout=5)
            if response.status_code == 200:
                all_residuals = response.json()
                
                for residual_data in all_residuals:
                    # Create unique ID
                    txn_id = residual_data['original_transaction']['transaction']['transaction_id']
                    timestamp = residual_data['timestamp']
                    unique_id = f"{timestamp}_{txn_id}"
                    
                    if unique_id not in processed_transactions:
                        processed_transactions.add(unique_id)
                        
                        # NEW: Print live transaction details
                        transaction = residual_data['original_transaction']['transaction']
                        print(f"📡 LIVE DATA: Merchant {transaction['connected_account_id']} - Transaction ID {transaction['transaction_id']}, Amount {transaction['transaction_amount']} {transaction['currency']}, Time {transaction['created_at']}")
                        
                        # Process transaction
                        anomalies = process_transaction(residual_data['original_transaction'])
                        
                        # Store results
                        if anomalies:
                            store_anomaly_result(transaction, anomalies)
                        
                        store_transaction(transaction)
                
                # Cleanup processed set
                if len(processed_transactions) > 2000:
                    processed_transactions.clear()
        
        except requests.exceptions.ConnectionError:
            print("⚠️ Connection error. Is time_series.py running on port 5003?")
        except Exception as e:
            print(f"❌ Error in live detection: {e}")
        
        time.sleep(3)


def run_batch_detection():
    """
    BATCH MODE: Periodically fetch and process batches from Simulator
    """
    print(f"🔵 Starting BATCH Detection Mode (batch size: {BATCH_SIZE})...")
    last_mode_check = time.time()
    
    while True:
        # Check mode periodically (for logging only)
        if time.time() - last_mode_check > MODE_CHECK_INTERVAL:
            fetch_current_mode()
            last_mode_check = time.time()
        
        try:
            response = requests.get(f"{BATCH_API_URL}?size={BATCH_SIZE}", timeout=10)
            if response.status_code == 200:
                batch_data = response.json()
                transactions = batch_data.get('transactions', [])
                
                print(f"📦 Processing batch of {len(transactions)} transactions...")
                
                batch_anomalies = 0
                for txn in transactions:
                    # Create unique ID (removed "batch_" prefix to avoid duplicates)
                    txn_id = txn.get('transaction_id', '')
                    timestamp = txn.get('created_at', '')
                    unique_id = f"{timestamp}_{txn_id}"
                    
                    if unique_id not in processed_transactions:
                        processed_transactions.add(unique_id)
                        
                        # Wrap in expected format
                        transaction_wrapper = {
                            'id': unique_id,
                            'timestamp': timestamp,
                            'transaction': txn
                        }
                        
                        # Process transaction
                        anomalies = process_transaction(transaction_wrapper)
                        
                        # Store results
                        if anomalies:
                            batch_anomalies += 1
                            store_anomaly_result(txn, anomalies)
                        
                        store_transaction(txn)
                
                print(f"✅ Batch processed: {batch_anomalies} anomalies detected")
                
                # Cleanup
                if len(processed_transactions) > 2000:
                    processed_transactions.clear()
        
        except requests.exceptions.ConnectionError:
            print("⚠️ Connection error. Is aw_simulator.py running on port 5000?")
        except Exception as e:
            print(f"❌ Error in batch detection: {e}")
            import traceback
            traceback.print_exc()
        
        time.sleep(BATCH_INTERVAL)


def run_detection_engine():
    """
    Main orchestrator - runs both live and batch detection based on mode
    """
    import threading
    
    print("=" * 80)
    print("🚀 ANOMALY DETECTION ENGINE STARTING")
    print("=" * 80)
    print(f"Detection Modules: 8 active (with Merchant Learning)")
    print(f"Mode Control: ENABLED (check every {MODE_CHECK_INTERVAL}s)")
    print("=" * 80)
    
    # Fetch initial mode
    fetch_current_mode()
    print(f"Initial Mode: {current_mode.upper()}")
    print("=" * 80)
    
    # Start both threads (they check mode internally)
    live_thread = threading.Thread(target=run_live_detection, daemon=True)
    live_thread.start()
    
    batch_thread = threading.Thread(target=run_batch_detection, daemon=True)
    batch_thread.start()
    
    # Keep main thread alive
    try:
        while True:
            time.sleep(10)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down detection engine...")


if __name__ == '__main__':
    run_detection_engine()