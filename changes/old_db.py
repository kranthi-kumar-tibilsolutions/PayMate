import json
from flask import Flask, jsonify, request

app = Flask(__name__)

# In-memory storage
in_memory_anomalies = []
in_memory_transactions = []

@app.route('/store_data', methods=['POST'])
def store_data():
    """
    Receives and stores data from the anomaly detection engine
    New schema supports multiple anomaly types per transaction
    """
    data = request.json
    if data:
        if data.get('type') == 'anomaly':
            anomaly_payload = data.get('payload')
            in_memory_anomalies.append(anomaly_payload)
            
            # Print summary
            txn = anomaly_payload.get('transaction', {})
            anomalies = anomaly_payload.get('anomalies', [])
            print(f"✅ Stored anomaly: {txn.get('transaction_id')} - {len(anomalies)} detection(s)")
            
        elif data.get('type') == 'transaction':
            in_memory_transactions.append(data.get('payload'))
            
        return jsonify({"status": "success"}), 200
    
    return jsonify({"status": "error", "message": "No data received"}), 400


@app.route('/get_anomalies', methods=['GET'])
def get_anomalies():
    """
    Serves the list of anomalies to the dashboard
    Supports filtering by risk level and anomaly type
    """
    risk_level = request.args.get('risk_level', None)
    anomaly_type = request.args.get('anomaly_type', None)
    
    filtered_anomalies = in_memory_anomalies
    
    # Apply filters
    if risk_level:
        filtered_anomalies = [
            a for a in filtered_anomalies 
            if a.get('highest_risk_level') == risk_level
        ]
    
    if anomaly_type:
        filtered_anomalies = [
            a for a in filtered_anomalies 
            if any(ano.get('anomaly_type') == anomaly_type for ano in a.get('anomalies', []))
        ]
    
    return jsonify(filtered_anomalies), 200


@app.route('/get_statistics', methods=['GET'])
def get_statistics():
    """
    Provides statistics about stored data
    """
    # Count anomalies by type
    anomaly_type_counts = {}
    risk_level_counts = {'High': 0, 'Moderate': 0, 'Low': 0}
    
    for anomaly_record in in_memory_anomalies:
        # Count by risk level
        risk = anomaly_record.get('highest_risk_level', 'Unknown')
        risk_level_counts[risk] = risk_level_counts.get(risk, 0) + 1
        
        # Count by anomaly type
        for anomaly in anomaly_record.get('anomalies', []):
            atype = anomaly.get('anomaly_type', 'Unknown')
            anomaly_type_counts[atype] = anomaly_type_counts.get(atype, 0) + 1
    
    return jsonify({
        'total_anomalies': len(in_memory_anomalies),
        'total_transactions': len(in_memory_transactions),
        'anomaly_type_counts': anomaly_type_counts,
        'risk_level_counts': risk_level_counts
    }), 200


@app.route('/clear_data', methods=['POST'])
def clear_data():
    """
    Clears all stored data (useful for testing)
    """
    global in_memory_anomalies, in_memory_transactions
    in_memory_anomalies = []
    in_memory_transactions = []
    print("🗑️ All data cleared")
    return jsonify({"status": "success", "message": "All data cleared"}), 200


if __name__ == '__main__':
    print("=" * 60)
    print("🗄️ DATABASE SERVICE STARTING")
    print("=" * 60)
    print("Running on http://127.0.0.1:5002")
    print("Endpoints:")
    print("  - POST /store_data       (Store anomalies/transactions)")
    print("  - GET  /get_anomalies    (Retrieve anomalies)")
    print("  - GET  /get_statistics   (Get statistics)")
    print("  - POST /clear_data       (Clear all data)")
    print("=" * 60)
    print("⚠️ This must be running BEFORE the detection engine and dashboard")
    print("=" * 60)
    
    app.run(port=5002, debug=True, use_reloader=False)import json
from flask import Flask, jsonify, request

app = Flask(__name__)

# In-memory storage
in_memory_anomalies = []
in_memory_transactions = []

@app.route('/store_data', methods=['POST'])
def store_data():
    """
    Receives and stores data from the anomaly detection engine
    New schema supports multiple anomaly types per transaction
    """
    data = request.json
    if data:
        if data.get('type') == 'anomaly':
            anomaly_payload = data.get('payload')
            in_memory_anomalies.append(anomaly_payload)
            
            # Print summary
            txn = anomaly_payload.get('transaction', {})
            anomalies = anomaly_payload.get('anomalies', [])
            print(f"✅ Stored anomaly: {txn.get('transaction_id')} - {len(anomalies)} detection(s)")
            
        elif data.get('type') == 'transaction':
            in_memory_transactions.append(data.get('payload'))
            
        return jsonify({"status": "success"}), 200
    
    return jsonify({"status": "error", "message": "No data received"}), 400


@app.route('/get_anomalies', methods=['GET'])
def get_anomalies():
    """
    Serves the list of anomalies to the dashboard
    Supports filtering by risk level and anomaly type
    """
    risk_level = request.args.get('risk_level', None)
    anomaly_type = request.args.get('anomaly_type', None)
    
    filtered_anomalies = in_memory_anomalies
    
    # Apply filters
    if risk_level:
        filtered_anomalies = [
            a for a in filtered_anomalies 
            if a.get('highest_risk_level') == risk_level
        ]
    
    if anomaly_type:
        filtered_anomalies = [
            a for a in filtered_anomalies 
            if any(ano.get('anomaly_type') == anomaly_type for ano in a.get('anomalies', []))
        ]
    
    return jsonify(filtered_anomalies), 200


@app.route('/get_statistics', methods=['GET'])
def get_statistics():
    """
    Provides statistics about stored data
    """
    # Count anomalies by type
    anomaly_type_counts = {}
    risk_level_counts = {'High': 0, 'Moderate': 0, 'Low': 0}
    
    for anomaly_record in in_memory_anomalies:
        # Count by risk level
        risk = anomaly_record.get('highest_risk_level', 'Unknown')
        risk_level_counts[risk] = risk_level_counts.get(risk, 0) + 1
        
        # Count by anomaly type
        for anomaly in anomaly_record.get('anomalies', []):
            atype = anomaly.get('anomaly_type', 'Unknown')
            anomaly_type_counts[atype] = anomaly_type_counts.get(atype, 0) + 1
    
    return jsonify({
        'total_anomalies': len(in_memory_anomalies),
        'total_transactions': len(in_memory_transactions),
        'anomaly_type_counts': anomaly_type_counts,
        'risk_level_counts': risk_level_counts
    }), 200


@app.route('/clear_data', methods=['POST'])
def clear_data():
    """
    Clears all stored data (useful for testing)
    """
    global in_memory_anomalies, in_memory_transactions
    in_memory_anomalies = []
    in_memory_transactions = []
    print("🗑️ All data cleared")
    return jsonify({"status": "success", "message": "All data cleared"}), 200


if __name__ == '__main__':
    print("=" * 60)
    print("🗄️ DATABASE SERVICE STARTING")
    print("=" * 60)
    print("Running on http://127.0.0.1:5002")
    print("Endpoints:")
    print("  - POST /store_data       (Store anomalies/transactions)")
    print("  - GET  /get_anomalies    (Retrieve anomalies)")
    print("  - GET  /get_statistics   (Get statistics)")
    print("  - POST /clear_data       (Clear all data)")
    print("=" * 60)
    print("⚠️ This must be running BEFORE the detection engine and dashboard")
    print("=" * 60)
    
    app.run(port=5002, debug=True, use_reloader=False)




    23-01-2025 before toggle

import json
import math
from flask import Flask, jsonify, request

app = Flask(__name__)

# In-memory storage
in_memory_anomalies = []
in_memory_transactions = []


def sanitize_for_json(obj):
    """
    Recursively sanitize data to ensure JSON compatibility
    Handles inf, -inf, nan, and other problematic values
    """
    if isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [sanitize_for_json(item) for item in obj]
    elif isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return 0.0
        return obj
    elif isinstance(obj, (int, str, bool, type(None))):
        return obj
    else:
        # Try to convert to string for unknown types
        try:
            return str(obj)
        except:
            return None


@app.route('/store_data', methods=['POST'])
def store_data():
    """
    Receives and stores data from the anomaly detection engine
    New schema supports multiple anomaly types per transaction
    """
    try:
        data = request.json
        
        if data:
            # CRITICAL: Sanitize incoming data to prevent JSON errors
            data = sanitize_for_json(data)
            
            if data.get('type') == 'anomaly':
                anomaly_payload = data.get('payload')
                
                # Additional validation: ensure payload is JSON-serializable
                try:
                    json.dumps(anomaly_payload)  # Test serialization
                except (ValueError, TypeError) as e:
                    print(f"⚠️ Warning: Payload had JSON issues, sanitizing: {e}")
                    anomaly_payload = sanitize_for_json(anomaly_payload)
                
                in_memory_anomalies.append(anomaly_payload)
                
                # Print summary
                txn = anomaly_payload.get('transaction', {})
                anomalies = anomaly_payload.get('anomalies', [])
                print(f"✅ Stored anomaly: {txn.get('transaction_id')} - {len(anomalies)} detection(s)")
                
            elif data.get('type') == 'transaction':
                transaction_payload = sanitize_for_json(data.get('payload'))
                in_memory_transactions.append(transaction_payload)
                
            return jsonify({"status": "success"}), 200
        
        return jsonify({"status": "error", "message": "No data received"}), 400
        
    except Exception as e:
        print(f"❌ Error in store_data: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/get_anomalies', methods=['GET'])
def get_anomalies():
    """
    Serves the list of anomalies to the dashboard
    Supports filtering by risk level and anomaly type
    """
    try:
        risk_level = request.args.get('risk_level', None)
        anomaly_type = request.args.get('anomaly_type', None)
        
        filtered_anomalies = in_memory_anomalies
        
        # Apply filters
        if risk_level:
            filtered_anomalies = [
                a for a in filtered_anomalies 
                if a.get('highest_risk_level') == risk_level
            ]
        
        if anomaly_type:
            filtered_anomalies = [
                a for a in filtered_anomalies 
                if any(ano.get('anomaly_type') == anomaly_type for ano in a.get('anomalies', []))
            ]
        
        # Ensure data is JSON-safe before returning
        filtered_anomalies = sanitize_for_json(filtered_anomalies)
        
        return jsonify(filtered_anomalies), 200
        
    except Exception as e:
        print(f"❌ Error in get_anomalies: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/get_statistics', methods=['GET'])
def get_statistics():
    """
    Provides statistics about stored data
    """
    try:
        # Count anomalies by type
        anomaly_type_counts = {}
        risk_level_counts = {'High': 0, 'Moderate': 0, 'Low': 0}
        
        for anomaly_record in in_memory_anomalies:
            # Count by risk level
            risk = anomaly_record.get('highest_risk_level', 'Unknown')
            risk_level_counts[risk] = risk_level_counts.get(risk, 0) + 1
            
            # Count by anomaly type
            for anomaly in anomaly_record.get('anomalies', []):
                atype = anomaly.get('anomaly_type', 'Unknown')
                anomaly_type_counts[atype] = anomaly_type_counts.get(atype, 0) + 1
        
        stats = {
            'total_anomalies': len(in_memory_anomalies),
            'total_transactions': len(in_memory_transactions),
            'anomaly_type_counts': anomaly_type_counts,
            'risk_level_counts': risk_level_counts
        }
        
        # Ensure stats are JSON-safe
        stats = sanitize_for_json(stats)
        
        return jsonify(stats), 200
        
    except Exception as e:
        print(f"❌ Error in get_statistics: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/clear_data', methods=['POST'])
def clear_data():
    """
    Clears all stored data (useful for testing)
    """
    global in_memory_anomalies, in_memory_transactions
    in_memory_anomalies = []
    in_memory_transactions = []
    print("🗑️ All data cleared")
    return jsonify({"status": "success", "message": "All data cleared"}), 200


if __name__ == '__main__':
    print("=" * 60)
    print("🗄️ DATABASE SERVICE STARTING")
    print("=" * 60)
    print("Running on http://127.0.0.1:5002")
    print("Endpoints:")
    print("  - POST /store_data       (Store anomalies/transactions)")
    print("  - GET  /get_anomalies    (Retrieve anomalies)")
    print("  - GET  /get_statistics   (Get statistics)")
    print("  - POST /clear_data       (Clear all data)")
    print("=" * 60)
    print("⚠️ This must be running BEFORE the detection engine and dashboard")
    print("=" * 60)
    
    app.run(port=5002, debug=True, use_reloader=False)
    