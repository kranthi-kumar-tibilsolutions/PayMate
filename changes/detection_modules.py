"""
Detection Modules for Anomaly Detection System
Each module implements a specific statistical detection method
"""

import statistics
from collections import defaultdict
from datetime import datetime, timedelta
import numpy as np


# ============================================================================
# FIXED DATETIME PARSER - Handles all timestamp formats
# ============================================================================
def parse_timestamp(timestamp_str):
    """
    Parse various timestamp formats from Airwallex data
    Handles: ISO format, GMT format, simple date-time, etc.
    """
    if isinstance(timestamp_str, datetime):
        return timestamp_str
    
    # List of all possible formats in your data
    formats = [
        '%Y-%m-%d %H:%M:%S',           # 2025-07-01 09:18:48
        '%Y-%m-%dT%H:%M:%S',           # 2025-07-01T09:18:48
        '%Y-%m-%dT%H:%M:%S.%f',        # 2025-07-01T09:18:48.123456
        '%d-%m-%Y %H:%M',              # 01-07-2025 09:18
        '%a, %d %b %Y %H:%M:%S GMT',   # Tue, 01 Jul 2025 00:10:02 GMT
        '%Y-%m-%d %H:%M',              # 2025-07-01 09:18
        '%d/%m/%Y %H:%M:%S',           # 01/07/2025 09:18:48
        '%Y/%m/%d %H:%M:%S',           # 2025/07/01 09:18:48
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(timestamp_str, fmt)
        except (ValueError, TypeError):
            continue
    
    # Fallback to pandas parser
    try:
        import pandas as pd
        return pd.to_datetime(timestamp_str)
    except:
        print(f"⚠️ Warning: Could not parse timestamp '{timestamp_str}', using current time")
        return datetime.now()


class BaseDetector:
    """Base class for all detectors"""
    
    def __init__(self):
        self.name = "Base Detector"
        self.risk_level = "Low"
        self.requires_history = 5  # Minimum transactions needed
    
    def detect(self, transaction, history):
        """
        Args:
            transaction: Current transaction dict
            history: List of historical transactions for this merchant
        Returns:
            dict: Detection result with is_anomaly, comment, etc.
        """
        raise NotImplementedError


class HighAmountAnomalyDetector(BaseDetector):
    """
    Detection Method 1: Wire Transfer / High Amount Fraud
    Uses time-based pattern analysis with day-of-week seasonality
    """
    
    def __init__(self):
        super().__init__()
        self.name = "High Amount Anomaly"
        self.risk_level = "High"
        self.requires_history = 7
    
    def detect(self, transaction, history):
        if len(history) < self.requires_history:
            return self._no_anomaly("Insufficient history")
        
        current_amount = transaction['transaction_amount']
        current_time = parse_timestamp(transaction['created_at'])
        current_dow = current_time.weekday()  # 0=Monday, 6=Sunday
        current_hour = current_time.hour
        
        # Calculate day-of-week pattern
        dow_amounts = defaultdict(list)
        for txn in history:
            txn_time = parse_timestamp(txn['created_at'])
            dow_amounts[txn_time.weekday()].append(txn['transaction_amount'])
        
        # Get expected amount for this day of week
        if current_dow in dow_amounts and len(dow_amounts[current_dow]) >= 2:
            expected_median = statistics.median(dow_amounts[current_dow])
            expected_std = statistics.stdev(dow_amounts[current_dow]) if len(dow_amounts[current_dow]) > 1 else expected_median * 0.3
            
            # Calculate Z-score with safety check
            if expected_std > 0:
                z_score = (current_amount - expected_median) / expected_std
            else:
                z_score = 0
            
            # JSON-safe: Check for inf/nan
            if not (abs(z_score) < float('inf')) or z_score != z_score:  # Check inf and nan
                z_score = 0
            
            if abs(z_score) > 3:  # 3 standard deviations
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'Wire Transfer Fraud',
                    'detection_method': 'Time-Based Amount Analysis',
                    'risk_level': self.risk_level,
                    'comment': f'Amount {current_amount:,} is {abs(z_score):.1f}σ from expected {expected_median:,} for {["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][current_dow]} at {current_hour}:00',
                    'confidence': min(0.99, abs(z_score) / 10),
                    'metrics': {
                        'z_score': round(float(z_score), 2),
                        'expected': int(expected_median),
                        'actual': int(current_amount)
                    }
                }
        
        return self._no_anomaly("Amount within normal range")
    
    def _no_anomaly(self, reason):
        return {
            'is_anomaly': False,
            'anomaly_type': None,
            'detection_method': self.name,
            'risk_level': None,
            'comment': reason,
            'confidence': 0,
            'metrics': {}
        }


class VelocityAnomalyDetector(BaseDetector):
    """
    Detection Method 2: Smurfing / Velocity Fraud
    Detects rapid-fire transactions (>10 per hour)
    """
    
    def __init__(self):
        super().__init__()
        self.name = "Velocity Anomaly"
        self.risk_level = "High"
        self.requires_history = 3
        self.time_window_minutes = 60
        self.threshold = 10
    
    def detect(self, transaction, history):
        current_time = parse_timestamp(transaction['created_at'])
        
        # Count transactions in last hour
        recent_count = 0
        recent_amount = 0
        cutoff_time = current_time - timedelta(minutes=self.time_window_minutes)
        
        for txn in history:
            txn_time = parse_timestamp(txn['created_at'])
            if txn_time >= cutoff_time:
                recent_count += 1
                recent_amount += txn['transaction_amount']
        
        if recent_count >= self.threshold:
            avg_amount = recent_amount / recent_count if recent_count > 0 else 0
            return {
                'is_anomaly': True,
                'anomaly_type': 'Smurfing/Velocity Fraud',
                'detection_method': 'Transaction Velocity Analysis',
                'risk_level': self.risk_level,
                'comment': f'{recent_count} transactions in {self.time_window_minutes} minutes (threshold: {self.threshold}), total: {recent_amount:,}, avg: {avg_amount:,.0f}',
                'confidence': min(0.99, recent_count / (self.threshold * 2)),
                'metrics': {
                    'transaction_count': recent_count,
                    'time_window_minutes': self.time_window_minutes,
                    'total_amount': int(recent_amount),
                    'avg_amount': int(avg_amount)
                }
            }
        
        return self._no_anomaly(f"Only {recent_count} transactions in last hour")
    
    def _no_anomaly(self, reason):
        return {
            'is_anomaly': False,
            'anomaly_type': None,
            'detection_method': self.name,
            'risk_level': None,
            'comment': reason,
            'confidence': 0,
            'metrics': {}
        }


class DormantAccountDetector(BaseDetector):
    """
    Detection Method 3: Dormant Account Takeover (Bust-Out Fraud)
    Detects large transactions after long inactivity
    """
    
    def __init__(self):
        super().__init__()
        self.name = "Dormant Account Anomaly"
        self.risk_level = "High"
        self.requires_history = 2
        self.dormant_threshold_days = 30
    
    def detect(self, transaction, history):
        if len(history) < 2:
            return self._no_anomaly("New account")
        
        current_time = parse_timestamp(transaction['created_at'])
        current_amount = transaction['transaction_amount']
        
        # Get last transaction time
        last_txn = history[-1]
        last_time = parse_timestamp(last_txn['created_at'])
        days_inactive = (current_time - last_time).days
        
        # Get historical average
        hist_amounts = [t['transaction_amount'] for t in history]
        avg_amount = statistics.mean(hist_amounts)
        max_amount = max(hist_amounts)
        
        # Check if dormant + high amount
        if days_inactive >= self.dormant_threshold_days and current_amount > avg_amount * 5:
            return {
                'is_anomaly': True,
                'anomaly_type': 'Dormant Account Takeover',
                'detection_method': 'Inactivity + Amount Spike',
                'risk_level': self.risk_level,
                'comment': f'Account inactive for {days_inactive} days, then transaction of {current_amount:,} (5x avg of {avg_amount:,.0f})',
                'confidence': min(0.99, (days_inactive / 100) + (current_amount / (avg_amount * 10))),
                'metrics': {
                    'days_inactive': days_inactive,
                    'current_amount': int(current_amount),
                    'historical_avg': int(avg_amount),
                    'spike_multiplier': round(current_amount / avg_amount, 1)
                }
            }
        
        return self._no_anomaly(f"Active account ({days_inactive} days since last)")
    
    def _no_anomaly(self, reason):
        return {
            'is_anomaly': False,
            'anomaly_type': None,
            'detection_method': self.name,
            'risk_level': None,
            'comment': reason,
            'confidence': 0,
            'metrics': {}
        }


class RepeatedTransactionDetector(BaseDetector):
    """
    Detection Method 4: Fake/Repeated/Manipulated Transactions
    Detects duplicate or near-duplicate amounts in short time
    """
    
    def __init__(self):
        super().__init__()
        self.name = "Repeated Transaction Anomaly"
        self.risk_level = "High"
        self.requires_history = 3
        self.time_window_minutes = 10
        self.similarity_threshold = 0.02  # 2% difference
    
    def detect(self, transaction, history):
        current_time = parse_timestamp(transaction['created_at'])
        current_amount = transaction['transaction_amount']
        
        # Look for similar amounts in recent window
        cutoff_time = current_time - timedelta(minutes=self.time_window_minutes)
        similar_count = 0
        similar_txns = []
        
        for txn in history:
            txn_time = parse_timestamp(txn['created_at'])
            if txn_time >= cutoff_time:
                txn_amount = txn['transaction_amount']
                diff_pct = abs(txn_amount - current_amount) / current_amount if current_amount > 0 else 0
                
                if diff_pct <= self.similarity_threshold:
                    similar_count += 1
                    similar_txns.append(txn)
        
        if similar_count >= 3:  # 3+ identical amounts
            return {
                'is_anomaly': True,
                'anomaly_type': 'Fake/Repeated Transactions',
                'detection_method': 'Duplicate Amount Detection',
                'risk_level': self.risk_level,
                'comment': f'{similar_count} near-identical transactions of ~{current_amount:,} in {self.time_window_minutes} minutes',
                'confidence': min(0.99, similar_count / 10),
                'metrics': {
                    'duplicate_count': similar_count,
                    'amount': int(current_amount),
                    'time_window_minutes': self.time_window_minutes
                }
            }
        
        return self._no_anomaly("No repeated patterns detected")
    
    def _no_anomaly(self, reason):
        return {
            'is_anomaly': False,
            'anomaly_type': None,
            'detection_method': self.name,
            'risk_level': None,
            'comment': reason,
            'confidence': 0,
            'metrics': {}
        }


class NewRecipientDetector(BaseDetector):
    """
    Detection Method 5: Vendor Impersonation (BEC)
    Detects high-value payments to merchants not seen before
    """
    
    def __init__(self):
        super().__init__()
        self.name = "New Recipient Anomaly"
        self.risk_level = "High"
        self.requires_history = 5
        self.high_value_threshold = 100000
    
    def detect(self, transaction, history):
        # Note: In real scenario, we'd check if connected_account_id is new
        # For simulation, we check if this merchant has low transaction count
        
        if len(history) <= 3 and transaction['transaction_amount'] >= self.high_value_threshold:
            return {
                'is_anomaly': True,
                'anomaly_type': 'Vendor Impersonation (BEC)',
                'detection_method': 'New Recipient High Value',
                'risk_level': self.risk_level,
                'comment': f'High-value payment of {transaction["transaction_amount"]:,} to merchant with only {len(history)} prior transactions',
                'confidence': min(0.99, transaction['transaction_amount'] / (self.high_value_threshold * 2)),
                'metrics': {
                    'transaction_amount': int(transaction['transaction_amount']),
                    'merchant_history_count': len(history),
                    'threshold': self.high_value_threshold
                }
            }
        
        return self._no_anomaly("Established merchant relationship")
    
    def _no_anomaly(self, reason):
        return {
            'is_anomaly': False,
            'anomaly_type': None,
            'detection_method': self.name,
            'risk_level': None,
            'comment': reason,
            'confidence': 0,
            'metrics': {}
        }


class ChargebackAbuseDetector(BaseDetector):
    """
    Detection Method 6: Friendly Fraud / Chargeback Abuse
    Detects high chargeback rates
    """
    
    def __init__(self):
        super().__init__()
        self.name = "Chargeback Abuse Anomaly"
        self.risk_level = "Moderate"
        self.requires_history = 10
        self.chargeback_threshold = 0.05  # 5% chargeback rate
    
    def detect(self, transaction, history):
        if len(history) < self.requires_history:
            return self._no_anomaly("Insufficient history")
        
        # Count chargebacks in recent history
        total_txns = len(history)
        chargeback_count = sum(1 for t in history if t.get('dispute_status', '') != '')
        
        chargeback_rate = chargeback_count / total_txns if total_txns > 0 else 0
        
        if chargeback_rate >= self.chargeback_threshold:
            return {
                'is_anomaly': True,
                'anomaly_type': 'Chargeback Abuse',
                'detection_method': 'Chargeback Rate Analysis',
                'risk_level': self.risk_level,
                'comment': f'Chargeback rate of {chargeback_rate*100:.1f}% ({chargeback_count}/{total_txns}) exceeds {self.chargeback_threshold*100}% threshold',
                'confidence': min(0.99, chargeback_rate / 0.2),
                'metrics': {
                    'chargeback_count': chargeback_count,
                    'total_transactions': total_txns,
                    'chargeback_rate': round(chargeback_rate, 3)
                }
            }
        
        return self._no_anomaly(f"Chargeback rate {chargeback_rate*100:.1f}% is acceptable")
    
    def _no_anomaly(self, reason):
        return {
            'is_anomaly': False,
            'anomaly_type': None,
            'detection_method': self.name,
            'risk_level': None,
            'comment': reason,
            'confidence': 0,
            'metrics': {}
        }


class DataBreachDetector(BaseDetector):
    """
    Detection Method 7: Data Breach Induced Fraud
    Uses fraud score and amount patterns
    """
    
    def __init__(self):
        super().__init__()
        self.name = "Data Breach Fraud Anomaly"
        self.risk_level = "Low"
        self.requires_history = 5
        self.fraud_score_threshold = 70
    
    def detect(self, transaction, history):
        current_fraud_score = transaction.get('fraud_score', 0)
        current_amount = transaction['transaction_amount']
        
        if len(history) >= self.requires_history:
            # Calculate median amount (robust to outliers)
            hist_amounts = [t['transaction_amount'] for t in history]
            median_amount = statistics.median(hist_amounts)
            
            # Modified Z-score using MAD (Median Absolute Deviation)
            mad = statistics.median([abs(x - median_amount) for x in hist_amounts])
            
            # Calculate modified Z with safety
            if mad > 0:
                modified_z = (current_amount - median_amount) / (mad * 1.4826)
            else:
                modified_z = 0
            
            # JSON-safe: Check for inf/nan
            if not (abs(modified_z) < float('inf')) or modified_z != modified_z:
                modified_z = 0
            
            if current_fraud_score >= self.fraud_score_threshold and abs(modified_z) > 3.5:
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'Data Breach Fraud',
                    'detection_method': 'Fraud Score + Modified Z-Score',
                    'risk_level': self.risk_level,
                    'comment': f'High fraud score ({current_fraud_score}) with unusual amount {current_amount:,} (modified Z={modified_z:.1f})',
                    'confidence': min(0.99, (current_fraud_score / 100) * 0.7 + (abs(modified_z) / 10) * 0.3),
                    'metrics': {
                        'fraud_score': int(current_fraud_score),
                        'modified_z_score': round(float(modified_z), 2),
                        'median_amount': int(median_amount)
                    }
                }
        
        return self._no_anomaly(f"Fraud score {current_fraud_score} is acceptable")
    
    def _no_anomaly(self, reason):
        return {
            'is_anomaly': False,
            'anomaly_type': None,
            'detection_method': self.name,
            'risk_level': None,
            'comment': reason,
            'confidence': 0,
            'metrics': {}
        }


class HighFeeAnomalyDetector(BaseDetector):
    """
    Detection Method 8: ACH Fraud / High Fee Anomaly
    Detects unusual fee patterns or net amount discrepancies
    """
    
    def __init__(self):
        super().__init__()
        self.name = "High Fee Anomaly"
        self.risk_level = "Low"
        self.requires_history = 5
    
    def detect(self, transaction, history):
        if len(history) < self.requires_history:
            return self._no_anomaly("Insufficient history")
        
        current_amount = transaction['transaction_amount']
        current_fees = transaction.get('fees', 0)
        current_fee_pct = (current_fees / current_amount * 100) if current_amount > 0 else 0
        
        # Calculate historical fee percentages
        hist_fee_pcts = []
        for t in history:
            amt = t['transaction_amount']
            fee = t.get('fees', 0)
            if amt > 0:
                hist_fee_pcts.append((fee / amt) * 100)
        
        if len(hist_fee_pcts) >= 3:
            avg_fee_pct = statistics.mean(hist_fee_pcts)
            std_fee_pct = statistics.stdev(hist_fee_pcts) if len(hist_fee_pcts) > 1 else avg_fee_pct * 0.3
            
            # Calculate Z-score with safety
            if std_fee_pct > 0:
                z_score = (current_fee_pct - avg_fee_pct) / std_fee_pct
            else:
                z_score = 0
            
            # JSON-safe: Check for inf/nan
            if not (abs(z_score) < float('inf')) or z_score != z_score:
                z_score = 0
            
            if abs(z_score) > 3:
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'ACH/Fee Fraud',
                    'detection_method': 'Fee Pattern Analysis',
                    'risk_level': self.risk_level,
                    'comment': f'Fee of {current_fee_pct:.2f}% ({current_fees:,}) is {abs(z_score):.1f}σ from expected {avg_fee_pct:.2f}%',
                    'confidence': min(0.99, abs(z_score) / 10),
                    'metrics': {
                        'current_fee_pct': round(float(current_fee_pct), 2),
                        'expected_fee_pct': round(float(avg_fee_pct), 2),
                        'z_score': round(float(z_score), 2),
                        'fee_amount': int(current_fees)
                    }
                }
        
        return self._no_anomaly("Fee pattern is normal")
    
    def _no_anomaly(self, reason):
        return {
            'is_anomaly': False,
            'anomaly_type': None,
            'detection_method': self.name,
            'risk_level': None,
            'comment': reason,
            'confidence': 0,
            'metrics': {}
        }


# Detector Registry
ALL_DETECTORS = [
    HighAmountAnomalyDetector(),
    VelocityAnomalyDetector(),
    DormantAccountDetector(),
    RepeatedTransactionDetector(),
    NewRecipientDetector(),
    ChargebackAbuseDetector(),
    DataBreachDetector(),
    HighFeeAnomalyDetector()
]


def run_all_detections(transaction, history):
    """
    Run all detection modules on a transaction
    Returns list of all detected anomalies
    """
    detected_anomalies = []
    
    for detector in ALL_DETECTORS:
        try:
            result = detector.detect(transaction, history)
            if result['is_anomaly']:
                detected_anomalies.append(result)
        except Exception as e:
            print(f"⚠️ Error in {detector.name}: {e}")
            continue
    
    return detected_anomalies