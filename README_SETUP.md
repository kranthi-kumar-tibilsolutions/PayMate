# Advanced Anomaly Detection System - Setup Guide

## 🎯 Overview

This system implements **8 statistical detection methods** to identify various types of fraud and anomalies in payment transactions. It supports both **live streaming** (one transaction at a time) and **batch processing** modes.

## 🏗️ Architecture

```
┌─────────────────┐
│  AW Simulator   │ (Port 5000)
│  - Live Mode    │
│  - Batch Mode   │
└────────┬────────┘
         │
         ├──────────────────┐
         │                  │
         ▼                  ▼
┌─────────────────┐  ┌──────────────────┐
│  Time Series    │  │  Detection Engine│
│  Service        │  │  - 8 Methods     │
│  (Port 5003)    │  │  - Live + Batch  │
└────────┬────────┘  └────────┬─────────┘
         │                    │
         └──────────┬─────────┘
                    ▼
         ┌─────────────────┐
         │  Database       │ (Port 5002)
         │  Service        │
         └────────┬────────┘
                  │
                  ▼
         ┌─────────────────┐
         │  Dashboard      │ (Port 5001)
         │  Server         │
         └─────────────────┘
```

## 📊 Detection Methods Implemented

| # | Detection Method | Risk Level | Description |
|---|------------------|------------|-------------|
| 1 | High Amount Anomaly | High | Day-of-week pattern analysis for wire transfers |
| 2 | Velocity/Smurfing | High | Rapid transaction detection (10+/hour) |
| 3 | Dormant Account | High | Large transactions after inactivity |
| 4 | Repeated Transactions | High | Duplicate amounts in short time |
| 5 | New Recipient | High | High-value to new merchants |
| 6 | Chargeback Abuse | Moderate | High chargeback rate detection |
| 7 | Data Breach Fraud | Low | Fraud score + amount patterns |
| 8 | High Fee Anomaly | Low | Unusual fee patterns |

## 🚀 Quick Start

### Step 1: Generate Mock Data

First, generate the enhanced CSV with all required fields:

```bash
python mock_data_generator.py
```

This creates `paymate_mock_data_enhanced.csv` with ~2000 transactions including:
- Core transaction fields
- Card details
- Fraud scores
- Dispute information
- Fee data

### Step 2: Start Services (In Order)

**Terminal 1 - Database:**
```bash
python db_v2.py
```
Wait for: `🗄️ DATABASE SERVICE STARTING`

**Terminal 2 - Time Series:**
```bash
python time_series.py
```
Wait for: Service starts on port 5003

**Terminal 3 - Simulator:**
```bash
python aw_simulator_v2.py
```
Wait for: `✅ Live streaming thread started.`

**Terminal 4 - Detection Engine:**
```bash
python anomaly_detection_engine_v2.py
```
Wait for: `🚀 ANOMALY DETECTION ENGINE STARTING`

**Terminal 5 - Dashboard:**
```bash
python dashboard_server_v2.py
```
Wait for: Server starts on port 5001

### Step 3: View Dashboard

Open your browser:
```
http://127.0.0.1:5001
```

## 📁 File Structure

```
project/
├── mock_data_generator.py          # Generate enhanced CSV
├── paymate_mock_data_enhanced.csv  # Generated data
│
├── detection_modules.py            # 8 detection methods
├── aw_simulator_v2.py             # Data simulator (live + batch)
├── time_series.py                 # Time series decomposition
├── anomaly_detection_engine_v2.py # Main detection orchestrator
├── db_v2.py                       # Database service
│
├── dashboard_v2.html              # Enhanced dashboard UI
├── dashboard_server_v2.py         # Dashboard backend
│
└── README_SETUP.md                # This file
```

## 🔧 Configuration

### Simulator Settings (aw_simulator_v2.py)

```python
BATCH_SIZE = 100                   # Transactions per batch
ENABLE_LIVE_STREAMING = True       # One-at-a-time to time series
ENABLE_BATCH_API = True            # Batch retrieval enabled
```

### Detection Engine Settings (anomaly_detection_engine_v2.py)

```python
ENABLE_LIVE_DETECTION = True       # Process from time series
ENABLE_BATCH_DETECTION = True      # Process from batch API
BATCH_SIZE = 50                    # Transactions per batch pull
BATCH_INTERVAL = 30                # Seconds between batch pulls
```

### Detection Thresholds (detection_modules.py)

Each detector has configurable thresholds:
- `VelocityAnomalyDetector.threshold = 10` (transactions/hour)
- `DormantAccountDetector.dormant_threshold_days = 30`
- `ChargebackAbuseDetector.chargeback_threshold = 0.05` (5%)
- etc.

## 🎮 API Endpoints

### Simulator (Port 5000)
- `GET /` - Health check
- `GET /get_transaction` - Get single transaction
- `GET /get_batch?size=N` - Get batch of N transactions
- `POST /reset` - Reset to beginning

### Database (Port 5002)
- `POST /store_data` - Store anomaly/transaction
- `GET /get_anomalies` - Retrieve all anomalies
- `GET /get_statistics` - Get statistics
- `POST /clear_data` - Clear all data

### Dashboard (Port 5001)
- `GET /` - Dashboard UI
- `GET /anomalies` - Anomalies JSON

## 📈 Dashboard Features

- **Real-time Updates**: Auto-refresh every 2 seconds
- **Multiple Filters**: Risk level, anomaly type, merchant, country
- **Statistics Cards**: Total anomalies, risk breakdown
- **Charts**: Anomaly type distribution, risk level pie chart
- **Detailed Table**: Shows all detected anomalies with reasons

## 🧪 Testing Different Scenarios

The mock data includes:

1. **Normal Transactions**: Majority of data
2. **Amount Anomalies**: 5% very high/low amounts
3. **Velocity Bursts**: 5 merchants with 15 rapid transactions
4. **High Fraud Scores**: Random high-risk transactions
5. **Chargebacks**: 3-15% dispute rate on anomalous transactions
6. **Fee Anomalies**: Varied fee structures

## 🔍 Monitoring Detection

Watch the console output for real-time detection:

```
🚨 ANOMALY DETECTED!
Transaction ID: tx_acct_supplier_001_731262
Merchant: acct_supplier_001
Amount: 450000 USD
Detected Anomalies: 2

1. Wire Transfer Fraud [High]
   Method: Time-Based Amount Analysis
   Reason: Amount 450,000 is 5.2σ from expected 75,000 for Mon at 14:00
   Confidence: 82.00%

2. Velocity/Smurfing [High]
   Method: Transaction Velocity Analysis
   Reason: 15 transactions in 60 minutes
   Confidence: 75.00%
```

## 🐛 Troubleshooting

### No Anomalies Detected
- Check if all services are running
- Verify mock data has anomalous transactions
- Check detection thresholds in `detection_modules.py`

### Connection Errors
- Ensure services start in order (DB → Time Series → Simulator → Engine → Dashboard)
- Check ports aren't already in use
- Verify URLs in configuration match

### Dashboard Not Updating
- Check browser console for errors
- Verify dashboard_server_v2.py is running
- Check db_v2.py is accessible

## 📊 Data Schema

### Enhanced CSV Fields

Required fields:
```
connected_account_id, transaction_id, payment_intent_id,
transaction_amount, currency, created_at, settled_at,
status, merchant_order_id, payment_method_type,
payment_method, country, card_brand, card_type,
card_country, fraud_score, fees, net_amount,
dispute_status, dispute_reason
```

### Anomaly Storage Format

```json
{
  "timestamp": "2025-09-01T13:18:10",
  "transaction": {...},
  "anomalies": [
    {
      "anomaly_type": "Wire Transfer Fraud",
      "detection_method": "Time-Based Amount Analysis",
      "risk_level": "High",
      "comment": "Amount is 5x normal",
      "confidence": 0.85,
      "metrics": {...}
    }
  ],
  "anomaly_count": 2,
  "highest_risk_level": "High",
  "highest_confidence": 0.85
}
```

## 🎓 Next Steps

1. **Tune Detection Thresholds**: Adjust based on your false positive rate
2. **Add More Detection Methods**: Implement additional statistical methods
3. **Integrate Real Data**: Replace simulator with actual Airwallex API
4. **Add Alerting**: Email/Slack notifications for high-risk anomalies
5. **Machine Learning**: Train ML models on historical anomaly data

## 💡 Tips

- Start with only live OR batch mode first to understand the flow
- Use `POST /clear_data` to reset database between tests
- Monitor console output to see detection logic in action
- Adjust `BATCH_INTERVAL` based on your data volume

## 🤝 Support

For issues or questions about specific detection methods, check the comments in `detection_modules.py` for detailed explanations of each algorithm.

---

**Built with ❤️ for fraud detection**