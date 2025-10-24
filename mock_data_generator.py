import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import uuid

# Configuration
NUM_TRANSACTIONS = 2000
START_DATE = datetime(2025, 7, 1, 0, 0, 0)
END_DATE = datetime(2025, 9, 1, 23, 59, 59)

# Master data
MERCHANTS = [
    'acct_supplier_001', 'acct_supplier_002', 'acct_supplier_003', 
    'acct_supplier_004', 'acct_supplier_005', 'acct_supplier_006',
    'acct_supplier_007', 'acct_supplier_008'
]

CURRENCIES = ['USD', 'EUR', 'GBP', 'PLN', 'INR']
PAYMENT_METHODS = ['card', 'sepa', 'ach', 'chaps', 'wire_transfer', 'bank_transfer']
CARD_BRANDS = ['visa', 'mastercard', 'amex', 'discover']
CARD_TYPES = ['DEBIT', 'CREDIT', 'PREPAID']
COUNTRIES = ['US', 'UK', 'IN', 'PL', 'DE', 'FR', 'CA', 'AU']
STATUSES = ['completed', 'pending', 'failed']
DISPUTE_REASONS = ['', '', '', '', 'chargeback_fraud', 'item_not_received', 'duplicate_charge', 'unauthorized']

def generate_timestamp():
    """Generate random timestamp between START_DATE and END_DATE"""
    time_diff = END_DATE - START_DATE
    random_seconds = random.randint(0, int(time_diff.total_seconds()))
    return START_DATE + timedelta(seconds=random_seconds)

def generate_transaction_amount(merchant, is_anomaly=False):
    """Generate transaction amounts with merchant-specific patterns"""
    base_amounts = {
        'acct_supplier_001': (30000, 80000),   # High-value merchant
        'acct_supplier_002': (10000, 40000),   # Medium merchant
        'acct_supplier_003': (5000, 20000),    # Low merchant
        'acct_supplier_004': (15000, 50000),   # Medium-high
        'acct_supplier_005': (8000, 30000),    # Medium-low
        'acct_supplier_006': (50000, 150000),  # Very high
        'acct_supplier_007': (2000, 10000),    # Very low
        'acct_supplier_008': (20000, 60000),   # Medium
    }
    
    min_amt, max_amt = base_amounts.get(merchant, (10000, 50000))
    
    if is_anomaly:
        # Create anomalous amounts (10x normal or very low)
        if random.random() > 0.5:
            return random.randint(max_amt * 5, max_amt * 10)  # Very high
        else:
            return random.randint(int(min_amt * 0.1), int(min_amt * 0.3))  # Very low
    
    return random.randint(min_amt, max_amt)

def generate_fees(amount, payment_method):
    """Calculate realistic fees based on payment method"""
    fee_rates = {
        'card': 0.029,
        'sepa': 0.005,
        'ach': 0.008,
        'chaps': 0.015,
        'wire_transfer': 0.02,
        'bank_transfer': 0.01
    }
    rate = fee_rates.get(payment_method, 0.015)
    return int(amount * rate)

# Generate base transactions
transactions = []

for i in range(NUM_TRANSACTIONS):
    merchant = random.choice(MERCHANTS)
    
    # 5% anomalous transactions
    is_anomaly = random.random() < 0.05
    
    created_at = generate_timestamp()
    settled_at = created_at + timedelta(hours=random.randint(1, 48))
    
    payment_method_type = random.choice(PAYMENT_METHODS)
    amount = generate_transaction_amount(merchant, is_anomaly)
    currency = random.choice(CURRENCIES)
    fees = generate_fees(amount, payment_method_type)
    
    # Card details (only if payment method is card)
    card_brand = random.choice(CARD_BRANDS) if payment_method_type == 'card' else ''
    card_type = random.choice(CARD_TYPES) if payment_method_type == 'card' else ''
    card_country = random.choice(COUNTRIES) if payment_method_type == 'card' else ''
    
    # Fraud score (higher for anomalies)
    fraud_score = random.randint(0, 30) if not is_anomaly else random.randint(60, 95)
    
    # Dispute status (rare, mostly empty)
    dispute_prob = 0.03 if not is_anomaly else 0.15
    has_dispute = random.random() < dispute_prob
    dispute_status = random.choice(['PENDING', 'RESOLVED', 'LOST']) if has_dispute else ''
    dispute_reason = random.choice(DISPUTE_REASONS) if has_dispute else ''
    
    transaction = {
        'connected_account_id': merchant,
        'transaction_id': f'tx_{merchant}_{random.randint(100000, 999999)}',
        'payment_intent_id': f'pi_{random.randint(100000, 999999)}',
        'transaction_amount': amount,
        'currency': currency,
        'created_at': created_at.strftime('%Y-%m-%d %H:%M:%S'),
        'settled_at': settled_at.strftime('%Y-%m-%d %H:%M:%S'),
        'status': random.choice(STATUSES) if not is_anomaly else 'completed',
        'merchant_order_id': str(random.randint(100000, 999999)),
        'payment_method_type': payment_method_type,
        'payment_method': card_brand if payment_method_type == 'card' else payment_method_type,
        'country': random.choice(COUNTRIES),
        'card_brand': card_brand,
        'card_type': card_type,
        'card_country': card_country,
        'fraud_score': fraud_score,
        'fees': fees,
        'net_amount': amount - fees,
        'dispute_status': dispute_status,
        'dispute_reason': dispute_reason
    }
    
    transactions.append(transaction)

# Create DataFrame
df = pd.DataFrame(transactions)

# Sort by created_at
df = df.sort_values('created_at').reset_index(drop=True)

# Add some velocity anomalies (rapid-fire transactions)
# Pick 5 merchants and create bursts
for _ in range(5):
    burst_merchant = random.choice(MERCHANTS)
    burst_time = generate_timestamp()
    burst_amount = random.randint(5000, 20000)
    
    # Create 15 transactions in 30 minutes
    for j in range(15):
        burst_transaction = {
            'connected_account_id': burst_merchant,
            'transaction_id': f'tx_{burst_merchant}_burst_{j}',
            'payment_intent_id': f'pi_burst_{random.randint(100000, 999999)}',
            'transaction_amount': burst_amount + random.randint(-1000, 1000),
            'currency': 'USD',
            'created_at': (burst_time + timedelta(minutes=j*2)).strftime('%Y-%m-%d %H:%M:%S'),
            'settled_at': (burst_time + timedelta(minutes=j*2, hours=2)).strftime('%Y-%m-%d %H:%M:%S'),
            'status': 'completed',
            'merchant_order_id': str(random.randint(100000, 999999)),
            'payment_method_type': 'card',
            'payment_method': 'visa',
            'country': 'US',
            'card_brand': 'visa',
            'card_type': 'DEBIT',
            'card_country': 'US',
            'fraud_score': random.randint(70, 90),
            'fees': generate_fees(burst_amount, 'card'),
            'net_amount': burst_amount - generate_fees(burst_amount, 'card'),
            'dispute_status': '',
            'dispute_reason': ''
        }
        transactions.append(burst_transaction)

# Recreate DataFrame with burst transactions
df = pd.DataFrame(transactions)
df = df.sort_values('created_at').reset_index(drop=True)

# Save to CSV
output_file = 'paymate_mock_data_enhanced.csv'
df.to_csv(output_file, index=False)

print(f"✅ Generated {len(df)} transactions")
print(f"✅ Saved to: {output_file}")
print(f"\nData Overview:")
print(f"  Date Range: {df['created_at'].min()} to {df['created_at'].max()}")
print(f"  Merchants: {df['connected_account_id'].nunique()}")
print(f"  Currencies: {df['currency'].unique()}")
print(f"  Payment Methods: {df['payment_method_type'].unique()}")
print(f"  Disputes: {df[df['dispute_status'] != ''].shape[0]}")
print(f"  High Fraud Score (>60): {df[df['fraud_score'] > 60].shape[0]}")
print("\nSample Data:")
print(df.head(3).to_string())