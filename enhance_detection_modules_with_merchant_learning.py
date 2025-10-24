"""
Enhanced Detection Modules with Merchant Behavior Learning
Each detector now learns merchant patterns before applying detection logic
"""

import statistics
from collections import defaultdict
from datetime import datetime, timedelta
import numpy as np
import json


def safe_float(value, default=0.0):
    """Convert value to JSON-safe float (no inf/nan)"""
    try:
        if value is None:
            return default
        if not np.isfinite(value):
            return default
        result = float(value)
        if not np.isfinite(result):
            return default
        return result
    except (ValueError, TypeError, OverflowError):
        return default


def safe_int(value, default=0):
    """Convert value to JSON-safe int"""
    try:
        if value is None:
            return default
        if not np.isfinite(value):
            return default
        result = int(value)
        return result
    except (ValueError, TypeError, OverflowError):
        return default


def sanitize_dict(data):
    """
    Recursively sanitize a dictionary to ensure all values are JSON-safe
    Converts inf/nan to safe values
    """
    if isinstance(data, dict):
        return {k: sanitize_dict(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [sanitize_dict(item) for item in data]
    elif isinstance(data, float):
        if not np.isfinite(data):
            return 0.0
        return data
    elif isinstance(data, (int, str, bool, type(None))):
        return data
    else:
        try:
            return float(data) if np.isfinite(float(data)) else 0.0
        except:
            return str(data)


# ============================================================================
# MERCHANT BEHAVIOR PROFILE
# ============================================================================
class MerchantProfile:
    """
    Stores learned behavior patterns for a merchant
    Builds a statistical profile from historical transactions
    """
    
    def __init__(self, merchant_id):
        self.merchant_id = merchant_id
        self.transaction_count = 0
        self.learned = False
        
        # Amount patterns
        self.amount_mean = 0
        self.amount_median = 0
        self.amount_std = 0
        self.amount_min = 0
        self.amount_max = 0
        self.amount_percentiles = {}  # 25th, 75th, 95th
        
        # Time patterns
        self.typical_hours = []  # Hours when merchant is active
        self.typical_days = []   # Days of week
        self.avg_frequency = 0   # Avg transactions per day
        
        # Fee patterns
        self.fee_mean = 0
        self.fee_std = 0
        
        # Velocity patterns
        self.max_hourly_count = 0
        self.avg_hourly_count = 0
        
        # Day-of-week patterns
        self.dow_amounts = {}  # {0: [amounts], 1: [amounts], ...}
        
        # Last activity
        self.last_transaction_date = None
        self.first_transaction_date = None
    
    def learn(self, history):
        """
        Learn merchant behavior from historical transactions
        Minimum 5 transactions recommended
        """
        if len(history) < 3:
            self.learned = False
            return False
        
        self.transaction_count = len(history)
        amounts = []
        timestamps = []
        fees = []
        hourly_counts = defaultdict(int)
        daily_counts = defaultdict(int)
        dow_amounts = defaultdict(list)
        
        for txn in history:
            # Amount
            amounts.append(txn['transaction_amount'])
            
            # Timestamp
            ts = parse_timestamp(txn['created_at'])
            timestamps.append(ts)
            
            # Fees
            fees.append(txn.get('fees', 0))
            
            # Hour/Day tracking
            hour_key = ts.strftime('%Y-%m-%d %H')
            hourly_counts[hour_key] += 1
            
            day_key = ts.strftime('%Y-%m-%d')
            daily_counts[day_key] += 1
            
            # Day of week
            dow_amounts[ts.weekday()].append(txn['transaction_amount'])
        
        # Learn amount patterns
        self.amount_mean = statistics.mean(amounts)
        self.amount_median = statistics.median(amounts)
        self.amount_std = statistics.stdev(amounts) if len(amounts) > 1 else self.amount_mean * 0.3
        self.amount_min = min(amounts)
        self.amount_max = max(amounts)
        
        # Safety: Ensure no inf/nan values
        if not np.isfinite(self.amount_std):
            self.amount_std = self.amount_mean * 0.3
        if not np.isfinite(self.amount_mean):
            self.amount_mean = statistics.median(amounts)
        
        # Percentiles
        sorted_amounts = sorted(amounts)
        self.amount_percentiles = {
            25: sorted_amounts[len(sorted_amounts) // 4],
            75: sorted_amounts[3 * len(sorted_amounts) // 4],
            95: sorted_amounts[int(len(sorted_amounts) * 0.95)] if len(sorted_amounts) > 1 else self.amount_max
        }
        
        # Learn time patterns
        hours = [ts.hour for ts in timestamps]
        self.typical_hours = list(set(hours))
        
        days = [ts.weekday() for ts in timestamps]
        self.typical_days = list(set(days))
        
        # Learn frequency
        if timestamps:
            self.first_transaction_date = min(timestamps)
            self.last_transaction_date = max(timestamps)
            date_range = (self.last_transaction_date - self.first_transaction_date).days + 1
            self.avg_frequency = len(history) / date_range if date_range > 0 else 1
        
        # Learn fee patterns
        if fees and any(f > 0 for f in fees):
            valid_fees = [f for f in fees if f > 0]
            if valid_fees:
                self.fee_mean = statistics.mean(valid_fees)
                self.fee_std = statistics.stdev(valid_fees) if len(valid_fees) > 1 else self.fee_mean * 0.3
                
                # Safety: Ensure no inf/nan
                if not np.isfinite(self.fee_mean):
                    self.fee_mean = 0
                if not np.isfinite(self.fee_std):
                    self.fee_std = 0
        
        # Learn velocity
        if hourly_counts:
            self.max_hourly_count = max(hourly_counts.values())
            self.avg_hourly_count = statistics.mean(hourly_counts.values())
        
        # Store day-of-week patterns
        self.dow_amounts = {dow: list(amts) for dow, amts in dow_amounts.items()}
        
        self.learned = True
        return True
    
    def is_amount_anomalous(self, amount, threshold=3):
        """Check if amount is anomalous based on learned pattern"""
        if not self.learned or self.amount_std == 0:
            return False, 0
        
        z_score = (amount - self.amount_mean) / self.amount_std
        
        # JSON-safe: Check for inf/nan
        if not np.isfinite(z_score):
            z_score = 0
        
        is_anomalous = abs(z_score) > threshold
        return is_anomalous, float(z_score)
    
    def is_amount_extreme(self, amount):
        """Check if amount exceeds 95th percentile significantly"""
        if not self.learned:
            return False
        
        p95 = self.amount_percentiles.get(95, self.amount_max)
        return amount > p95 * 2  # More than 2x the 95th percentile
    
    def is_unusual_time(self, timestamp):
        """Check if timestamp is outside typical operating hours/days"""
        if not self.learned:
            return False
        
        ts = parse_timestamp(timestamp)
        hour = ts.hour
        day = ts.weekday()
        
        # Check if outside typical hours (with 2-hour tolerance)
        hour_match = any(abs(hour - h) <= 2 for h in self.typical_hours)
        day_match = day in self.typical_days
        
        return not (hour_match and day_match)
    
    def is_dormant_reactivation(self, current_timestamp, dormant_days=30):
        """Check if account was dormant and now reactivated"""
        if not self.learned or not self.last_transaction_date:
            return False, 0
        
        current_ts = parse_timestamp(current_timestamp)
        days_since_last = (current_ts - self.last_transaction_date).days
        
        return days_since_last > dormant_days, days_since_last
    
    def get_expected_amount_for_dow(self, dow):
        """Get expected amount statistics for specific day of week"""
        if not self.learned or dow not in self.dow_amounts:
            return None, None
        
        amounts = self.dow_amounts[dow]
        if len(amounts) < 2:
            return None, None
        
        median_val = statistics.median(amounts)
        std_val = statistics.stdev(amounts)
        
        # Ensure finite values
        if not np.isfinite(median_val):
            return None, None
        if not np.isfinite(std_val):
            std_val = median_val * 0.3
            
        return median_val, std_val
    
    def to_dict(self):
        """Convert profile to dictionary for storage/debugging"""
        return {
            'merchant_id': self.merchant_id,
            'transaction_count': self.transaction_count,
            'learned': self.learned,
            'amount_stats': {
                'mean': safe_float(self.amount_mean),
                'median': safe_float(self.amount_median),
                'std': safe_float(self.amount_std),
                'min': safe_float(self.amount_min),
                'max': safe_float(self.amount_max),
                'percentiles': {k: safe_float(v) for k, v in self.amount_percentiles.items()}
            },
            'time_patterns': {
                'typical_hours': self.typical_hours,
                'typical_days': self.typical_days,
                'avg_frequency': safe_float(self.avg_frequency)
            },
            'fee_stats': {
                'mean': safe_float(self.fee_mean),
                'std': safe_float(self.fee_std)
            },
            'velocity': {
                'max_hourly': safe_int(self.max_hourly_count),
                'avg_hourly': safe_float(self.avg_hourly_count)
            }
        }


# ============================================================================
# FIXED DATETIME PARSER
# ============================================================================
def parse_timestamp(timestamp_str):
    """Parse various timestamp formats from Airwallex data"""
    if isinstance(timestamp_str, datetime):
        return timestamp_str
    
    formats = [
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%dT%H:%M:%S.%f',
        '%d-%m-%Y %H:%M',
        '%a, %d %b %Y %H:%M:%S GMT',
        '%Y-%m-%d %H:%M',
        '%d/%m/%Y %H:%M:%S',
        '%Y/%m/%d %H:%M:%S',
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


# ============================================================================
# ENHANCED BASE DETECTOR
# ============================================================================
class BaseDetector:
    """Base class for all detectors with merchant learning"""
    
    def __init__(self):
        self.name = "Base Detector"
        self.risk_level = "Low"
        self.requires_history = 5
        self.use_merchant_profile = True
    
    def detect(self, transaction, history, merchant_profile=None):
        """
        Args:
            transaction: Current transaction dict
            history: List of historical transactions
            merchant_profile: Learned MerchantProfile object (optional)
        """
        raise NotImplementedError
    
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


# ============================================================================
# ENHANCED DETECTORS WITH MERCHANT LEARNING
# ============================================================================

class HighAmountAnomalyDetector(BaseDetector):
    """Enhanced with merchant-specific amount learning"""
    
    def __init__(self):
        super().__init__()
        self.name = "High Amount Anomaly"
        self.risk_level = "High"
        self.requires_history = 7
    
    def detect(self, transaction, history, merchant_profile=None):
        if len(history) < self.requires_history:
            return self._no_anomaly("Insufficient history")
        
        current_amount = transaction['transaction_amount']
        current_time = parse_timestamp(transaction['created_at'])
        current_dow = current_time.weekday()
        
        # USE MERCHANT PROFILE if available
        if merchant_profile and merchant_profile.learned:
            # Check if amount is anomalous based on merchant's learned pattern
            is_anomalous, z_score = merchant_profile.is_amount_anomalous(current_amount, threshold=3)
            
            # Additional safety check
            if not np.isfinite(z_score):
                z_score = 0
                is_anomalous = False
            
            if is_anomalous:
                # Also check day-of-week pattern
                expected_median, expected_std = merchant_profile.get_expected_amount_for_dow(current_dow)
                
                dow_comment = ""
                if expected_median and expected_std and np.isfinite(expected_median) and np.isfinite(expected_std):
                    dow_comment = f" (Expected ~{expected_median:,.0f} for {['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][current_dow]})"
                
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'Wire Transfer Fraud',
                    'detection_method': 'Merchant-Learned Amount Analysis',
                    'risk_level': self.risk_level,
                    'comment': f'Amount {current_amount:,} is {abs(z_score):.1f}σ from merchant average {merchant_profile.amount_mean:,.0f}{dow_comment}',
                    'confidence': safe_float(min(0.99, abs(z_score) / 10)),
                    'metrics': {
                        'z_score': safe_float(z_score, 0),
                        'merchant_avg': safe_int(merchant_profile.amount_mean),
                        'merchant_std': safe_int(merchant_profile.amount_std),
                        'actual': safe_int(current_amount),
                        'learned_from': merchant_profile.transaction_count
                    }
                }
        
        # FALLBACK to original hardcoded logic
        dow_amounts = defaultdict(list)
        for txn in history:
            txn_time = parse_timestamp(txn['created_at'])
            dow_amounts[txn_time.weekday()].append(txn['transaction_amount'])
        
        if current_dow in dow_amounts and len(dow_amounts[current_dow]) >= 2:
            expected_median = statistics.median(dow_amounts[current_dow])
            expected_std = statistics.stdev(dow_amounts[current_dow]) if len(dow_amounts[current_dow]) > 1 else expected_median * 0.3
            
            if expected_std > 0 and np.isfinite(expected_std) and np.isfinite(expected_median):
                z_score = (current_amount - expected_median) / expected_std
                
                if np.isfinite(z_score) and abs(z_score) > 3:
                    return {
                        'is_anomaly': True,
                        'anomaly_type': 'Wire Transfer Fraud',
                        'detection_method': 'Time-Based Amount Analysis (Hardcoded)',
                        'risk_level': self.risk_level,
                        'comment': f'Amount {current_amount:,} is {abs(z_score):.1f}σ from expected {expected_median:,}',
                        'confidence': safe_float(min(0.99, abs(z_score) / 10)),
                        'metrics': {
                            'z_score': safe_float(z_score, 0),
                            'expected': safe_int(expected_median),
                            'actual': safe_int(current_amount)
                        }
                    }
        
        return self._no_anomaly("Amount within normal range")


class VelocityAnomalyDetector(BaseDetector):
    """Enhanced with merchant-specific velocity learning"""
    
    def __init__(self):
        super().__init__()
        self.name = "Velocity Anomaly"
        self.risk_level = "High"
        self.requires_history = 3
        self.time_window_minutes = 60
    
    def detect(self, transaction, history, merchant_profile=None):
        current_time = parse_timestamp(transaction['created_at'])
        cutoff_time = current_time - timedelta(minutes=self.time_window_minutes)
        
        # Count recent transactions
        recent_count = 0
        recent_amount = 0
        for txn in history:
            txn_time = parse_timestamp(txn['created_at'])
            if txn_time >= cutoff_time:
                recent_count += 1
                recent_amount += txn['transaction_amount']
        
        # USE MERCHANT PROFILE for dynamic threshold
        threshold = 10  # Default
        if merchant_profile and merchant_profile.learned:
            # Set threshold based on merchant's typical velocity
            # If merchant typically does 2 txns/hour, flag at 5x = 10 txns/hour
            max_hourly = merchant_profile.max_hourly_count
            if np.isfinite(max_hourly) and max_hourly > 0:
                threshold = max(10, int(max_hourly * 3))
        
        if recent_count >= threshold:
            avg_amount = recent_amount / recent_count if recent_count > 0 else 0
            
            profile_note = ""
            if merchant_profile and merchant_profile.learned:
                profile_note = f" (Merchant typical max: {merchant_profile.max_hourly_count}/hr)"
            
            return {
                'is_anomaly': True,
                'anomaly_type': 'Smurfing/Velocity Fraud',
                'detection_method': 'Merchant-Learned Velocity Analysis',
                'risk_level': self.risk_level,
                'comment': f'{recent_count} transactions in {self.time_window_minutes} min (threshold: {threshold}){profile_note}',
                'confidence': min(0.99, recent_count / (threshold * 2)),
                'metrics': {
                    'transaction_count': recent_count,
                    'threshold': int(threshold),
                    'total_amount': int(recent_amount),
                    'learned_from': merchant_profile.transaction_count if merchant_profile else 0
                }
            }
        
        return self._no_anomaly(f"Only {recent_count} transactions in last hour")


class DormantAccountDetector(BaseDetector):
    """Enhanced with merchant-specific dormancy patterns"""
    
    def __init__(self):
        super().__init__()
        self.name = "Dormant Account Anomaly"
        self.risk_level = "High"
        self.requires_history = 2
        self.dormant_threshold_days = 30
    
    def detect(self, transaction, history, merchant_profile=None):
        if len(history) < 2:
            return self._no_anomaly("New account")
        
        current_time = parse_timestamp(transaction['created_at'])
        current_amount = transaction['transaction_amount']
        
        # USE MERCHANT PROFILE
        if merchant_profile and merchant_profile.learned:
            is_dormant, days_inactive = merchant_profile.is_dormant_reactivation(
                current_time, 
                self.dormant_threshold_days
            )
            
            # Check if amount is extreme for this merchant
            is_extreme = merchant_profile.is_amount_extreme(current_amount)
            
            # Safety check
            if not np.isfinite(days_inactive):
                days_inactive = 0
                is_dormant = False
            
            if is_dormant and is_extreme:
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'Dormant Account Takeover',
                    'detection_method': 'Merchant-Learned Dormancy Pattern',
                    'risk_level': self.risk_level,
                    'comment': f'Account dormant {days_inactive} days, transaction {current_amount:,} exceeds 2x 95th percentile ({merchant_profile.amount_percentiles.get(95, 0):,.0f})',
                    'confidence': safe_float(min(0.99, (days_inactive / 100) + 0.5)),
                    'metrics': {
                        'days_inactive': days_inactive,
                        'current_amount': safe_int(current_amount),
                        'merchant_p95': safe_int(merchant_profile.amount_percentiles.get(95, 0)),
                        'learned_from': merchant_profile.transaction_count
                    }
                }
        
        # FALLBACK to hardcoded logic
        last_txn = history[-1]
        last_time = parse_timestamp(last_txn['created_at'])
        days_inactive = (current_time - last_time).days
        
        hist_amounts = [t['transaction_amount'] for t in history]
        avg_amount = statistics.mean(hist_amounts)
        
        # Safety check
        if not np.isfinite(avg_amount) or avg_amount <= 0:
            return self._no_anomaly("Cannot calculate average")
        
        if days_inactive >= self.dormant_threshold_days and current_amount > avg_amount * 5:
            return {
                'is_anomaly': True,
                'anomaly_type': 'Dormant Account Takeover',
                'detection_method': 'Inactivity + Amount Spike (Hardcoded)',
                'risk_level': self.risk_level,
                'comment': f'Dormant {days_inactive} days, amount {current_amount:,} is 5x avg',
                'confidence': safe_float(min(0.99, days_inactive / 100)),
                'metrics': {
                    'days_inactive': days_inactive,
                    'current_amount': safe_int(current_amount),
                    'spike_multiplier': safe_float(current_amount / avg_amount if avg_amount > 0 else 0, 0)
                }
            }
        
        return self._no_anomaly(f"Active account ({days_inactive} days since last)")


class RepeatedTransactionDetector(BaseDetector):
    """Enhanced with merchant-specific repetition patterns"""
    
    def __init__(self):
        super().__init__()
        self.name = "Repeated Transaction Anomaly"
        self.risk_level = "High"
        self.requires_history = 3
        self.time_window_minutes = 10
        self.similarity_threshold = 0.02
    
    def detect(self, transaction, history, merchant_profile=None):
        current_time = parse_timestamp(transaction['created_at'])
        current_amount = transaction['transaction_amount']
        cutoff_time = current_time - timedelta(minutes=self.time_window_minutes)
        
        similar_count = 0
        for txn in history:
            txn_time = parse_timestamp(txn['created_at'])
            if txn_time >= cutoff_time:
                txn_amount = txn['transaction_amount']
                diff_pct = abs(txn_amount - current_amount) / current_amount if current_amount > 0 else 0
                
                if diff_pct <= self.similarity_threshold:
                    similar_count += 1
        
        # USE MERCHANT PROFILE to adjust threshold
        threshold = 3
        if merchant_profile and merchant_profile.learned:
            # Some merchants legitimately have repeated amounts (subscriptions, etc.)
            # Increase threshold if merchant shows pattern of similar amounts
            amounts = [h['transaction_amount'] for h in history[-20:]]  # Last 20 txns
            if len(amounts) > 5:
                unique_amounts = len(set(amounts))
                repetition_ratio = unique_amounts / len(amounts)
                if repetition_ratio < 0.5:  # More than 50% repeated amounts
                    threshold = 5  # More lenient for this merchant
        
        if similar_count >= threshold:
            profile_note = ""
            if merchant_profile and merchant_profile.learned:
                profile_note = f" (Merchant-adjusted threshold: {threshold})"
            
            return {
                'is_anomaly': True,
                'anomaly_type': 'Fake/Repeated Transactions',
                'detection_method': 'Merchant-Aware Duplicate Detection',
                'risk_level': self.risk_level,
                'comment': f'{similar_count} near-identical ~{current_amount:,} in {self.time_window_minutes} min{profile_note}',
                'confidence': safe_float(min(0.99, similar_count / 10)),
                'metrics': {
                    'duplicate_count': similar_count,
                    'amount': safe_int(current_amount),
                    'threshold': threshold,
                    'learned_from': merchant_profile.transaction_count if merchant_profile else 0
                }
            }
        
        return self._no_anomaly("No repeated patterns detected")


class NewRecipientDetector(BaseDetector):
    """Enhanced with merchant relationship learning"""
    
    def __init__(self):
        super().__init__()
        self.name = "New Recipient Anomaly"
        self.risk_level = "High"
        self.requires_history = 5
    
    def detect(self, transaction, history, merchant_profile=None):
        current_amount = transaction['transaction_amount']
        
        # USE MERCHANT PROFILE for context-aware threshold
        if merchant_profile and merchant_profile.learned:
            p95 = merchant_profile.amount_percentiles.get(95, 100000)
            
            # Safety check
            if not np.isfinite(p95):
                p95 = 100000
            
            # New merchant with large amount relative to learned patterns
            if len(history) <= 3 and current_amount > p95:
                p95_safe = merchant_profile.amount_percentiles.get(95, 1)
                if not np.isfinite(p95_safe) or p95_safe <= 0:
                    p95_safe = 1
                    
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'Vendor Impersonation (BEC)',
                    'detection_method': 'Merchant-Learned Recipient Risk',
                    'risk_level': self.risk_level,
                    'comment': f'New recipient ({len(history)} txns) with {current_amount:,} exceeding typical 95th percentile',
                    'confidence': safe_float(min(0.99, current_amount / (p95_safe * 2))),
                    'metrics': {
                        'transaction_amount': safe_int(current_amount),
                        'merchant_history_count': len(history),
                        'merchant_p95': safe_int(p95),
                        'learned_from': merchant_profile.transaction_count
                    }
                }
        
        # FALLBACK to hardcoded logic
        if len(history) <= 3 and current_amount >= 100000:
            return {
                'is_anomaly': True,
                'anomaly_type': 'Vendor Impersonation (BEC)',
                'detection_method': 'New Recipient High Value (Hardcoded)',
                'risk_level': self.risk_level,
                'comment': f'High-value {current_amount:,} to new merchant ({len(history)} txns)',
                'confidence': safe_float(min(0.99, current_amount / 200000)),
                'metrics': {
                    'transaction_amount': safe_int(current_amount),
                    'merchant_history_count': len(history)
                }
            }
        
        return self._no_anomaly("Established merchant relationship")


class ChargebackAbuseDetector(BaseDetector):
    """Chargeback detection (less dependent on merchant learning)"""
    
    def __init__(self):
        super().__init__()
        self.name = "Chargeback Abuse Anomaly"
        self.risk_level = "Moderate"
        self.requires_history = 10
        self.chargeback_threshold = 0.05
    
    def detect(self, transaction, history, merchant_profile=None):
        if len(history) < self.requires_history:
            return self._no_anomaly("Insufficient history")
        
        total_txns = len(history)
        chargeback_count = sum(1 for t in history if t.get('dispute_status', '') != '')
        chargeback_rate = chargeback_count / total_txns if total_txns > 0 else 0
        
        # Safety check
        if not np.isfinite(chargeback_rate):
            chargeback_rate = 0
        
        if chargeback_rate >= self.chargeback_threshold:
            return {
                'is_anomaly': True,
                'anomaly_type': 'Chargeback Abuse',
                'detection_method': 'Chargeback Rate Analysis',
                'risk_level': self.risk_level,
                'comment': f'Chargeback rate {chargeback_rate*100:.1f}% ({chargeback_count}/{total_txns})',
                'confidence': safe_float(min(0.99, chargeback_rate / 0.2)),
                'metrics': {
                    'chargeback_count': chargeback_count,
                    'total_transactions': total_txns,
                    'chargeback_rate': safe_float(chargeback_rate, 0)
                }
            }
        
        return self._no_anomaly(f"Chargeback rate {chargeback_rate*100:.1f}% is acceptable")


class DataBreachDetector(BaseDetector):
    """Enhanced with merchant fraud score patterns"""
    
    def __init__(self):
        super().__init__()
        self.name = "Data Breach Fraud Anomaly"
        self.risk_level = "Low"
        self.requires_history = 5
        self.fraud_score_threshold = 70
    
    def detect(self, transaction, history, merchant_profile=None):
        current_fraud_score = transaction.get('fraud_score', 0)
        current_amount = transaction['transaction_amount']
        
        # USE MERCHANT PROFILE
        if merchant_profile and merchant_profile.learned and len(history) >= self.requires_history:
            is_anomalous, z_score = merchant_profile.is_amount_anomalous(current_amount, threshold=3.5)
            
            # Safety check
            if not np.isfinite(z_score):
                z_score = 0
                is_anomalous = False
            
            if current_fraud_score >= self.fraud_score_threshold and is_anomalous:
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'Data Breach Fraud',
                    'detection_method': 'Merchant-Learned Fraud Pattern',
                    'risk_level': self.risk_level,
                    'comment': f'High fraud score ({current_fraud_score}) + unusual amount {current_amount:,} (Z={z_score:.1f})',
                    'confidence': safe_float(min(0.99, (current_fraud_score / 100) * 0.7 + (abs(z_score) / 10) * 0.3)),
                    'metrics': {
                        'fraud_score': safe_int(current_fraud_score),
                        'z_score': safe_float(z_score, 0),
                        'merchant_median': safe_int(merchant_profile.amount_median),
                        'learned_from': merchant_profile.transaction_count
                    }
                }
        
        return self._no_anomaly(f"Fraud score {current_fraud_score} is acceptable")


class HighFeeAnomalyDetector(BaseDetector):
    """Enhanced with merchant fee pattern learning"""
    
    def __init__(self):
        super().__init__()
        self.name = "High Fee Anomaly"
        self.risk_level = "Low"
        self.requires_history = 5
    
    def detect(self, transaction, history, merchant_profile=None):
        if len(history) < self.requires_history:
            return self._no_anomaly("Insufficient history")
        
        current_amount = transaction['transaction_amount']
        current_fees = transaction.get('fees', 0)
        
        # Safety checks
        if not np.isfinite(current_amount) or current_amount <= 0:
            return self._no_anomaly("Invalid amount")
        
        if not np.isfinite(current_fees):
            current_fees = 0
            
        current_fee_pct = (current_fees / current_amount * 100) if current_amount > 0 else 0
        
        if not np.isfinite(current_fee_pct):
            current_fee_pct = 0
        
        # USE MERCHANT PROFILE
        if merchant_profile and merchant_profile.learned and merchant_profile.fee_mean > 0:
            fee_z_score = 0
            if merchant_profile.fee_std > 0 and np.isfinite(merchant_profile.fee_std):
                fee_z_score = (current_fees - merchant_profile.fee_mean) / merchant_profile.fee_std
                if not np.isfinite(fee_z_score):
                    fee_z_score = 0
            
            if abs(fee_z_score) > 3:
                return {
                    'is_anomaly': True,
                    'anomaly_type': 'ACH/Fee Fraud',
                    'detection_method': 'Merchant-Learned Fee Pattern',
                    'risk_level': self.risk_level,
                    'comment': f'Fee {current_fees:,} ({current_fee_pct:.2f}%) is {abs(fee_z_score):.1f}σ from merchant avg {merchant_profile.fee_mean:,.0f}',
                    'confidence': safe_float(min(0.99, abs(fee_z_score) / 10)),
                    'metrics': {
                        'current_fee': safe_int(current_fees),
                        'merchant_avg_fee': safe_int(merchant_profile.fee_mean),
                        'z_score': safe_float(fee_z_score, 0),
                        'learned_from': merchant_profile.transaction_count
                    }
                }
        
        return self._no_anomaly("Fee pattern is normal")


# ============================================================================
# DETECTOR REGISTRY
# ============================================================================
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


# ============================================================================
# MAIN DETECTION ENGINE WITH MERCHANT LEARNING
# ============================================================================

class MerchantLearningEngine:
    """
    Central engine that manages merchant profiles and runs detections
    """
    
    def __init__(self, min_learning_transactions=5):
        self.merchant_profiles = {}  # {merchant_id: MerchantProfile}
        self.min_learning_transactions = min_learning_transactions
    
    def get_or_create_profile(self, merchant_id, history):
        """
        Get existing profile or create and learn new one
        """
        if merchant_id not in self.merchant_profiles:
            profile = MerchantProfile(merchant_id)
            
            # Learn from history if sufficient data
            if len(history) >= self.min_learning_transactions:
                profile.learn(history)
                print(f"✓ Learned profile for merchant {merchant_id} from {len(history)} transactions")
            else:
                print(f"⚠️ Insufficient data for merchant {merchant_id} ({len(history)} txns, need {self.min_learning_transactions})")
            
            self.merchant_profiles[merchant_id] = profile
        
        return self.merchant_profiles[merchant_id]
    
    def update_profile(self, merchant_id, new_transaction):
        """
        Update merchant profile with new transaction
        (In production, you'd retrain periodically)
        """
        if merchant_id in self.merchant_profiles:
            profile = self.merchant_profiles[merchant_id]
            # In real system, you'd add this transaction and re-learn
            # For now, just update the last transaction date
            profile.last_transaction_date = parse_timestamp(new_transaction['created_at'])
    
    def detect_anomalies(self, transaction, history, merchant_id):
        """
        Run all detectors with merchant learning
        
        Args:
            transaction: Current transaction dict
            history: Historical transactions for this merchant
            merchant_id: Merchant identifier
        
        Returns:
            List of detected anomalies (JSON-safe)
        """
        # Get or create merchant profile
        merchant_profile = self.get_or_create_profile(merchant_id, history)
        
        detected_anomalies = []
        
        for detector in ALL_DETECTORS:
            try:
                # Pass merchant profile to detector
                result = detector.detect(transaction, history, merchant_profile)
                
                if result['is_anomaly']:
                    # Add merchant context to result
                    result['merchant_id'] = merchant_id
                    result['merchant_learned'] = merchant_profile.learned
                    result['merchant_history_size'] = len(history)
                    
                    # CRITICAL: Sanitize the entire result to ensure JSON safety
                    result = sanitize_dict(result)
                    
                    detected_anomalies.append(result)
                    
            except Exception as e:
                print(f"⚠️ Error in {detector.name}: {e}")
                import traceback
                traceback.print_exc()
                continue
        
        return detected_anomalies
    
    def get_merchant_summary(self, merchant_id):
        """Get summary of learned merchant profile"""
        if merchant_id in self.merchant_profiles:
            return self.merchant_profiles[merchant_id].to_dict()
        return None
    
    def export_profiles(self):
        """Export all merchant profiles (for persistence)"""
        return {mid: prof.to_dict() for mid, prof in self.merchant_profiles.items()}


# ============================================================================
# SIMPLE API FOR BACKWARD COMPATIBILITY
# ============================================================================

def run_all_detections(transaction, history, merchant_id=None):
    """
    Simple wrapper function that maintains backward compatibility
    But now uses merchant learning under the hood
    
    Usage:
        anomalies = run_all_detections(transaction, history, merchant_id="MERCHANT_123")
    
    Returns:
        List of JSON-safe anomaly dictionaries
    """
    # Create a temporary engine (in production, you'd maintain one engine instance)
    engine = MerchantLearningEngine(min_learning_transactions=5)
    
    # If no merchant_id provided, generate one from transaction data
    if merchant_id is None:
        merchant_id = transaction.get('connected_account_id', 'UNKNOWN')
    
    anomalies = engine.detect_anomalies(transaction, history, merchant_id)
    
    # Final safety check - sanitize all anomalies
    sanitized = [sanitize_dict(anomaly) for anomaly in anomalies]
    
    # CRITICAL: Test JSON serialization before returning
    try:
        import json
        json.dumps(sanitized)  # This will fail if any inf/nan remains
    except (ValueError, TypeError) as e:
        print(f"⚠️ JSON serialization warning in run_all_detections: {e}")
        # Force deep sanitization
        sanitized = sanitize_dict(sanitized)
    
    return sanitized