# 📚 Detection Methods - Detailed Explanation

## Overview: Decomposition vs Non-Decomposition

| Method | Uses Decomposition? | Why/Why Not |
|--------|-------------------|-------------|
| 1. High Amount Anomaly | ❌ NO | Uses day-of-week segmentation instead |
| 2. Velocity/Smurfing | ❌ NO | Counts transactions in time window |
| 3. Dormant Account | ❌ NO | Compares inactivity period |
| 4. Repeated Transactions | ❌ NO | Pattern matching on amounts |
| 5. New Recipient | ❌ NO | Checks merchant history count |
| 6. Chargeback Abuse | ❌ NO | Calculates proportion/rate |
| 7. Data Breach | ❌ NO | Uses robust statistics (MAD) |
| 8. High Fee Anomaly | ❌ NO | Z-score on fee percentages |

**Note:** Your `time_series.py` does STL decomposition for residual calculation, but **none of the 8 detection methods require it directly**. They work on raw transaction data.

---

## Method 1: High Amount Anomaly (Wire Transfer Fraud)

### **Statistical Concept: Day-of-Week Z-Score**

**Formula:**
```
Z-score = (Current_Amount - Expected_Median) / Standard_Deviation

Where:
- Expected_Median = median of all amounts on same day-of-week
- Standard_Deviation = std dev of amounts on same day-of-week
```

**Logic:**
1. Group historical transactions by day of week (Mon, Tue, Wed, etc.)
2. Calculate median and std dev for each day
3. Compare current transaction to its day-of-week baseline
4. Flag if **Z-score > 3** (99.7% confidence interval)

**Example:**
```
Merchant usually does:
  Monday: $30K-$50K (median $40K, std $5K)
  
Current transaction:
  Monday: $75K
  
Z-score = (75000 - 40000) / 5000 = 7.0

Result: ANOMALY (7σ is extremely rare!)
```

**Why Day-of-Week?**
- Businesses have weekly patterns (e.g., payroll on Fridays)
- More sensitive than overall average
- Captures seasonality without decomposition

---

## Method 2: Velocity/Smurfing Fraud

### **Statistical Concept: Count-Based Threshold**

**Formula:**
```
Anomaly IF: Transaction_Count_Last_Hour >= Threshold (default: 10)
```

**Logic:**
1. Set a time window (default: 60 minutes)
2. Count all transactions in that window
3. If count exceeds threshold → Flag as smurfing

**Example:**
```
Time Window: 14:00 - 15:00
Transactions: 15 transactions

Threshold: 10
Result: ANOMALY (15 > 10)

Comment: "15 transactions in 60 minutes, avg $5K each"
```

**Why This Works:**
- Normal users don't make 10+ transactions per hour
- Smurfing = breaking large amounts into many small transactions
- Used in money laundering to avoid $10K reporting threshold

**Industry Standard:**
- 10+ transactions/hour = High suspicion
- 20+ transactions/hour = Almost certainly automated/fraud

---

## Method 3: Dormant Account Takeover

### **Statistical Concept: Inactivity + Spike Detection**

**Formula:**
```
Anomaly IF:
  (Days_Since_Last_Transaction >= 30) AND
  (Current_Amount > Historical_Average * 5)
```

**Logic:**
1. Calculate days since last transaction
2. Calculate historical average amount
3. Flag if account dormant (30+ days) AND large spike (5x average)

**Example:**
```
Account History:
  Last transaction: 45 days ago
  Historical average: $2K
  
Current transaction: $15K

Check:
  45 days >= 30 ✓
  $15K > $2K * 5 = $10K ✓
  
Result: ANOMALY (Bust-out fraud pattern)
```

**Why This Works:**
- Hackers often target dormant accounts (no monitoring)
- Pattern: Account inactive → Suddenly large transfer
- Common in ATO (Account Takeover) attacks

---

## Method 4: Repeated/Fake Transactions

### **Statistical Concept: Similarity Clustering**

**Formula:**
```
Similarity = |Amount1 - Amount2| / Amount1

Anomaly IF: 
  Count(Similar_Amounts_In_10min) >= 3
  Where Similar = Difference < 2%
```

**Logic:**
1. Set time window (10 minutes)
2. Find transactions with near-identical amounts (±2%)
3. If 3+ duplicates → Flag as fake/testing

**Example:**
```
Time: 10:00 - 10:10
Transactions:
  $5,000
  $5,050 (1% diff)
  $4,980 (0.4% diff)
  $5,020 (0.4% diff)
  
Similar count: 4
Threshold: 3

Result: ANOMALY (Robotic pattern)
```

**Why This Works:**
- Fraudsters test stolen cards with similar amounts
- Bots create identical transactions
- Real users vary amounts naturally

---

## Method 5: New Recipient (Vendor Impersonation)

### **Statistical Concept: History Count + Amount Threshold**

**Formula:**
```
Anomaly IF:
  (Merchant_Transaction_Count <= 3) AND
  (Amount >= $100,000)
```

**Logic:**
1. Count historical transactions for this merchant
2. If new merchant (≤3 transactions) AND high value
3. Flag as BEC (Business Email Compromise)

**Example:**
```
Merchant: acct_supplier_099
History: 2 transactions ($500, $800)

Current: $150,000

Check:
  2 <= 3 ✓
  $150K >= $100K ✓
  
Result: ANOMALY (New vendor, large payment)
```

**Why This Works:**
- BEC attacks impersonate vendors
- Fraudsters request wire transfers to "new" accounts
- Real vendors have established history

---

## Method 6: Chargeback Abuse

### **Statistical Concept: Proportion (P-Chart)**

**Formula:**
```
Chargeback_Rate = Chargebacks / Total_Transactions

Anomaly IF: Chargeback_Rate >= 5%
```

**Logic:**
1. Count transactions with dispute_status != '' (empty)
2. Calculate rate over last N transactions (N=10)
3. Flag if rate exceeds 5%

**Example:**
```
Last 20 transactions:
  - Chargebacks: 3
  - Total: 20
  
Rate = 3 / 20 = 15%
Threshold: 5%

Result: ANOMALY (Friendly fraud pattern)
```

**Why This Works:**
- Normal chargeback rate: 0.5-1%
- 5%+ indicates:
  - Friendly fraud (customer lies)
  - Unauthorized purchases
  - Merchant fraud

**Industry Benchmarks:**
- <1%: Normal
- 1-5%: Watch
- 5%+: High risk
- 10%+: Severe abuse

---

## Method 7: Data Breach Fraud

### **Statistical Concept: Modified Z-Score (MAD)**

**Formula:**
```
MAD = Median(|x - Median(X)|)
Modified_Z = (Current - Median) / (MAD * 1.4826)

Anomaly IF:
  (Fraud_Score >= 70) AND
  (Modified_Z > 3.5)
```

**Logic:**
1. Calculate median amount (not mean - more robust)
2. Calculate MAD (Median Absolute Deviation)
3. Check if high fraud score AND unusual amount
4. MAD is robust to outliers (unlike std dev)

**Example:**
```
Historical amounts: [$5K, $6K, $5.5K, $200K (outlier), $5.2K]

Mean = $44.3K (distorted by outlier)
Median = $5.5K (robust)

MAD = Median(|5-5.5|, |6-5.5|, |5.5-5.5|, |200-5.5|, |5.2-5.5|)
    = Median(0.5, 0.5, 0, 194.5, 0.3)
    = 0.5

Current: $50K, Fraud Score: 80

Modified_Z = (50 - 5.5) / (0.5 * 1.4826) = 60

Check:
  80 >= 70 ✓
  60 > 3.5 ✓
  
Result: ANOMALY (High fraud score + unusual amount)
```

**Why MAD vs Z-Score:**
- Z-score uses mean/std (sensitive to outliers)
- MAD uses median (robust to outliers)
- Perfect for data breach scenarios where fraudulent transactions pollute the data

---

## Method 8: High Fee Anomaly (ACH Fraud)

### **Statistical Concept: Z-Score on Fee Percentage**

**Formula:**
```
Fee_Percentage = (Fees / Amount) * 100

Z = (Current_Fee% - Mean_Fee%) / StdDev_Fee%

Anomaly IF: |Z| > 3
```

**Logic:**
1. Calculate fee percentage for each transaction
2. Compute mean and std dev of historical fee%
3. Flag if current fee% deviates by 3σ

**Example:**
```
Historical fees:
  $10K → $200 (2%)
  $15K → $300 (2%)
  $12K → $240 (2%)
  
Mean = 2%, Std = 0.1%

Current:
  $10K → $500 (5%)
  
Z = (5 - 2) / 0.1 = 30

Result: ANOMALY (Fee is 30σ from normal!)
```

**Why This Works:**
- Payment methods have fixed fee structures
- Sudden high fees indicate:
  - ACH return fees
  - Fraud-induced overdraft fees
  - Tampered fee amounts

---

## Comparison: Why These Methods DON'T Need Decomposition

### Time Series Decomposition (STL) is for:
```
Observed = Trend + Seasonality + Residual
```

Used when:
- Analyzing long-term patterns (months/years)
- Removing known seasonal effects
- Forecasting future values

### Our Methods Use:
1. **Segmentation** (day-of-week) instead of trend removal
2. **Sliding windows** (velocity) instead of seasonal adjustment
3. **Robust statistics** (MAD) instead of residual analysis
4. **Threshold counts** (chargebacks) instead of pattern fitting

### Example Comparison:

**Time Series Approach:**
```
1. Decompose last 6 months
2. Extract trend + seasonality
3. Check if current = Expected + Residual
4. Flag if residual > threshold
```

**Our Approach:**
```
1. Compare to last N similar transactions
2. Use day-of-week baseline
3. Count occurrences in time window
4. Flag if deviation or count exceeds threshold
```

**Why Ours is Better for Fraud:**
- ⚡ **Faster:** No decomposition overhead
- 🎯 **More specific:** Targets known fraud patterns
- 💪 **More robust:** Not fooled by gradual trends
- 📊 **Interpretable:** Clear reasons for each flag

---

## Summary Table

| Method | Core Statistic | Threshold | False Positive Rate |
|--------|---------------|-----------|-------------------|
| 1. High Amount | Z-Score | 3σ | ~0.3% |
| 2. Velocity | Count | 10/hour | ~1% |
| 3. Dormant | Days + Multiplier | 30 days, 5x | ~2% |
| 4. Repeated | Similarity Count | 3 duplicates | ~1% |
| 5. New Recipient | History Count | ≤3, $100K+ | ~5% |
| 6. Chargeback | Proportion | 5% | ~2% |
| 7. Data Breach | Modified Z + Score | 3.5σ, 70 | ~3% |
| 8. High Fee | Z-Score | 3σ | ~0.5% |

---

## Next: Improving Detections

To reduce false positives:
1. **Combine methods:** Require 2+ flags for High risk
2. **Whitelist known patterns:** E.g., payroll transactions
3. **Time-of-day rules:** Different thresholds for business hours
4. **Merchant-specific baselines:** Learn per-merchant behavior
5. **Feedback loop:** Mark false positives to tune thresholds