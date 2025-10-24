from flask import Flask, send_from_directory, jsonify, request
import requests

app = Flask(__name__)

DB_API_URL = "http://127.0.0.1:5002/get_anomalies"
STATS_API_URL = "http://127.0.0.1:5002/stats"

@app.route('/')
def serve_dashboard():
    """
    Serves the enhanced dashboard with multiple detection methods
    """
    return send_from_directory('.', 'dashboard_v2.html')

@app.route('/anomalies')
def get_anomalies_json():
    """
    Fetches anomalies from database service with optional filtering
    """
    try:
        # Forward any query parameters to the DB service
        risk_level = request.args.get('risk_level', None)
        anomaly_type = request.args.get('anomaly_type', None)
        
        params = {}
        if risk_level:
            params['risk_level'] = risk_level
        if anomaly_type:
            params['anomaly_type'] = anomaly_type
        
        response = requests.get(DB_API_URL, params=params, timeout=5)
        response.raise_for_status()
        anomalies = response.json()
        return jsonify(anomalies)
    except requests.exceptions.ConnectionError:
        print("⚠️ Connection error. Is db_v2.py running on port 5002?")
        return jsonify([]), 503
    except Exception as e:
        print(f"❌ Error: {e}")
        return jsonify([]), 500

if __name__ == '__main__':
    print("=" * 60)
    print("🎨 DASHBOARD SERVER STARTING")
    print("=" * 60)
    print("🌐 Open your browser and go to:")
    print("   http://127.0.0.1:5001")
    print("=" * 60)
    print("⚠️ Make sure these are running first:")
    print("   1. db_v2.py (port 5002)")
    print("   2. time_series.py (port 5003)")
    print("   3. aw_simulator_v2.py (port 5000)")
    print("   4. anomaly_detection_engine_v2.py")
    print("=" * 60)
    
    app.run(port=5001, debug=True, use_reloader=False)