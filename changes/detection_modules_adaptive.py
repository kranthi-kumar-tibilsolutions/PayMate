"""
ADAPTIVE Detection Modules - Merchant-Specific Baselines
Each method learns from merchant's OWN history, not industry standards
"""

import statistics
from collections import defaultdict
from datetime import datetime, timedelta
import numpy as np


def parse_timestamp(timestamp_str):
    """Parse various timestamp formats"""
    if isinstance(timestamp_str, datetime):
        return timestamp_str
    
    formats = [
        '%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%dT%H:%M:%S.%f',
        '%d-%m-%Y %H:%M', '%a, %d %b %Y %H:%M:%S GMT', '%Y-%m-%d %H:%M',
        '%d/%m/%Y %H:%M:%S', '%Y/%m/%d %H:%M:%S',
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(timestamp_str, fmt)
        except (ValueError, TypeError):
            continue
    
    try:
        import pandas as pd
        return pd.to_datetime(timestamp_str)
    except:
        print(f"⚠️ Warning: Could not parse timestamp '{timestamp_str}'")
        return datetime.now()


class BaseDetector:
    """Base class with merchant-specific learning"""
    
    def __init__(self):
        self.name = "Base Detector"
        self.risk_level = "Low"
        self.min_history = 5  # Minimum transactions to establish baseline
    
    def detect(self, transaction, history):
        raise NotImplementedError


class HighAmountAnomalyDetector(BaseDetector):
    """
    Method 1: ADAPTIVE High Amount Detection
    Learns each merchant's typical amounts by day-of-week
    """
    
    def __init__(self):
        super().__init__()
        self.name = "High Amount Anomaly"
        self.risk_level = "High"
        self.min_history = 7  # Need 1 week minimum
    
    def detect(self, transaction, history):
        if len(history) < self.min_history:
            return self._no_anomaly("Learning merchant behavior")
        
        current_amount = transaction['transaction_amount']
        current_time = parse_timestamp(transaction['created_at'])
        current_dow = current_time.weekday()
        
        # ADAPTIVE: Group by day-of-week for THIS merchant
        dow_amounts = defaultdict(list)
        for txn in history:
            txn_time = parse_timestamp(txn['created_at'])
            dow_amounts[txn_time.weekday()].append(txn['transaction_amount'])
        
        # Check if we have enough data for this specific day
        if current_dow in dow_amounts and len(dow_amounts[current_dow]) >= 2:
            # Use IQR method (like your original code) instead of Z-score
            day_amounts = sorted(dow_amounts[current_dow])
            q1 = statistics.median(day_amounts[:len(day_amounts)//2])
            q3 = statistics.median(day_amounts[len(day_amounts)//2:])
            iqr = q3 - q1
            
            # Merchant-specific bounds
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            
            # Check if current amount is outside merchant's normal range
            if not (lower_bound <= current_amount <= upper_bound):
                deviation = current_amount - q3 if current_amount > upper_bound else q1 - current_amount
                deviation_pct = (deviation / statistics.median(day_amounts)) * 100 if day_amounts else 0
                
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'Wire Transfer Fraud',
                    'detection_method': 'Merchant-Specific Amount IQR',
                    'risk_level': self.risk_level,
                    'comment': f'Amount {current_amount:,} is {deviation_pct:.0f}% outside merchant\'s normal range [{lower_bound:,.0f} - {upper_bound:,.0f}] for {["Mon","Tue","Wed","Thu","Fri","Sat","Sun"][current_dow]}',
                    'confidence': min(0.99, abs(deviation_pct) / 100),
                    'metrics': {
                        'amount': int(current_amount),
                        'merchant_q1': int(q1),
                        'merchant_q3': int(q3),
                        'merchant_iqr': int(iqr),
                        'lower_bound': int(lower_bound),
                        'upper_bound': int(upper_bound),
                        'deviation_pct': round(deviation_pct, 1)
                    }
                }
        
        return self._no_anomaly("Amount within merchant's normal range")
    
    def _no_anomaly(self, reason):
        return {'is_anomaly': False, 'anomaly_type': None, 'detection_method': self.name, 
                'risk_level': None, 'comment': reason, 'confidence': 0, 'metrics': {}}


class VelocityAnomalyDetector(BaseDetector):
    """
    Method 2: ADAPTIVE Velocity Detection
    Learns each merchant's typical transaction frequency
    """
    
    def __init__(self):
        super().__init__()
        self.name = "Velocity Anomaly"
        self.risk_level = "High"
        self.min_history = 10
        self.time_window_minutes = 60
    
    def detect(self, transaction, history):
        if len(history) < self.min_history:
            return self._no_anomaly("Learning merchant transaction patterns")
        
        current_time = parse_timestamp(transaction['created_at'])
        cutoff_time = current_time - timedelta(minutes=self.time_window_minutes)
        
        # Count current window
        recent_count = sum(1 for txn in history if parse_timestamp(txn['created_at']) >= cutoff_time)
        
        # ADAPTIVE: Calculate merchant's historical velocity
        # Look at all historical 60-minute windows
        velocity_samples = []
        for i in range(len(history) - 1):
            window_start = parse_timestamp(history[i]['created_at'])
            window_end = window_start + timedelta(minutes=self.time_window_minutes)
            window_count = sum(1 for txn in history[i:] 
                             if window_start <= parse_timestamp(txn['created_at']) < window_end)
            velocity_samples.append(window_count)
        
        if len(velocity_samples) >= 3:
            # Use IQR on merchant's velocity samples
            sorted_velocities = sorted(velocity_samples)
            q1 = statistics.median(sorted_velocities[:len(sorted_velocities)//2])
            q3 = statistics.median(sorted_velocities[len(sorted_velocities)//2:])
            iqr = q3 - q1
            
            # Merchant-specific threshold
            upper_bound = q3 + 1.5 * iqr
            merchant_typical = statistics.median(velocity_samples)
            
            if recent_count > upper_bound:
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'Smurfing/Velocity Fraud',
                    'detection_method': 'Merchant-Specific Velocity IQR',
                    'risk_level': self.risk_level,
                    'comment': f'{recent_count} transactions in {self.time_window_minutes} minutes, merchant typically does {merchant_typical:.0f}, threshold: {upper_bound:.0f}',
                    'confidence': min(0.99, (recent_count - upper_bound) / upper_bound),
                    'metrics': {
                        'current_count': recent_count,
                        'merchant_typical': int(merchant_typical),
                        'merchant_threshold': int(upper_bound),
                        'time_window_minutes': self.time_window_minutes
                    }
                }
        
        return self._no_anomaly(f"{recent_count} transactions normal for this merchant")
    
    def _no_anomaly(self, reason):
        return {'is_anomaly': False, 'anomaly_type': None, 'detection_method': self.name,
                'risk_level': None, 'comment': reason, 'confidence': 0, 'metrics': {}}


class DormantAccountDetector(BaseDetector):
    """
    Method 3: ADAPTIVE Dormant Account Detection
    Learns merchant's typical inactivity periods
    """
    
    def __init__(self):
        super().__init__()
        self.name = "Dormant Account Anomaly"
        self.risk_level = "High"
        self.min_history = 5
    
    def detect(self, transaction, history):
        if len(history) < 3:
            return self._no_anomaly("New merchant")
        
        current_time = parse_timestamp(transaction['created_at'])
        current_amount = transaction['transaction_amount']
        
        # Calculate time gaps in merchant's history
        time_gaps = []
        for i in range(len(history) - 1):
            t1 = parse_timestamp(history[i]['created_at'])
            t2 = parse_timestamp(history[i + 1]['created_at'])
            gap_days = (t2 - t1).days
            time_gaps.append(gap_days)
        
        # Current gap
        last_time = parse_timestamp(history[-1]['created_at'])
        current_gap = (current_time - last_time).days
        
        # ADAPTIVE: Calculate merchant's typical gaps
        if len(time_gaps) >= 2:
            sorted_gaps = sorted(time_gaps)
            q3 = statistics.median(sorted_gaps[len(sorted_gaps)//2:])
            typical_gap = statistics.median(time_gaps)
            
            # Amount comparison using IQR
            hist_amounts = [t['transaction_amount'] for t in history]
            sorted_amounts = sorted(hist_amounts)
            q1_amt = statistics.median(sorted_amounts[:len(sorted_amounts)//2])
            q3_amt = statistics.median(sorted_amounts[len(sorted_amounts)//2:])
            iqr_amt = q3_amt - q1_amt
            upper_bound_amt = q3_amt + 1.5 * iqr_amt
            
            # Dormant if: Gap > merchant's Q3 AND Amount > merchant's upper bound
            if current_gap > q3 * 2 and current_amount > upper_bound_amt:
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'Dormant Account Takeover',
                    'detection_method': 'Merchant-Specific Dormancy Pattern',
                    'risk_level': self.risk_level,
                    'comment': f'Inactive for {current_gap} days (merchant typical: {typical_gap:.0f}), amount {current_amount:,} exceeds normal {upper_bound_amt:,.0f}',
                    'confidence': min(0.99, (current_gap / (q3 * 2)) * 0.5 + (current_amount / upper_bound_amt) * 0.5),
                    'metrics': {
                        'days_inactive': current_gap,
                        'merchant_typical_gap': int(typical_gap),
                        'amount': int(current_amount),
                        'merchant_upper_bound': int(upper_bound_amt)
                    }
                }
        
        return self._no_anomaly("Activity pattern normal for merchant")
    
    def _no_anomaly(self, reason):
        return {'is_anomaly': False, 'anomaly_type': None, 'detection_method': self.name,
                'risk_level': None, 'comment': reason, 'confidence': 0, 'metrics': {}}


class RepeatedTransactionDetector(BaseDetector):
    """
    Method 4: ADAPTIVE Repeated Transaction Detection
    Learns if merchant naturally has similar amounts
    """
    
    def __init__(self):
        super().__init__()
        self.name = "Repeated Transaction Anomaly"
        self.risk_level = "High"
        self.min_history = 10
        self.time_window_minutes = 10
    
    def detect(self, transaction, history):
        if len(history) < self.min_history:
            return self._no_anomaly("Learning merchant patterns")
        
        current_time = parse_timestamp(transaction['created_at'])
        current_amount = transaction['transaction_amount']
        cutoff_time = current_time - timedelta(minutes=self.time_window_minutes)
        
        # Count similar amounts in window
        similar_count = 0
        for txn in history:
            txn_time = parse_timestamp(txn['created_at'])
            if txn_time >= cutoff_time:
                diff_pct = abs(txn['transaction_amount'] - current_amount) / current_amount if current_amount > 0 else 0
                if diff_pct <= 0.02:  # 2% similarity
                    similar_count += 1
        
        # ADAPTIVE: Check if merchant typically has duplicates
        # Calculate historical duplicate rate
        historical_windows = []
        for i in range(max(0, len(history) - 50), len(history)):
            window_start = parse_timestamp(history[i]['created_at'])
            window_end = window_start + timedelta(minutes=self.time_window_minutes)
            
            window_txns = [txn for txn in history[i:] 
                          if window_start <= parse_timestamp(txn['created_at']) < window_end]
            
            if len(window_txns) >= 2:
                # Count similar amounts in this historical window
                dup_count = 0
                for j, txn1 in enumerate(window_txns):
                    for txn2 in window_txns[j+1:]:
                        if abs(txn1['transaction_amount'] - txn2['transaction_amount']) / txn1['transaction_amount'] <= 0.02:
                            dup_count += 1
                historical_windows.append(dup_count)
        
        if len(historical_windows) >= 3:
            # Use IQR on merchant's historical duplicate counts
            sorted_dups = sorted(historical_windows)
            q3 = statistics.median(sorted_dups[len(sorted_dups)//2:])
            iqr = q3 - statistics.median(sorted_dups[:len(sorted_dups)//2])
            threshold = q3 + 1.5 * iqr
            
            if similar_count > threshold:
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'Fake/Repeated Transactions',
                    'detection_method': 'Merchant-Specific Duplicate Pattern',
                    'risk_level': self.risk_level,
                    'comment': f'{similar_count} near-identical transactions (merchant typically has {q3:.0f}, threshold: {threshold:.0f})',
                    'confidence': min(0.99, (similar_count - threshold) / (threshold + 1)),
                    'metrics': {
                        'duplicate_count': similar_count,
                        'merchant_typical': int(q3),
                        'merchant_threshold': int(threshold)
                    }
                }
        
        return self._no_anomaly("Duplicate pattern normal for merchant")
    
    def _no_anomaly(self, reason):
        return {'is_anomaly': False, 'anomaly_type': None, 'detection_method': self.name,
                'risk_level': None, 'comment': reason, 'confidence': 0, 'metrics': {}}


class NewRecipientDetector(BaseDetector):
    """
    Method 5: ADAPTIVE New Recipient Detection
    Learns merchant's typical amounts for early transactions
    """
    
    def __init__(self):
        super().__init__()
        self.name = "New Recipient Anomaly"
        self.risk_level = "High"
        self.min_history = 10  # Need mature merchants to compare against
    
    def detect(self, transaction, history):
        # This one is tricky - we need to compare new vs established merchants
        # Use history length as proxy for "newness"
        
        if len(history) > 10:
            # Established merchant, not applicable
            return self._no_anomaly("Established merchant")
        
        # For new merchant (<=10 transactions), check if amount is unusually high
        if len(history) >= 2:
            hist_amounts = [t['transaction_amount'] for t in history]
            sorted_amounts = sorted(hist_amounts)
            q3 = statistics.median(sorted_amounts[len(sorted_amounts)//2:])
            iqr = q3 - statistics.median(sorted_amounts[:len(sorted_amounts)//2])
            upper_bound = q3 + 3 * iqr  # More lenient for new merchants
            
            current_amount = transaction['transaction_amount']
            
            if current_amount > upper_bound:
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'Vendor Impersonation (BEC)',
                    'detection_method': 'New Merchant High Value',
                    'risk_level': self.risk_level,
                    'comment': f'High-value {current_amount:,} for new merchant (only {len(history)} transactions, typical: {q3:,.0f})',
                    'confidence': min(0.99, (current_amount - upper_bound) / upper_bound),
                    'metrics': {
                        'amount': int(current_amount),
                        'transaction_count': len(history),
                        'merchant_typical': int(q3),
                        'threshold': int(upper_bound)
                    }
                }
        
        return self._no_anomaly("New merchant, building baseline")
    
    def _no_anomaly(self, reason):
        return {'is_anomaly': False, 'anomaly_type': None, 'detection_method': self.name,
                'risk_level': None, 'comment': reason, 'confidence': 0, 'metrics': {}}


class ChargebackAbuseDetector(BaseDetector):
    """
    Method 6: ADAPTIVE Chargeback Detection
    Learns merchant's typical chargeback rate
    """
    
    def __init__(self):
        super().__init__()
        self.name = "Chargeback Abuse Anomaly"
        self.risk_level = "Moderate"
        self.min_history = 20
    
    def detect(self, transaction, history):
        if len(history) < self.min_history:
            return self._no_anomaly("Building chargeback baseline")
        
        # Calculate merchant's historical chargeback rates over time
        window_size = 10
        chargeback_rates = []
        
        for i in range(len(history) - window_size):
            window = history[i:i+window_size]
            cb_count = sum(1 for t in window if t.get('dispute_status', '') != '')
            rate = cb_count / len(window)
            chargeback_rates.append(rate)
        
        if len(chargeback_rates) >= 3:
            # Current window
            recent_window = history[-window_size:]
            current_cb_count = sum(1 for t in recent_window if t.get('dispute_status', '') != '')
            current_rate = current_cb_count / len(recent_window)
            
            # ADAPTIVE: Use IQR on merchant's historical rates
            sorted_rates = sorted(chargeback_rates)
            q1 = statistics.median(sorted_rates[:len(sorted_rates)//2])
            q3 = statistics.median(sorted_rates[len(sorted_rates)//2:])
            iqr = q3 - q1
            upper_bound = q3 + 1.5 * iqr
            typical_rate = statistics.median(chargeback_rates)
            
            if current_rate > upper_bound:
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'Chargeback Abuse',
                    'detection_method': 'Merchant-Specific Chargeback Pattern',
                    'risk_level': self.risk_level,
                    'comment': f'Chargeback rate {current_rate*100:.1f}% exceeds merchant\'s typical {typical_rate*100:.1f}% (threshold: {upper_bound*100:.1f}%)',
                    'confidence': min(0.99, (current_rate - upper_bound) / (upper_bound + 0.01)),
                    'metrics': {
                        'current_rate': round(current_rate, 3),
                        'merchant_typical': round(typical_rate, 3),
                        'merchant_threshold': round(upper_bound, 3),
                        'chargeback_count': current_cb_count
                    }
                }
        
        return self._no_anomaly("Chargeback rate normal for merchant")
    
    def _no_anomaly(self, reason):
        return {'is_anomaly': False, 'anomaly_type': None, 'detection_method': self.name,
                'risk_level': None, 'comment': reason, 'confidence': 0, 'metrics': {}}


class DataBreachDetector(BaseDetector):
    """
    Method 7: ADAPTIVE Data Breach Detection
    Combines fraud score with merchant-specific amount patterns
    """
    
    def __init__(self):
        super().__init__()
        self.name = "Data Breach Fraud Anomaly"
        self.risk_level = "Low"
        self.min_history = 10
    
    def detect(self, transaction, history):
        if len(history) < self.min_history:
            return self._no_anomaly("Building fraud baseline")
        
        current_fraud_score = transaction.get('fraud_score', 0)
        current_amount = transaction['transaction_amount']
        
        # ADAPTIVE: Calculate merchant's typical fraud scores
        hist_scores = [t.get('fraud_score', 0) for t in history]
        sorted_scores = sorted(hist_scores)
        q3_score = statistics.median(sorted_scores[len(sorted_scores)//2:])
        iqr_score = q3_score - statistics.median(sorted_scores[:len(sorted_scores)//2])
        score_threshold = q3_score + 1.5 * iqr_score
        
        # Amount check using MAD (robust to outliers)
        hist_amounts = [t['transaction_amount'] for t in history]
        median_amount = statistics.median(hist_amounts)
        mad = statistics.median([abs(x - median_amount) for x in hist_amounts])
        
        if mad > 0:
            modified_z = (current_amount - median_amount) / (mad * 1.4826)
        else:
            modified_z = 0
        
        # JSON-safe
        if not (abs(modified_z) < float('inf')) or modified_z != modified_z:
            modified_z = 0
        
        # Flag if BOTH fraud score AND amount are unusual for THIS merchant
        if current_fraud_score > score_threshold and abs(modified_z) > 3.5:
            return {
                'is_anomaly': True,
                'anomaly_type': 'Data Breach Fraud',
                'detection_method': 'Merchant-Specific Fraud Pattern',
                'risk_level': self.risk_level,
                'comment': f'Fraud score {current_fraud_score} exceeds merchant\'s typical {q3_score:.0f}, amount {current_amount:,} is {abs(modified_z):.1f}σ from median {median_amount:,.0f}',
                'confidence': min(0.99, (current_fraud_score / 100) * 0.5 + (abs(modified_z) / 10) * 0.5),
                'metrics': {
                    'fraud_score': int(current_fraud_score),
                    'merchant_typical_score': int(q3_score),
                    'merchant_score_threshold': int(score_threshold),
                    'modified_z': round(float(modified_z), 2)
                }
            }
        
        return self._no_anomaly("Fraud score and amount normal for merchant")
    
    def _no_anomaly(self, reason):
        return {'is_anomaly': False, 'anomaly_type': None, 'detection_method': self.name,
                'risk_level': None, 'comment': reason, 'confidence': 0, 'metrics': {}}


class HighFeeAnomalyDetector(BaseDetector):
    """
    Method 8: ADAPTIVE Fee Detection
    Learns merchant's typical fee patterns
    """
    
    def __init__(self):
        super().__init__()
        self.name = "High Fee Anomaly"
        self.risk_level = "Low"
        self.min_history = 10
    
    def detect(self, transaction, history):
        if len(history) < self.min_history:
            return self._no_anomaly("Learning merchant fee patterns")
        
        current_amount = transaction['transaction_amount']
        current_fees = transaction.get('fees', 0)
        current_fee_pct = (current_fees / current_amount * 100) if current_amount > 0 else 0
        
        # ADAPTIVE: Calculate merchant's historical fee percentages
        hist_fee_pcts = []
        for t in history:
            amt = t['transaction_amount']
            fee = t.get('fees', 0)
            if amt > 0:
                hist_fee_pcts.append((fee / amt) * 100)
        
        if len(hist_fee_pcts) >= 5:
            # Use IQR on merchant's fee percentages
            sorted_fees = sorted(hist_fee_pcts)
            q1 = statistics.median(sorted_fees[:len(sorted_fees)//2])
            q3 = statistics.median(sorted_fees[len(sorted_fees)//2:])
            iqr = q3 - q1
            lower_bound = q1 - 1.5 * iqr
            upper_bound = q3 + 1.5 * iqr
            typical_fee = statistics.median(hist_fee_pcts)
            
            if not (lower_bound <= current_fee_pct <= upper_bound):
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'ACH/Fee Fraud',
                    'detection_method': 'Merchant-Specific Fee Pattern',
                    'risk_level': self.risk_level,
                    'comment': f'Fee {current_fee_pct:.2f}% ({current_fees:,}) outside merchant\'s normal range [{lower_bound:.2f}% - {upper_bound:.2f}%], typical: {typical_fee:.2f}%',
                    'confidence': min(0.99, abs(current_fee_pct - typical_fee) / (typical_fee + 0.1)),
                    'metrics': {
                        'current_fee_pct': round(float(current_fee_pct), 2),
                        'merchant_typical_fee': round(float(typical_fee), 2),
                        'lower_bound': round(float(lower_bound), 2),
                        'upper_bound': round(float(upper_bound), 2)
                    }
                }
        
        return self._no_anomaly("Fee pattern normal for merchant")
    
    def _no_anomaly(self, reason):
        return {'is_anomaly': False, 'anomaly_type': None, 'detection_method': self.name,
                'risk_level': None, 'comment': reason, 'confidence': 0, 'metrics': {}}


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
    Run all ADAPTIVE detection modules on a transaction
    Each detector learns from merchant's OWN history
    """
    detected_anomalies = []
    
    for detector in ALL_DETECTORS:
        try:
            result = detector.detect(transaction, history)
            if result['is_anomaly']:
                detected_anomalies.append(result)
        except Exception as e:
            print(f"⚠️ Error in {detector.name}: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    return detected_anomalies