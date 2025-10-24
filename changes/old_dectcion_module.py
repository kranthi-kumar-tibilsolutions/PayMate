# # """
# # Detection Modules for Anomaly Detection System
# # Each module implements a specific statistical detection method
# # """

# # import statistics
# # from collections import defaultdict
# # from datetime import datetime, timedelta
# # import numpy as np


# # class BaseDetector:
# #     """Base class for all detectors"""
    
# #     def __init__(self):
# #         self.name = "Base Detector"
# #         self.risk_level = "Low"
# #         self.requires_history = 5  # Minimum transactions needed
    
# #     def detect(self, transaction, history):
# #         """
# #         Args:
# #             transaction: Current transaction dict
# #             history: List of historical transactions for this merchant
# #         Returns:
# #             dict: Detection result with is_anomaly, comment, etc.
# #         """
# #         raise NotImplementedError


# # class HighAmountAnomalyDetector(BaseDetector):
# #     """
# #     Detection Method 1: Wire Transfer / High Amount Fraud
# #     Uses time-based pattern analysis with day-of-week seasonality
# #     """
    
# #     def __init__(self):
# #         super().__init__()
# #         self.name = "High Amount Anomaly"
# #         self.risk_level = "High"
# #         self.requires_history = 7
    
# #     def detect(self, transaction, history):
# #         if len(history) < self.requires_history:
# #             return self._no_anomaly("Insufficient history")
        
# #         current_amount = transaction['transaction_amount']
# #         current_time = datetime.strptime(transaction['created_at'], '%Y-%m-%d %H:%M:%S')
# #         current_dow = current_time.weekday()  # 0=Monday, 6=Sunday
# #         current_hour = current_time.hour
        
# #         # Calculate day-of-week pattern
# #         dow_amounts = defaultdict(list)
# #         for txn in history:
# #             txn_time = datetime.strptime(txn['created_at'], '%Y-%m-%d %H:%M:%S')
# #             dow_amounts[txn_time.weekday()].append(txn['transaction_amount'])
        
# #         # Get expected amount for this day of week
# #         if current_dow in dow_amounts and len(dow_amounts[current_dow]) >= 2:
# #             expected_median = statistics.median(dow_amounts[current_dow])
# #             expected_std = statistics.stdev(dow_amounts[current_dow]) if len(dow_amounts[current_dow]) > 1 else expected_median * 0.3
            
# #             z_score = (current_amount - expected_median) / expected_std if expected_std > 0 else 0
            
# #             if abs(z_score) > 3:  # 3 standard deviations
# #                 return {
# #                     'is_anomaly': True,
# #                     'anomaly_type': 'Wire Transfer Fraud',
# #                     'detection_method': 'Time-Based Amount Analysis',
# #                     'risk_level': self.risk_level,
# #                     'comment': f'Amount {current_amount:,} is {abs(z_score):.1f}σ from expected {expected_median:,} for {["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][current_dow]} at {current_hour}:00',
# #                     'confidence': min(0.99, abs(z_score) / 10),
# #                     'metrics': {
# #                         'z_score': round(z_score, 2),
# #                         'expected': int(expected_median),
# #                         'actual': current_amount
# #                     }
# #                 }
        
# #         return self._no_anomaly("Amount within normal range")
    
# #     def _no_anomaly(self, reason):
# #         return {
# #             'is_anomaly': False,
# #             'anomaly_type': None,
# #             'detection_method': self.name,
# #             'risk_level': None,
# #             'comment': reason,
# #             'confidence': 0,
# #             'metrics': {}
# #         }


# # class VelocityAnomalyDetector(BaseDetector):
# #     """
# #     Detection Method 2: Smurfing / Velocity Fraud
# #     Detects rapid-fire transactions (>10 per hour)
# #     """
    
# #     def __init__(self):
# #         super().__init__()
# #         self.name = "Velocity Anomaly"
# #         self.risk_level = "High"
# #         self.requires_history = 3
# #         self.time_window_minutes = 60
# #         self.threshold = 10
    
# #     def detect(self, transaction, history):
# #         current_time = datetime.strptime(transaction['created_at'], '%Y-%m-%d %H:%M:%S')
        
# #         # Count transactions in last hour
# #         recent_count = 0
# #         recent_amount = 0
# #         cutoff_time = current_time - timedelta(minutes=self.time_window_minutes)
        
# #         for txn in history:
# #             txn_time = datetime.strptime(txn['created_at'], '%Y-%m-%d %H:%M:%S')
# #             if txn_time >= cutoff_time:
# #                 recent_count += 1
# #                 recent_amount += txn['transaction_amount']
        
# #         if recent_count >= self.threshold:
# #             avg_amount = recent_amount / recent_count if recent_count > 0 else 0
# #             return {
# #                 'is_anomaly': True,
# #                 'anomaly_type': 'Smurfing/Velocity Fraud',
# #                 'detection_method': 'Transaction Velocity Analysis',
# #                 'risk_level': self.risk_level,
# #                 'comment': f'{recent_count} transactions in {self.time_window_minutes} minutes (threshold: {self.threshold}), total: {recent_amount:,}, avg: {avg_amount:,.0f}',
# #                 'confidence': min(0.99, recent_count / (self.threshold * 2)),
# #                 'metrics': {
# #                     'transaction_count': recent_count,
# #                     'time_window_minutes': self.time_window_minutes,
# #                     'total_amount': recent_amount,
# #                     'avg_amount': int(avg_amount)
# #                 }
# #             }
        
# #         return self._no_anomaly(f"Only {recent_count} transactions in last hour")
    
# #     def _no_anomaly(self, reason):
# #         return {
# #             'is_anomaly': False,
# #             'anomaly_type': None,
# #             'detection_method': self.name,
# #             'risk_level': None,
# #             'comment': reason,
# #             'confidence': 0,
# #             'metrics': {}
# #         }


# # class DormantAccountDetector(BaseDetector):
# #     """
# #     Detection Method 3: Dormant Account Takeover (Bust-Out Fraud)
# #     Detects large transactions after long inactivity
# #     """
    
# #     def __init__(self):
# #         super().__init__()
# #         self.name = "Dormant Account Anomaly"
# #         self.risk_level = "High"
# #         self.requires_history = 2
# #         self.dormant_threshold_days = 30
    
# #     def detect(self, transaction, history):
# #         if len(history) < 2:
# #             return self._no_anomaly("New account")
        
# #         current_time = datetime.strptime(transaction['created_at'], '%Y-%m-%d %H:%M:%S')
# #         current_amount = transaction['transaction_amount']
        
# #         # Get last transaction time
# #         last_txn = history[-1]
# #         last_time = datetime.strptime(last_txn['created_at'], '%Y-%m-%d %H:%M:%S')
# #         days_inactive = (current_time - last_time).days
        
# #         # Get historical average
# #         hist_amounts = [t['transaction_amount'] for t in history]
# #         avg_amount = statistics.mean(hist_amounts)
# #         max_amount = max(hist_amounts)
        
# #         # Check if dormant + high amount
# #         if days_inactive >= self.dormant_threshold_days and current_amount > avg_amount * 5:
# #             return {
# #                 'is_anomaly': True,
# #                 'anomaly_type': 'Dormant Account Takeover',
# #                 'detection_method': 'Inactivity + Amount Spike',
# #                 'risk_level': self.risk_level,
# #                 'comment': f'Account inactive for {days_inactive} days, then transaction of {current_amount:,} (5x avg of {avg_amount:,.0f})',
# #                 'confidence': min(0.99, (days_inactive / 100) + (current_amount / (avg_amount * 10))),
# #                 'metrics': {
# #                     'days_inactive': days_inactive,
# #                     'current_amount': current_amount,
# #                     'historical_avg': int(avg_amount),
# #                     'spike_multiplier': round(current_amount / avg_amount, 1)
# #                 }
# #             }
        
# #         return self._no_anomaly(f"Active account ({days_inactive} days since last)")
    
# #     def _no_anomaly(self, reason):
# #         return {
# #             'is_anomaly': False,
# #             'anomaly_type': None,
# #             'detection_method': self.name,
# #             'risk_level': None,
# #             'comment': reason,
# #             'confidence': 0,
# #             'metrics': {}
# #         }


# # class RepeatedTransactionDetector(BaseDetector):
# #     """
# #     Detection Method 4: Fake/Repeated/Manipulated Transactions
# #     Detects duplicate or near-duplicate amounts in short time
# #     """
    
# #     def __init__(self):
# #         super().__init__()
# #         self.name = "Repeated Transaction Anomaly"
# #         self.risk_level = "High"
# #         self.requires_history = 3
# #         self.time_window_minutes = 10
# #         self.similarity_threshold = 0.02  # 2% difference
    
# #     def detect(self, transaction, history):
# #         current_time = datetime.strptime(transaction['created_at'], '%Y-%m-%d %H:%M:%S')
# #         current_amount = transaction['transaction_amount']
        
# #         # Look for similar amounts in recent window
# #         cutoff_time = current_time - timedelta(minutes=self.time_window_minutes)
# #         similar_count = 0
# #         similar_txns = []
        
# #         for txn in history:
# #             txn_time = datetime.strptime(txn['created_at'], '%Y-%m-%d %H:%M:%S')
# #             if txn_time >= cutoff_time:
# #                 txn_amount = txn['transaction_amount']
# #                 diff_pct = abs(txn_amount - current_amount) / current_amount if current_amount > 0 else 0
                
# #                 if diff_pct <= self.similarity_threshold:
# #                     similar_count += 1
# #                     similar_txns.append(txn)
        
# #         if similar_count >= 3:  # 3+ identical amounts
# #             return {
# #                 'is_anomaly': True,
# #                 'anomaly_type': 'Fake/Repeated Transactions',
# #                 'detection_method': 'Duplicate Amount Detection',
# #                 'risk_level': self.risk_level,
# #                 'comment': f'{similar_count} near-identical transactions of ~{current_amount:,} in {self.time_window_minutes} minutes',
# #                 'confidence': min(0.99, similar_count / 10),
# #                 'metrics': {
# #                     'duplicate_count': similar_count,
# #                     'amount': current_amount,
# #                     'time_window_minutes': self.time_window_minutes
# #                 }
# #             }
        
# #         return self._no_anomaly("No repeated patterns detected")
    
# #     def _no_anomaly(self, reason):
# #         return {
# #             'is_anomaly': False,
# #             'anomaly_type': None,
# #             'detection_method': self.name,
# #             'risk_level': None,
# #             'comment': reason,
# #             'confidence': 0,
# #             'metrics': {}
# #         }


# # class NewRecipientDetector(BaseDetector):
# #     """
# #     Detection Method 5: Vendor Impersonation (BEC)
# #     Detects high-value payments to merchants not seen before
# #     """
    
# #     def __init__(self):
# #         super().__init__()
# #         self.name = "New Recipient Anomaly"
# #         self.risk_level = "High"
# #         self.requires_history = 5
# #         self.high_value_threshold = 100000
    
# #     def detect(self, transaction, history):
# #         # Note: In real scenario, we'd check if connected_account_id is new
# #         # For simulation, we check if this merchant has low transaction count
        
# #         if len(history) <= 3 and transaction['transaction_amount'] >= self.high_value_threshold:
# #             return {
# #                 'is_anomaly': True,
# #                 'anomaly_type': 'Vendor Impersonation (BEC)',
# #                 'detection_method': 'New Recipient High Value',
# #                 'risk_level': self.risk_level,
# #                 'comment': f'High-value payment of {transaction["transaction_amount"]:,} to merchant with only {len(history)} prior transactions',
# #                 'confidence': min(0.99, transaction['transaction_amount'] / (self.high_value_threshold * 2)),
# #                 'metrics': {
# #                     'transaction_amount': transaction['transaction_amount'],
# #                     'merchant_history_count': len(history),
# #                     'threshold': self.high_value_threshold
# #                 }
# #             }
        
# #         return self._no_anomaly("Established merchant relationship")
    
# #     def _no_anomaly(self, reason):
# #         return {
# #             'is_anomaly': False,
# #             'anomaly_type': None,
# #             'detection_method': self.name,
# #             'risk_level': None,
# #             'comment': reason,
# #             'confidence': 0,
# #             'metrics': {}
# #         }


# # class ChargebackAbuseDetector(BaseDetector):
# #     """
# #     Detection Method 6: Friendly Fraud / Chargeback Abuse
# #     Detects high chargeback rates
# #     """
    
# #     def __init__(self):
# #         super().__init__()
# #         self.name = "Chargeback Abuse Anomaly"
# #         self.risk_level = "Moderate"
# #         self.requires_history = 10
# #         self.chargeback_threshold = 0.05  # 5% chargeback rate
    
# #     def detect(self, transaction, history):
# #         if len(history) < self.requires_history:
# #             return self._no_anomaly("Insufficient history")
        
# #         # Count chargebacks in recent history
# #         total_txns = len(history)
# #         chargeback_count = sum(1 for t in history if t.get('dispute_status', '') != '')
        
# #         chargeback_rate = chargeback_count / total_txns if total_txns > 0 else 0
        
# #         if chargeback_rate >= self.chargeback_threshold:
# #             return {
# #                 'is_anomaly': True,
# #                 'anomaly_type': 'Chargeback Abuse',
# #                 'detection_method': 'Chargeback Rate Analysis',
# #                 'risk_level': self.risk_level,
# #                 'comment': f'Chargeback rate of {chargeback_rate*100:.1f}% ({chargeback_count}/{total_txns}) exceeds {self.chargeback_threshold*100}% threshold',
# #                 'confidence': min(0.99, chargeback_rate / 0.2),
# #                 'metrics': {
# #                     'chargeback_count': chargeback_count,
# #                     'total_transactions': total_txns,
# #                     'chargeback_rate': round(chargeback_rate, 3)
# #                 }
# #             }
        
# #         return self._no_anomaly(f"Chargeback rate {chargeback_rate*100:.1f}% is acceptable")
    
# #     def _no_anomaly(self, reason):
# #         return {
# #             'is_anomaly': False,
# #             'anomaly_type': None,
# #             'detection_method': self.name,
# #             'risk_level': None,
# #             'comment': reason,
# #             'confidence': 0,
# #             'metrics': {}
# #         }


# # class DataBreachDetector(BaseDetector):
# #     """
# #     Detection Method 7: Data Breach Induced Fraud
# #     Uses fraud score and amount patterns
# #     """
    
# #     def __init__(self):
# #         super().__init__()
# #         self.name = "Data Breach Fraud Anomaly"
# #         self.risk_level = "Low"
# #         self.requires_history = 5
# #         self.fraud_score_threshold = 70
    
# #     def detect(self, transaction, history):
# #         current_fraud_score = transaction.get('fraud_score', 0)
# #         current_amount = transaction['transaction_amount']
        
# #         if len(history) >= self.requires_history:
# #             # Calculate median amount (robust to outliers)
# #             hist_amounts = [t['transaction_amount'] for t in history]
# #             median_amount = statistics.median(hist_amounts)
            
# #             # Modified Z-score using MAD (Median Absolute Deviation)
# #             mad = statistics.median([abs(x - median_amount) for x in hist_amounts])
# #             modified_z = (current_amount - median_amount) / (mad * 1.4826) if mad > 0 else 0
            
# #             if current_fraud_score >= self.fraud_score_threshold and abs(modified_z) > 3.5:
# #                 return {
# #                     'is_anomaly': True,
# #                     'anomaly_type': 'Data Breach Fraud',
# #                     'detection_method': 'Fraud Score + Modified Z-Score',
# #                     'risk_level': self.risk_level,
# #                     'comment': f'High fraud score ({current_fraud_score}) with unusual amount {current_amount:,} (modified Z={modified_z:.1f})',
# #                     'confidence': min(0.99, (current_fraud_score / 100) * 0.7 + (abs(modified_z) / 10) * 0.3),
# #                     'metrics': {
# #                         'fraud_score': current_fraud_score,
# #                         'modified_z_score': round(modified_z, 2),
# #                         'median_amount': int(median_amount)
# #                     }
# #                 }
        
# #         return self._no_anomaly(f"Fraud score {current_fraud_score} is acceptable")
    
# #     def _no_anomaly(self, reason):
# #         return {
# #             'is_anomaly': False,
# #             'anomaly_type': None,
# #             'detection_method': self.name,
# #             'risk_level': None,
# #             'comment': reason,
# #             'confidence': 0,
# #             'metrics': {}
# #         }


# # class HighFeeAnomalyDetector(BaseDetector):
# #     """
# #     Detection Method 8: ACH Fraud / High Fee Anomaly
# #     Detects unusual fee patterns or net amount discrepancies
# #     """
    
# #     def __init__(self):
# #         super().__init__()
# #         self.name = "High Fee Anomaly"
# #         self.risk_level = "Low"
# #         self.requires_history = 5
    
# #     def detect(self, transaction, history):
# #         if len(history) < self.requires_history:
# #             return self._no_anomaly("Insufficient history")
        
# #         current_amount = transaction['transaction_amount']
# #         current_fees = transaction.get('fees', 0)
# #         current_fee_pct = (current_fees / current_amount * 100) if current_amount > 0 else 0
        
# #         # Calculate historical fee percentages
# #         hist_fee_pcts = []
# #         for t in history:
# #             amt = t['transaction_amount']
# #             fee = t.get('fees', 0)
# #             if amt > 0:
# #                 hist_fee_pcts.append((fee / amt) * 100)
        
# #         if len(hist_fee_pcts) >= 3:
# #             avg_fee_pct = statistics.mean(hist_fee_pcts)
# #             std_fee_pct = statistics.stdev(hist_fee_pcts) if len(hist_fee_pcts) > 1 else avg_fee_pct * 0.3
            
# #             z_score = (current_fee_pct - avg_fee_pct) / std_fee_pct if std_fee_pct > 0 else 0
            
# #             if abs(z_score) > 3:
# #                 return {
# #                     'is_anomaly': True,
# #                     'anomaly_type': 'ACH/Fee Fraud',
# #                     'detection_method': 'Fee Pattern Analysis',
# #                     'risk_level': self.risk_level,
# #                     'comment': f'Fee of {current_fee_pct:.2f}% ({current_fees:,}) is {abs(z_score):.1f}σ from expected {avg_fee_pct:.2f}%',
# #                     'confidence': min(0.99, abs(z_score) / 10),
# #                     'metrics': {
# #                         'current_fee_pct': round(current_fee_pct, 2),
# #                         'expected_fee_pct': round(avg_fee_pct, 2),
# #                         'z_score': round(z_score, 2),
# #                         'fee_amount': current_fees
# #                     }
# #                 }
        
# #         return self._no_anomaly("Fee pattern is normal")
    
# #     def _no_anomaly(self, reason):
# #         return {
# #             'is_anomaly': False,
# #             'anomaly_type': None,
# #             'detection_method': self.name,
# #             'risk_level': None,
# #             'comment': reason,
# #             'confidence': 0,
# #             'metrics': {}
# #         }


# # # Detector Registry
# # ALL_DETECTORS = [
# #     HighAmountAnomalyDetector(),
# #     VelocityAnomalyDetector(),
# #     DormantAccountDetector(),
# #     RepeatedTransactionDetector(),
# #     NewRecipientDetector(),
# #     ChargebackAbuseDetector(),
# #     DataBreachDetector(),
# #     HighFeeAnomalyDetector()
# # ]


# # def run_all_detections(transaction, history):
# #     """
# #     Run all detection modules on a transaction
# #     Returns list of all detected anomalies
# #     """
# #     detected_anomalies = []
    
# #     for detector in ALL_DETECTORS:
# #         result = detector.detect(transaction, history)
# #         if result['is_anomaly']:
# #             detected_anomalies.append(result)
    
# #     return detected_anomalies


# """
# Detection Modules for Anomaly Detection System
# Each module implements a specific statistical detection method
# """

# import statistics
# from collections import defaultdict
# from datetime import datetime, timedelta
# import numpy as np


# # ============================================================================
# # FIXED DATETIME PARSER - Handles all timestamp formats
# # ============================================================================
# def parse_timestamp(timestamp_str):
#     """
#     Parse various timestamp formats from Airwallex data
#     Handles: ISO format, GMT format, simple date-time, etc.
#     """
#     if isinstance(timestamp_str, datetime):
#         return timestamp_str
    
#     # List of all possible formats in your data
#     formats = [
#         '%Y-%m-%d %H:%M:%S',           # 2025-07-01 09:18:48
#         '%Y-%m-%dT%H:%M:%S',           # 2025-07-01T09:18:48
#         '%Y-%m-%dT%H:%M:%S.%f',        # 2025-07-01T09:18:48.123456
#         '%d-%m-%Y %H:%M',              # 01-07-2025 09:18
#         '%a, %d %b %Y %H:%M:%S GMT',   # Tue, 01 Jul 2025 00:10:02 GMT
#         '%Y-%m-%d %H:%M',              # 2025-07-01 09:18
#         '%d/%m/%Y %H:%M:%S',           # 01/07/2025 09:18:48
#         '%Y/%m/%d %H:%M:%S',           # 2025/07/01 09:18:48
#     ]
    
#     for fmt in formats:
#         try:
#             return datetime.strptime(timestamp_str, fmt)
#         except (ValueError, TypeError):
#             continue
    
#     # Fallback to pandas parser
#     try:
#         import pandas as pd
#         return pd.to_datetime(timestamp_str)
#     except:
#         print(f"⚠️ Warning: Could not parse timestamp '{timestamp_str}', using current time")
#         return datetime.now()


# class BaseDetector:
#     """Base class for all detectors"""
    
#     def __init__(self):
#         self.name = "Base Detector"
#         self.risk_level = "Low"
#         self.requires_history = 5  # Minimum transactions needed
    
#     def detect(self, transaction, history):
#         """
#         Args:
#             transaction: Current transaction dict
#             history: List of historical transactions for this merchant
#         Returns:
#             dict: Detection result with is_anomaly, comment, etc.
#         """
#         raise NotImplementedError


# class HighAmountAnomalyDetector(BaseDetector):
#     """
#     Detection Method 1: Wire Transfer / High Amount Fraud
#     Uses time-based pattern analysis with day-of-week seasonality
#     """
    
#     def __init__(self):
#         super().__init__()
#         self.name = "High Amount Anomaly"
#         self.risk_level = "High"
#         self.requires_history = 7
    
#     def detect(self, transaction, history):
#         if len(history) < self.requires_history:
#             return self._no_anomaly("Insufficient history")
        
#         current_amount = transaction['transaction_amount']
#         current_time = parse_timestamp(transaction['created_at'])  # FIXED
#         current_dow = current_time.weekday()  # 0=Monday, 6=Sunday
#         current_hour = current_time.hour
        
#         # Calculate day-of-week pattern
#         dow_amounts = defaultdict(list)
#         for txn in history:
#             txn_time = parse_timestamp(txn['created_at'])  # FIXED
#             dow_amounts[txn_time.weekday()].append(txn['transaction_amount'])
        
#         # Get expected amount for this day of week
#         if current_dow in dow_amounts and len(dow_amounts[current_dow]) >= 2:
#             expected_median = statistics.median(dow_amounts[current_dow])
#             expected_std = statistics.stdev(dow_amounts[current_dow]) if len(dow_amounts[current_dow]) > 1 else expected_median * 0.3
            
#             z_score = (current_amount - expected_median) / expected_std if expected_std > 0 else 0
            
#             if abs(z_score) > 3:  # 3 standard deviations
#                 return {
#                     'is_anomaly': True,
#                     'anomaly_type': 'Wire Transfer Fraud',
#                     'detection_method': 'Time-Based Amount Analysis',
#                     'risk_level': self.risk_level,
#                     'comment': f'Amount {current_amount:,} is {abs(z_score):.1f}σ from expected {expected_median:,} for {["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][current_dow]} at {current_hour}:00',
#                     'confidence': min(0.99, abs(z_score) / 10),
#                     'metrics': {
#                         'z_score': round(z_score, 2),
#                         'expected': int(expected_median),
#                         'actual': current_amount
#                     }
#                 }
        
#         return self._no_anomaly("Amount within normal range")
    
#     def _no_anomaly(self, reason):
#         return {
#             'is_anomaly': False,
#             'anomaly_type': None,
#             'detection_method': self.name,
#             'risk_level': None,
#             'comment': reason,
#             'confidence': 0,
#             'metrics': {}
#         }


# class VelocityAnomalyDetector(BaseDetector):
#     """
#     Detection Method 2: Smurfing / Velocity Fraud
#     Detects rapid-fire transactions (>10 per hour)
#     """
    
#     def __init__(self):
#         super().__init__()
#         self.name = "Velocity Anomaly"
#         self.risk_level = "High"
#         self.requires_history = 3
#         self.time_window_minutes = 60
#         self.threshold = 10
    
#     def detect(self, transaction, history):
#         current_time = parse_timestamp(transaction['created_at'])  # FIXED
        
#         # Count transactions in last hour
#         recent_count = 0
#         recent_amount = 0
#         cutoff_time = current_time - timedelta(minutes=self.time_window_minutes)
        
#         for txn in history:
#             txn_time = parse_timestamp(txn['created_at'])  # FIXED
#             if txn_time >= cutoff_time:
#                 recent_count += 1
#                 recent_amount += txn['transaction_amount']
        
#         if recent_count >= self.threshold:
#             avg_amount = recent_amount / recent_count if recent_count > 0 else 0
#             return {
#                 'is_anomaly': True,
#                 'anomaly_type': 'Smurfing/Velocity Fraud',
#                 'detection_method': 'Transaction Velocity Analysis',
#                 'risk_level': self.risk_level,
#                 'comment': f'{recent_count} transactions in {self.time_window_minutes} minutes (threshold: {self.threshold}), total: {recent_amount:,}, avg: {avg_amount:,.0f}',
#                 'confidence': min(0.99, recent_count / (self.threshold * 2)),
#                 'metrics': {
#                     'transaction_count': recent_count,
#                     'time_window_minutes': self.time_window_minutes,
#                     'total_amount': recent_amount,
#                     'avg_amount': int(avg_amount)
#                 }
#             }
        
#         return self._no_anomaly(f"Only {recent_count} transactions in last hour")
    
#     def _no_anomaly(self, reason):
#         return {
#             'is_anomaly': False,
#             'anomaly_type': None,
#             'detection_method': self.name,
#             'risk_level': None,
#             'comment': reason,
#             'confidence': 0,
#             'metrics': {}
#         }


# class DormantAccountDetector(BaseDetector):
#     """
#     Detection Method 3: Dormant Account Takeover (Bust-Out Fraud)
#     Detects large transactions after long inactivity
#     """
    
#     def __init__(self):
#         super().__init__()
#         self.name = "Dormant Account Anomaly"
#         self.risk_level = "High"
#         self.requires_history = 2
#         self.dormant_threshold_days = 30
    
#     def detect(self, transaction, history):
#         if len(history) < 2:
#             return self._no_anomaly("New account")
        
#         current_time = parse_timestamp(transaction['created_at'])  # FIXED
#         current_amount = transaction['transaction_amount']
        
#         # Get last transaction time
#         last_txn = history[-1]
#         last_time = parse_timestamp(last_txn['created_at'])  # FIXED
#         days_inactive = (current_time - last_time).days
        
#         # Get historical average
#         hist_amounts = [t['transaction_amount'] for t in history]
#         avg_amount = statistics.mean(hist_amounts)
#         max_amount = max(hist_amounts)
        
#         # Check if dormant + high amount
#         if days_inactive >= self.dormant_threshold_days and current_amount > avg_amount * 5:
#             return {
#                 'is_anomaly': True,
#                 'anomaly_type': 'Dormant Account Takeover',
#                 'detection_method': 'Inactivity + Amount Spike',
#                 'risk_level': self.risk_level,
#                 'comment': f'Account inactive for {days_inactive} days, then transaction of {current_amount:,} (5x avg of {avg_amount:,.0f})',
#                 'confidence': min(0.99, (days_inactive / 100) + (current_amount / (avg_amount * 10))),
#                 'metrics': {
#                     'days_inactive': days_inactive,
#                     'current_amount': current_amount,
#                     'historical_avg': int(avg_amount),
#                     'spike_multiplier': round(current_amount / avg_amount, 1)
#                 }
#             }
        
#         return self._no_anomaly(f"Active account ({days_inactive} days since last)")
    
#     def _no_anomaly(self, reason):
#         return {
#             'is_anomaly': False,
#             'anomaly_type': None,
#             'detection_method': self.name,
#             'risk_level': None,
#             'comment': reason,
#             'confidence': 0,
#             'metrics': {}
#         }


# class RepeatedTransactionDetector(BaseDetector):
#     """
#     Detection Method 4: Fake/Repeated/Manipulated Transactions
#     Detects duplicate or near-duplicate amounts in short time
#     """
    
#     def __init__(self):
#         super().__init__()
#         self.name = "Repeated Transaction Anomaly"
#         self.risk_level = "High"
#         self.requires_history = 3
#         self.time_window_minutes = 10
#         self.similarity_threshold = 0.02  # 2% difference
    
#     def detect(self, transaction, history):
#         current_time = parse_timestamp(transaction['created_at'])  # FIXED
#         current_amount = transaction['transaction_amount']
        
#         # Look for similar amounts in recent window
#         cutoff_time = current_time - timedelta(minutes=self.time_window_minutes)
#         similar_count = 0
#         similar_txns = []
        
#         for txn in history:
#             txn_time = parse_timestamp(txn['created_at'])  # FIXED
#             if txn_time >= cutoff_time:
#                 txn_amount = txn['transaction_amount']
#                 diff_pct = abs(txn_amount - current_amount) / current_amount if current_amount > 0 else 0
                
#                 if diff_pct <= self.similarity_threshold:
#                     similar_count += 1
#                     similar_txns.append(txn)
        
#         if similar_count >= 3:  # 3+ identical amounts
#             return {
#                 'is_anomaly': True,
#                 'anomaly_type': 'Fake/Repeated Transactions',
#                 'detection_method': 'Duplicate Amount Detection',
#                 'risk_level': self.risk_level,
#                 'comment': f'{similar_count} near-identical transactions of ~{current_amount:,} in {self.time_window_minutes} minutes',
#                 'confidence': min(0.99, similar_count / 10),
#                 'metrics': {
#                     'duplicate_count': similar_count,
#                     'amount': current_amount,
#                     'time_window_minutes': self.time_window_minutes
#                 }
#             }
        
#         return self._no_anomaly("No repeated patterns detected")
    
#     def _no_anomaly(self, reason):
#         return {
#             'is_anomaly': False,
#             'anomaly_type': None,
#             'detection_method': self.name,
#             'risk_level': None,
#             'comment': reason,
#             'confidence': 0,
#             'metrics': {}
#         }


# class NewRecipientDetector(BaseDetector):
#     """
#     Detection Method 5: Vendor Impersonation (BEC)
#     Detects high-value payments to merchants not seen before
#     """
    
#     def __init__(self):
#         super().__init__()
#         self.name = "New Recipient Anomaly"
#         self.risk_level = "High"
#         self.requires_history = 5
#         self.high_value_threshold = 100000
    
#     def detect(self, transaction, history):
#         # Note: In real scenario, we'd check if connected_account_id is new
#         # For simulation, we check if this merchant has low transaction count
        
#         if len(history) <= 3 and transaction['transaction_amount'] >= self.high_value_threshold:
#             return {
#                 'is_anomaly': True,
#                 'anomaly_type': 'Vendor Impersonation (BEC)',
#                 'detection_method': 'New Recipient High Value',
#                 'risk_level': self.risk_level,
#                 'comment': f'High-value payment of {transaction["transaction_amount"]:,} to merchant with only {len(history)} prior transactions',
#                 'confidence': min(0.99, transaction['transaction_amount'] / (self.high_value_threshold * 2)),
#                 'metrics': {
#                     'transaction_amount': transaction['transaction_amount'],
#                     'merchant_history_count': len(history),
#                     'threshold': self.high_value_threshold
#                 }
#             }
        
#         return self._no_anomaly("Established merchant relationship")
    
#     def _no_anomaly(self, reason):
#         return {
#             'is_anomaly': False,
#             'anomaly_type': None,
#             'detection_method': self.name,
#             'risk_level': None,
#             'comment': reason,
#             'confidence': 0,
#             'metrics': {}
#         }


# class ChargebackAbuseDetector(BaseDetector):
#     """
#     Detection Method 6: Friendly Fraud / Chargeback Abuse
#     Detects high chargeback rates
#     """
    
#     def __init__(self):
#         super().__init__()
#         self.name = "Chargeback Abuse Anomaly"
#         self.risk_level = "Moderate"
#         self.requires_history = 10
#         self.chargeback_threshold = 0.05  # 5% chargeback rate
    
#     def detect(self, transaction, history):
#         if len(history) < self.requires_history:
#             return self._no_anomaly("Insufficient history")
        
#         # Count chargebacks in recent history
#         total_txns = len(history)
#         chargeback_count = sum(1 for t in history if t.get('dispute_status', '') != '')
        
#         chargeback_rate = chargeback_count / total_txns if total_txns > 0 else 0
        
#         if chargeback_rate >= self.chargeback_threshold:
#             return {
#                 'is_anomaly': True,
#                 'anomaly_type': 'Chargeback Abuse',
#                 'detection_method': 'Chargeback Rate Analysis',
#                 'risk_level': self.risk_level,
#                 'comment': f'Chargeback rate of {chargeback_rate*100:.1f}% ({chargeback_count}/{total_txns}) exceeds {self.chargeback_threshold*100}% threshold',
#                 'confidence': min(0.99, chargeback_rate / 0.2),
#                 'metrics': {
#                     'chargeback_count': chargeback_count,
#                     'total_transactions': total_txns,
#                     'chargeback_rate': round(chargeback_rate, 3)
#                 }
#             }
        
#         return self._no_anomaly(f"Chargeback rate {chargeback_rate*100:.1f}% is acceptable")
    
#     def _no_anomaly(self, reason):
#         return {
#             'is_anomaly': False,
#             'anomaly_type': None,
#             'detection_method': self.name,
#             'risk_level': None,
#             'comment': reason,
#             'confidence': 0,
#             'metrics': {}
#         }


# class DataBreachDetector(BaseDetector):
#     """
#     Detection Method 7: Data Breach Induced Fraud
#     Uses fraud score and amount patterns
#     """
    
#     def __init__(self):
#         super().__init__()
#         self.name = "Data Breach Fraud Anomaly"
#         self.risk_level = "Low"
#         self.requires_history = 5
#         self.fraud_score_threshold = 70
    
#     def detect(self, transaction, history):
#         current_fraud_score = transaction.get('fraud_score', 0)
#         current_amount = transaction['transaction_amount']
        
#         if len(history) >= self.requires_history:
#             # Calculate median amount (robust to outliers)
#             hist_amounts = [t['transaction_amount'] for t in history]
#             median_amount = statistics.median(hist_amounts)
            
#             # Modified Z-score using MAD (Median Absolute Deviation)
#             mad = statistics.median([abs(x - median_amount) for x in hist_amounts])
#             modified_z = (current_amount - median_amount) / (mad * 1.4826) if mad > 0 else 0
            
#             if current_fraud_score >= self.fraud_score_threshold and abs(modified_z) > 3.5:
#                 return {
#                     'is_anomaly': True,
#                     'anomaly_type': 'Data Breach Fraud',
#                     'detection_method': 'Fraud Score + Modified Z-Score',
#                     'risk_level': self.risk_level,
#                     'comment': f'High fraud score ({current_fraud_score}) with unusual amount {current_amount:,} (modified Z={modified_z:.1f})',
#                     'confidence': min(0.99, (current_fraud_score / 100) * 0.7 + (abs(modified_z) / 10) * 0.3),
#                     'metrics': {
#                         'fraud_score': current_fraud_score,
#                         'modified_z_score': round(modified_z, 2),
#                         'median_amount': int(median_amount)
#                     }
#                 }
        
#         return self._no_anomaly(f"Fraud score {current_fraud_score} is acceptable")
    
#     def _no_anomaly(self, reason):
#         return {
#             'is_anomaly': False,
#             'anomaly_type': None,
#             'detection_method': self.name,
#             'risk_level': None,
#             'comment': reason,
#             'confidence': 0,
#             'metrics': {}
#         }


# class HighFeeAnomalyDetector(BaseDetector):
#     """
#     Detection Method 8: ACH Fraud / High Fee Anomaly
#     Detects unusual fee patterns or net amount discrepancies
#     """
    
#     def __init__(self):
#         super().__init__()
#         self.name = "High Fee Anomaly"
#         self.risk_level = "Low"
#         self.requires_history = 5
    
#     def detect(self, transaction, history):
#         if len(history) < self.requires_history:
#             return self._no_anomaly("Insufficient history")
        
#         current_amount = transaction['transaction_amount']
#         current_fees = transaction.get('fees', 0)
#         current_fee_pct = (current_fees / current_amount * 100) if current_amount > 0 else 0
        
#         # Calculate historical fee percentages
#         hist_fee_pcts = []
#         for t in history:
#             amt = t['transaction_amount']
#             fee = t.get('fees', 0)
#             if amt > 0:
#                 hist_fee_pcts.append((fee / amt) * 100)
        
#         if len(hist_fee_pcts) >= 3:
#             avg_fee_pct = statistics.mean(hist_fee_pcts)
#             std_fee_pct = statistics.stdev(hist_fee_pcts) if len(hist_fee_pcts) > 1 else avg_fee_pct * 0.3
            
#             z_score = (current_fee_pct - avg_fee_pct) / std_fee_pct if std_fee_pct > 0 else 0
            
#             if abs(z_score) > 3:
#                 return {
#                     'is_anomaly': True,
#                     'anomaly_type': 'ACH/Fee Fraud',
#                     'detection_method': 'Fee Pattern Analysis',
#                     'risk_level': self.risk_level,
#                     'comment': f'Fee of {current_fee_pct:.2f}% ({current_fees:,}) is {abs(z_score):.1f}σ from expected {avg_fee_pct:.2f}%',
#                     'confidence': min(0.99, abs(z_score) / 10),
#                     'metrics': {
#                         'current_fee_pct': round(current_fee_pct, 2),
#                         'expected_fee_pct': round(avg_fee_pct, 2),
#                         'z_score': round(z_score, 2),
#                         'fee_amount': current_fees
#                     }
#                 }
        
#         return self._no_anomaly("Fee pattern is normal")
    
#     def _no_anomaly(self, reason):
#         return {
#             'is_anomaly': False,
#             'anomaly_type': None,
#             'detection_method': self.name,
#             'risk_level': None,
#             'comment': reason,
#             'confidence': 0,
#             'metrics': {}
#         }


# # Detector Registry
# ALL_DETECTORS = [
#     HighAmountAnomalyDetector(),
#     VelocityAnomalyDetector(),
#     DormantAccountDetector(),
#     RepeatedTransactionDetector(),
#     NewRecipientDetector(),
#     ChargebackAbuseDetector(),
#     DataBreachDetector(),
#     HighFeeAnomalyDetector()
# ]


# def run_all_detections(transaction, history):
#     """
#     Run all detection modules on a transaction
#     Returns list of all detected anomalies
#     """
#     detected_anomalies = []
    
#     for detector in ALL_DETECTORS:
#         try:
#             result = detector.detect(transaction, history)
#             if result['is_anomaly']:
#                 detected_anomalies.append(result)
#         except Exception as e:
#             print(f"⚠️ Error in {detector.name}: {e}")
#             continue
    
#     return detected_anomalies



import requests
import json
import time
from collections import defaultdict
#from detection_modules import run_all_detections
#from detection_modules_adaptive import run_all_detections
from enhance_detection_modules_with_merchant_learning import run_all_detections

# API endpoints
TIME_SERIES_URL = "http://127.0.0.1:5003/get_residuals"
BATCH_API_URL = "http://127.0.0.1:5000/get_batch"
DB_API_URL = "http://127.0.0.1:5002/store_data"

# Merchant transaction history (for all detections)
merchant_histories = defaultdict(list)
HISTORY_SIZE = 100  # Keep last 100 transactions per merchant

# Track processed transactions
processed_transactions = set()

# Mode configuration
ENABLE_LIVE_DETECTION = True   # Process from time series (one at a time)
ENABLE_BATCH_DETECTION = True  # Process from batch API
BATCH_SIZE = 50                # Transactions per batch
BATCH_INTERVAL = 30            # Seconds between batch pulls


def process_transaction(transaction_data):
    """
    Process a single transaction through all detection modules
    Returns list of detected anomalies
    """
    transaction = transaction_data['transaction']
    merchant_id = transaction['connected_account_id']
    
    # Get merchant history
    history = merchant_histories[merchant_id]
    
    # Run all detection modules
    anomalies = run_all_detections(transaction, history)
    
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
    
    anomaly_record = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()),
        "transaction": transaction,
        "anomalies": anomalies,  # List of all detected anomaly types
        "anomaly_count": len(anomalies),
        "highest_risk_level": get_highest_risk_level(anomalies),
        "highest_confidence": max([a['confidence'] for a in anomalies])
    }
    
    try:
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
                print(f"   Confidence: {anomaly['confidence']:.2%}")
                if anomaly.get('metrics'):
                    print(f"   Metrics: {anomaly['metrics']}")
                print()
            print("=" * 80)
    except Exception as e:
        print(f"❌ Error storing anomaly: {e}")


def store_transaction(transaction):
    """
    Store all transactions in database (for audit trail)
    """
    try:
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
    
    while True:
        if not ENABLE_LIVE_DETECTION:
            time.sleep(5)
            continue
        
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
                        
                        # Process transaction
                        transaction = residual_data['original_transaction']['transaction']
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
    
    while True:
        if not ENABLE_BATCH_DETECTION:
            time.sleep(10)
            continue
        
        try:
            response = requests.get(f"{BATCH_API_URL}?size={BATCH_SIZE}", timeout=10)
            if response.status_code == 200:
                batch_data = response.json()
                transactions = batch_data.get('transactions', [])
                
                print(f"📦 Processing batch of {len(transactions)} transactions...")
                
                batch_anomalies = 0
                for txn in transactions:
                    # Create unique ID
                    txn_id = txn.get('transaction_id', '')
                    timestamp = txn.get('created_at', '')
                    unique_id = f"batch_{timestamp}_{txn_id}"
                    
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
        
        time.sleep(BATCH_INTERVAL)


def run_detection_engine():
    """
    Main orchestrator - runs both live and batch detection
    """
    import threading
    
    print("=" * 80)
    print("🚀 ANOMALY DETECTION ENGINE STARTING")
    print("=" * 80)
    print(f"Live Detection: {'✅ ENABLED' if ENABLE_LIVE_DETECTION else '❌ DISABLED'}")
    print(f"Batch Detection: {'✅ ENABLED' if ENABLE_BATCH_DETECTION else '❌ DISABLED'}")
    print(f"Detection Modules: 8 active")
    print("=" * 80)
    
    # Start live detection in main thread
    if ENABLE_LIVE_DETECTION:
        live_thread = threading.Thread(target=run_live_detection, daemon=True)
        live_thread.start()
    
    # Start batch detection in separate thread
    if ENABLE_BATCH_DETECTION:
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



    23-10-2025 before toggle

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

# Merchant transaction history (for all detections)
merchant_histories = defaultdict(list)
HISTORY_SIZE = 100  # Keep last 100 transactions per merchant

# Track processed transactions
processed_transactions = set()

# Mode configuration
ENABLE_LIVE_DETECTION = True   # Process from time series (one at a time)
ENABLE_BATCH_DETECTION = True  # Process from batch API
BATCH_SIZE = 50                # Transactions per batch
BATCH_INTERVAL = 30            # Seconds between batch pulls


def sanitize_value(value):
    """
    Sanitize a single value to be JSON-safe
    """
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return 0.0
        return value
    return value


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
        "highest_confidence": highest_confidence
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
        # Try to identify the problematic field
        for key, value in anomaly_record.items():
            try:
                json.dumps(value)
            except:
                print(f"   Problematic field: {key} = {value}")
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
    
    while True:
        if not ENABLE_LIVE_DETECTION:
            time.sleep(5)
            continue
        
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
                        
                        # Process transaction
                        transaction = residual_data['original_transaction']['transaction']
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
    
    while True:
        if not ENABLE_BATCH_DETECTION:
            time.sleep(10)
            continue
        
        try:
            response = requests.get(f"{BATCH_API_URL}?size={BATCH_SIZE}", timeout=10)
            if response.status_code == 200:
                batch_data = response.json()
                transactions = batch_data.get('transactions', [])
                
                print(f"📦 Processing batch of {len(transactions)} transactions...")
                
                batch_anomalies = 0
                for txn in transactions:
                    # Create unique ID
                    txn_id = txn.get('transaction_id', '')
                    timestamp = txn.get('created_at', '')
                    unique_id = f"batch_{timestamp}_{txn_id}"
                    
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
    Main orchestrator - runs both live and batch detection
    """
    import threading
    
    print("=" * 80)
    print("🚀 ANOMALY DETECTION ENGINE STARTING")
    print("=" * 80)
    print(f"Live Detection: {'✅ ENABLED' if ENABLE_LIVE_DETECTION else '❌ DISABLED'}")
    print(f"Batch Detection: {'✅ ENABLED' if ENABLE_BATCH_DETECTION else '❌ DISABLED'}")
    print(f"Detection Modules: 8 active (with Merchant Learning)")
    print("=" * 80)
    
    # Start live detection in main thread
    if ENABLE_LIVE_DETECTION:
        live_thread = threading.Thread(target=run_live_detection, daemon=True)
        live_thread.start()
    
    # Start batch detection in separate thread
    if ENABLE_BATCH_DETECTION:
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




    live / batch update before code 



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
BATCH_INTERVAL = 30            # Seconds between batch pulls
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
        "highest_confidence": highest_confidence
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
        # Check mode periodically
        if time.time() - last_mode_check > MODE_CHECK_INTERVAL:
            fetch_current_mode()
            last_mode_check = time.time()
        
        # Only process if in live mode
        if current_mode != 'live':
            time.sleep(2)
            continue
        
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
                        
                        # Process transaction
                        transaction = residual_data['original_transaction']['transaction']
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
        # Check mode periodically
        if time.time() - last_mode_check > MODE_CHECK_INTERVAL:
            fetch_current_mode()
            last_mode_check = time.time()
        
        # Only process if in batch mode
        if current_mode != 'batch':
            time.sleep(2)
            continue
        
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




    before gork attempt live batch 

    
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
BATCH_INTERVAL = 30            # Seconds between batch pulls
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
        "highest_confidence": highest_confidence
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
        # Check mode periodically
        if time.time() - last_mode_check > MODE_CHECK_INTERVAL:
            fetch_current_mode()
            last_mode_check = time.time()
        
        # Only process if in live mode
        if current_mode != 'live':
            time.sleep(2)
            continue
        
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
                        
                        # Process transaction
                        transaction = residual_data['original_transaction']['transaction']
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
        # Check mode periodically
        if time.time() - last_mode_check > MODE_CHECK_INTERVAL:
            fetch_current_mode()
            last_mode_check = time.time()
        
        # Only process if in batch mode
        if current_mode != 'batch':
            time.sleep(2)
            continue
        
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