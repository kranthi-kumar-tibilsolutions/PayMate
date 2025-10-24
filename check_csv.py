"""
Quick test script to verify CSV loading works
Save as: test_csv_load.py
"""
import pandas as pd
from datetime import datetime

csv_file = "your_data.csv"  # Change this to your CSV filename

print("=" * 80)
print("🧪 TESTING CSV LOADING")
print("=" * 80)

# Load CSV
df = pd.read_csv(csv_file)
print(f"✅ Loaded {len(df)} rows")
print(f"📊 Columns: {list(df.columns)}")
print()

# Show sample timestamps BEFORE parsing
print("📅 Sample timestamps (raw):")
for i, val in enumerate(df['created_at'].head(3), 1):
    print(f"   {i}. {val}")
print()

# Try parsing with DD-MM-YYYY HH:MM format
print("⏰ Parsing timestamps with format: DD-MM-YYYY HH:MM")
df['created_at'] = pd.to_datetime(df['created_at'], format='%d-%m-%Y %H:%M', errors='coerce')

valid_count = df['created_at'].notna().sum()
print(f"   ✅ Valid timestamps: {valid_count}/{len(df)}")

if valid_count > 0:
    print()
    print("📅 Sample timestamps (parsed):")
    for i, val in enumerate(df['created_at'].head(3), 1):
        print(f"   {i}. {val}")
    print()
    
    print("📈 Date range:")
    print(f"   From: {df['created_at'].min()}")
    print(f"   To:   {df['created_at'].max()}")
    print()
    
    print("=" * 80)
    print("✅ SUCCESS! Your CSV can be loaded correctly!")
    print("=" * 80)
    print()
    print("💡 Now update aw_simulator_v2.py with the fixed load_and_sort_data() function")
else:
    print()
    print("=" * 80)
    print("❌ FAILED! Timestamps could not be parsed")
    print("=" * 80)
    print("Check your date format and try different format strings")