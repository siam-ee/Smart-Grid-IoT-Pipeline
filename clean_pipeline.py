
import pandas as pd
import numpy as np

# 1. LOAD THE DATA
print("Loading raw data sheets...")
# We use pd.read_csv() to read our spreadsheets into Python "DataFrames" (tables)
df_logs = pd.read_csv("grid_raw_data/grid_sensor_logs.csv")
df_assets = pd.read_csv("grid_raw_data/grid_assets.csv")
df_sensors = pd.read_csv("grid_raw_data/sensors_metadata.csv")

print(f"Loaded {len(df_logs)} logs, {len(df_assets)} assets, and {len(df_sensors)} sensors.")
print("-" * 50)

# 2. REMOVE EXACT DUPLICATES
# The generator script injected identical rows to test us. Let's drop them.
print("Dropping exact duplicate rows...")
df_logs = df_logs.drop_duplicates()
df_assets = df_assets.drop_duplicates()
df_sensors = df_sensors.drop_duplicates()
print(f"Logs remaining after dropping exact duplicates: {len(df_logs)}")
print("-" * 50)

# 3. STANDARDIZE MESSY BOOLEANS IN SENSORS METADATA
# The 'active_flag' column has mixed values like 'YES', '1', 'True', 'no', '0'.
# We will map all variations into clean Python True/False values.
print("Standardizing 'active_flag' booleans in sensors metadata...")

boolean_map = {
    'True': True, '1': True, 'YES': True, 'yes': True, 'true': True, True: True, 1.0: True,
    'False': False, '0': False, 'NO': False, 'no': False, 'false': False, False: False, 0.0: False
}

# .strip() removes accidental extra spaces, .astype(str) ensures everything is readable text
df_sensors['active_flag'] = df_sensors['active_flag'].astype(str).str.strip().map(boolean_map)
print(df_sensors['active_flag'].value_counts(dropna=False))
print("-" * 50)

# 4. STANDARDIZE MESSY DATES IN ASSETS
# The installation_date column has mixed formats (MM/DD/YYYY, YYYY-MM-DD, etc.)
print("Standardizing messy installation dates in grid_assets...")

# pd.to_datetime with format='mixed' tells Python to automatically detect and align different date patterns
df_assets['installation_date'] = pd.to_datetime(df_assets['installation_date'], format='mixed', errors='coerce')

print("Sample of standardized dates:")
print(df_assets['installation_date'].head())

# 5. HANDLE OUTLIERS & ANOMALIES IN FACT LOGS
print("\nScanning for grid voltage and frequency anomalies...")

# Let's count how many crazy readings we have before fixing them
voltage_glitches = df_logs[(df_logs['voltage_v'] <= 0) | (df_logs['voltage_v'] > 1000)]
frequency_glitches = df_logs[(df_logs['frequency_hz'] <= 45) | (df_logs['frequency_hz'] > 65)]

print(f"Found {len(voltage_glitches)} impossible voltage readings (e.g., <= 0V or > 1000V).")
print(f"Found {len(frequency_glitches)} impossible frequency readings (e.g., outside 45Hz-65Hz).")
print("-" * 50)

# ENGINEERING LOGIC FIX:
# Instead of deleting rows, let's replace glitches with standard grid baselines.
# Standard operating voltage in this subset is ~230V, and grid frequency is 50Hz.
print("Applying engineering baselines to clean anomalies...")

# np.where(condition, value_if_true, value_if_false)
df_logs['voltage_v'] = np.where(
    (df_logs['voltage_v'] <= 0) | (df_logs['voltage_v'] > 1000), 
    230.0, 
    df_logs['voltage_v']
)

df_logs['frequency_hz'] = np.where(
    (df_logs['frequency_hz'] <= 45) | (df_logs['frequency_hz'] > 65), 
    50.0, 
    df_logs['frequency_hz']
)

print("Anomalies successfully neutralized!")
print("-" * 50)

# 6. FILLING MISSING VALUES (IMPUTATION)
# Some current (A) readings are blank. If the machine is active, let's assume a typical load current.
print("Checking for missing values in core metrics...")
print(df_logs[['voltage_v', 'current_a']].isnull().sum())

# If current_a is missing, fill it with the average current calculated from the rest of the grid
mean_current = df_logs['current_a'].mean()
df_logs['current_a'] = df_logs['current_a'].fillna(mean_current)
print(f"Filled missing current entries with grid mean: {round(mean_current, 2)} A")

# 6.5 STANDARDIZE TEXT CASING (Fixing the chart issue)
print("Fixing inconsistent text casing in 'load_zone' and 'event_type'...")

# .str.strip() removes accidental double spaces, .str.title() forces lowercase with capital first letters
df_logs['load_zone'] = df_logs['load_zone'].astype(str).str.strip().str.title()
df_logs['event_type'] = df_logs['event_type'].astype(str).str.strip().str.title()

print("Casing standardized successfully!")
print("-" * 50)

# 7. MERGING AND JOINING TABLES (Star Schema Assembly)
print("\nLoading remaining dimensions for the master join...")
df_geo = pd.read_csv("grid_raw_data/grid_geography.csv")

print("Merging logs with asset and location data...")
# First, connect logs to physical assets using 'asset_id'
master_df = pd.merge(df_logs, df_assets, on="asset_id", how="inner")

# Next, connect the geographic location tracking using 'location_id'
master_df = pd.merge(master_df, df_geo, on="location_id", how="inner")

print("Handling the sensor key mismatch ('sensor_id' vs 'sens_id')...")
# Because the column names are different, we use left_on and right_on
master_df = pd.merge(
    master_df, 
    df_sensors, 
    left_on="sensor_id", 
    right_on="sens_id", 
    how="inner"
)

print(f"Master merged dataset compiled successfully with {len(master_df)} records.")
print("-" * 50)

# 8. ENGINEERING CALCULATIONS & TRANSFORMATION
print("Calculating real-time power metrics across the grid...")

# Electrical Power Formula: P = V * I * Power Factor / 1000 (to get kiloWatts)
# We use .fillna(0.85) just in case some power factor fields were null
pf_clean = master_df['power_factor'].fillna(0.85)

# If power factor or current dropped to an outlier, we safely compute
master_df['calculated_power_kw'] = (master_df['voltage_v'] * master_df['current_a'] * pf_clean) / 1000.0

print("Sample of calculated power outputs (kW):")
print(master_df[['log_id', 'voltage_v', 'current_a', 'calculated_power_kw']].head())
print("-" * 50)

# 9. SAVE THE FINAL SPARKING CLEAN MASTER DATASET
print("Saving clean production-ready dataset...")
master_df.to_csv("grid_raw_data/cleaned_grid_master.csv", index=False)
print("SUCCESS! 'cleaned_grid_master.csv' is ready for visualization!")