"""
Smart Power Grid & Industrial IoT — Dirty Dataset Generator
============================================================
Generates 5 CSV files with intentional data quality issues for cleaning exercises.
Run: python generate_grid_data.py
Requirements: pip install pandas numpy faker
"""

import pandas as pd
import numpy as np
from faker import Faker
import random
from datetime import datetime, timedelta
import os

fake = Faker()
Faker.seed(42)
np.random.seed(42)
random.seed(42)

OUTPUT_DIR = "grid_raw_data"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ─────────────────────────────────────────────
# HELPER UTILITIES
# ─────────────────────────────────────────────

def random_date(start: datetime, end: datetime) -> datetime:
    return start + timedelta(seconds=random.randint(0, int((end - start).total_seconds())))

def messy_date(dt: datetime) -> str:
    """Return date in one of three inconsistent formats."""
    fmt = random.choice(["%Y-%m-%d", "%m/%d/%Y", "%d-%b-%Y"])
    return dt.strftime(fmt)

def messy_bool(val: bool) -> str:
    """Return boolean in inconsistent representation."""
    if val:
        return random.choice(["True", "1", "YES", "yes", "true"])
    else:
        return random.choice(["False", "0", "NO", "no", "false"])

def messy_string(s: str) -> str:
    """Randomly alter string case/spacing."""
    choice = random.random()
    if choice < 0.25:
        return s.upper()
    elif choice < 0.50:
        return s.lower()
    elif choice < 0.75:
        return s.title()
    else:
        # Insert double space somewhere
        words = s.split()
        if len(words) > 1:
            idx = random.randint(0, len(words) - 2)
            words[idx] = words[idx] + " "
        return " ".join(words)

def inject_nulls(df: pd.DataFrame, columns: list, pct: float = 0.12) -> pd.DataFrame:
    """Replace pct fraction of values in specified columns with NaN."""
    df = df.copy()
    for col in columns:
        if col not in df.columns:
            continue
        mask = np.random.random(len(df)) < pct
        df.loc[mask, col] = np.nan
    return df

def inject_duplicates(df: pd.DataFrame, pct: float = 0.04) -> pd.DataFrame:
    """Duplicate pct fraction of rows (exact copies)."""
    n = max(1, int(len(df) * pct))
    dup_rows = df.sample(n=n, replace=True, random_state=7)
    return pd.concat([df, dup_rows], ignore_index=True)

def inject_near_duplicates(df: pd.DataFrame, str_cols: list, pct: float = 0.02) -> pd.DataFrame:
    """Near-duplicates: copy rows and mangle string columns."""
    n = max(1, int(len(df) * pct))
    near_dups = df.sample(n=n, replace=True, random_state=13).copy()
    for col in str_cols:
        if col in near_dups.columns:
            near_dups[col] = near_dups[col].apply(
                lambda x: messy_string(str(x)) if pd.notna(x) else x
            )
    return pd.concat([df, near_dups], ignore_index=True)


# ─────────────────────────────────────────────
# TABLE 2 — DIMENSION: grid_assets.csv
# (Built first so we can reference its IDs in Fact table)
# ─────────────────────────────────────────────

print("Generating grid_assets.csv ...")

N_ASSETS = 1000
ASSET_TYPES = ["Substation", "Transformer", "Inverter", "Switchgear",
               "Circuit Breaker", "Power Meter", "Capacitor Bank", "Rectifier"]
MANUFACTURERS = ["Siemens", "ABB", "Schneider Electric", "GE Grid",
                 "Eaton", "Hitachi Energy", "Mitsubishi Electric", "Toshiba"]
STATUSES = ["Active", "Offline", "Maintenance", "Decommissioned", "Standby"]

asset_ids_clean = [f"ASSET-{str(i).zfill(5)}" for i in range(1, N_ASSETS + 1)]
# Reserve ~5% IDs that will appear in Fact table as orphaned keys (not saved here)
orphan_count = int(N_ASSETS * 0.05)
orphan_asset_ids = [f"ASSET-{str(i).zfill(5)}" for i in range(N_ASSETS + 1, N_ASSETS + orphan_count + 1)]

assets_df = pd.DataFrame({
    "asset_id": asset_ids_clean,
    "asset_name": [f"{random.choice(ASSET_TYPES)} {fake.bothify('##?').upper()}" for _ in range(N_ASSETS)],
    "asset_type": [random.choice(ASSET_TYPES) for _ in range(N_ASSETS)],
    "manufacturer": [random.choice(MANUFACTURERS) for _ in range(N_ASSETS)],
    "installation_date": [messy_date(random_date(datetime(2005, 1, 1), datetime(2022, 12, 31))) for _ in range(N_ASSETS)],
    "operational_status": [random.choice(STATUSES) for _ in range(N_ASSETS)],
    "rated_capacity_kva": [round(random.uniform(50, 5000), 2) for _ in range(N_ASSETS)],
    "last_inspection": [messy_date(random_date(datetime(2020, 1, 1), datetime(2024, 6, 30))) for _ in range(N_ASSETS)],
})

# Inject asset_name near-duplicates (same asset, different spelling)
assets_df = inject_near_duplicates(assets_df, str_cols=["asset_name", "asset_type", "manufacturer"], pct=0.03)
assets_df = inject_nulls(assets_df, ["manufacturer", "last_inspection", "rated_capacity_kva", "operational_status"], pct=0.11)

assets_df.to_csv(f"{OUTPUT_DIR}/grid_assets.csv", index=False)
print(f"  → {len(assets_df)} rows saved.")


# ─────────────────────────────────────────────
# TABLE 3 — DIMENSION: sensors_metadata.csv
# ─────────────────────────────────────────────

print("Generating sensors_metadata.csv ...")

N_SENSORS = 220
SENSOR_MODELS = ["SM-V200", "SM-V300", "PowerSense-X1", "GridEye-Pro",
                 "VoltTrack-9", "CurrentMon-5", "FreqGuard-7", "IoTGrid-A2"]
PARAMETERS = ["Voltage", "Current", "Power Factor", "Frequency",
              "Temperature", "Active Power", "Reactive Power", "Harmonics"]
FIRMWARE_VERSIONS = ["v1.0.3", "v1.2.1", "v2.0.0", "v2.3.5", "v3.1.0", "v3.4.2", "UNKNOWN"]

# Use 'sens_id' here (not 'sensor_id') — intentional name mismatch vs Fact table
sensor_ids = [f"SEN-{str(i).zfill(4)}" for i in range(1, N_SENSORS + 1)]
# Discontinued sensors: will still appear in Fact logs
discontinued_ids = [f"SEN-{str(i).zfill(4)}" for i in range(N_SENSORS + 1, N_SENSORS + 21)]

sensors_df = pd.DataFrame({
    "sens_id": sensor_ids,                               # ← intentional column name mismatch
    "sensor_model": [random.choice(SENSOR_MODELS) for _ in range(N_SENSORS)],
    "parameter_tracked": [random.choice(PARAMETERS) for _ in range(N_SENSORS)],
    "unit_price_usd": [round(random.uniform(80, 2500), 2) for _ in range(N_SENSORS)],
    "firmware_version": [random.choice(FIRMWARE_VERSIONS) for _ in range(N_SENSORS)],
    "active_flag": [messy_bool(random.random() > 0.15) for _ in range(N_SENSORS)],
    "launch_date": [messy_date(random_date(datetime(2010, 1, 1), datetime(2023, 6, 30))) for _ in range(N_SENSORS)],
    "calibration_interval_days": [random.choice([30, 60, 90, 180, 365, None]) for _ in range(N_SENSORS)],
})

# Append discontinued sensor stubs (minimal info — referenced in fact table)
disc_df = pd.DataFrame({
    "sens_id": discontinued_ids,
    "sensor_model": [random.choice(SENSOR_MODELS) for _ in range(len(discontinued_ids))],
    "parameter_tracked": [random.choice(PARAMETERS) for _ in range(len(discontinued_ids))],
    "unit_price_usd": [round(random.uniform(80, 800), 2) for _ in range(len(discontinued_ids))],
    "firmware_version": ["LEGACY" for _ in range(len(discontinued_ids))],
    "active_flag": ["NO" for _ in range(len(discontinued_ids))],    # All inactive
    "launch_date": [messy_date(random_date(datetime(2008, 1, 1), datetime(2015, 12, 31))) for _ in range(len(discontinued_ids))],
    "calibration_interval_days": [np.nan for _ in range(len(discontinued_ids))],
})

sensors_df = pd.concat([sensors_df, disc_df], ignore_index=True)
sensors_df = inject_duplicates(sensors_df, pct=0.04)
sensors_df = inject_nulls(sensors_df, ["unit_price_usd", "firmware_version", "calibration_interval_days"], pct=0.13)

sensors_df.to_csv(f"{OUTPUT_DIR}/sensors_metadata.csv", index=False)
print(f"  → {len(sensors_df)} rows saved.")


# ─────────────────────────────────────────────
# TABLE 4 — DIMENSION: grid_geography.csv
# ─────────────────────────────────────────────

print("Generating grid_geography.csv ...")

N_LOCATIONS = 100
# (zone, region, country) — some combos will be deliberately mismatched
VALID_COMBOS = [
    ("Zone-A", "North", "Bangladesh"),
    ("Zone-B", "South", "Bangladesh"),
    ("Zone-C", "East", "Bangladesh"),
    ("Zone-D", "West", "Bangladesh"),
    ("Zone-E", "Central", "India"),
    ("Zone-F", "North", "India"),
    ("Zone-G", "South", "India"),
    ("Zone-H", "East", "Nepal"),
    ("Zone-I", "West", "Sri Lanka"),
    ("Zone-J", "Central", "Pakistan"),
]
STATES = {
    "Bangladesh": ["Dhaka", "Chittagong", "Sylhet", "Rajshahi", "Khulna", "Barisal", "Rangpur"],
    "India": ["West Bengal", "Assam", "Tripura", "Bihar", "Odisha", "Maharashtra", "Tamil Nadu"],
    "Nepal": ["Bagmati", "Gandaki", "Lumbini", "Koshi"],
    "Sri Lanka": ["Western", "Central", "Southern", "Northern"],
    "Pakistan": ["Punjab", "Sindh", "KPK", "Balochistan"],
}

location_ids = [f"LOC-{str(i).zfill(4)}" for i in range(1, N_LOCATIONS + 1)]
zones, regions, countries, states_list, postals = [], [], [], [], []

for i in range(N_LOCATIONS):
    z, r, c = random.choice(VALID_COMBOS)
    # Inject mismatched zone/region for ~8% of rows
    if random.random() < 0.08:
        wrong_combo = random.choice([x for x in VALID_COMBOS if x != (z, r, c)])
        r = wrong_combo[1]   # swap region only — zone/country stay, creating mismatch
    zones.append(messy_string(z) if random.random() < 0.3 else z)
    regions.append(messy_string(r) if random.random() < 0.3 else r)
    countries.append(messy_string(c) if random.random() < 0.35 else c)
    states_list.append(messy_string(random.choice(STATES.get(c, ["Unknown"]))))
    postals.append(fake.bothify("####-??").upper())

geo_df = pd.DataFrame({
    "location_id": location_ids,
    "grid_zone": zones,
    "state_province": states_list,
    "region": regions,
    "country": countries,
    "grid_postal_code": postals,
    "substation_count": [random.randint(1, 25) for _ in range(N_LOCATIONS)],
    "grid_voltage_level_kv": [random.choice([11, 33, 66, 132, 230, 400]) for _ in range(N_LOCATIONS)],
})

geo_df = inject_duplicates(geo_df, pct=0.03)
geo_df = inject_nulls(geo_df, ["state_province", "grid_postal_code", "substation_count"], pct=0.10)

geo_df.to_csv(f"{OUTPUT_DIR}/grid_geography.csv", index=False)
print(f"  → {len(geo_df)} rows saved.")


# ─────────────────────────────────────────────
# TABLE 5 — LOOKUP: maintenance_operators.csv
# ─────────────────────────────────────────────

print("Generating maintenance_operators.csv ...")

N_OPERATORS = 75
TEAMS = ["Alpha-Team", "Beta-Team", "Gamma-Team", "Delta-Team", "Emergency-Response"]
# 'op_id' intentional mismatch vs 'operator_id' used in Fact table
operator_ids = [f"OPR-{str(i).zfill(3)}" for i in range(1, N_OPERATORS + 1)]

operators_df = pd.DataFrame({
    "op_id": operator_ids,                              # ← intentional column name mismatch
    "operator_name": [fake.name() for _ in range(N_OPERATORS)],
    "maintenance_team": [random.choice(TEAMS) for _ in range(N_OPERATORS)],
    "team_lead": [fake.name() for _ in range(N_OPERATORS)],
    "hire_date": [messy_date(random_date(datetime(2000, 1, 1), datetime(2022, 12, 31))) for _ in range(N_OPERATORS)],
    "certification_active": [messy_bool(random.random() > 0.20) for _ in range(N_OPERATORS)],
    "years_experience": [random.randint(1, 25) for _ in range(N_OPERATORS)],
    "contact_email": [fake.email() for _ in range(N_OPERATORS)],
})

# Near-duplicates: same operator, name casing changed
operators_df = inject_near_duplicates(operators_df, str_cols=["operator_name", "maintenance_team"], pct=0.04)
operators_df = inject_nulls(operators_df, ["team_lead", "certification_active", "contact_email"], pct=0.12)

operators_df.to_csv(f"{OUTPUT_DIR}/maintenance_operators.csv", index=False)
print(f"  → {len(operators_df)} rows saved.")


# ─────────────────────────────────────────────
# TABLE 1 — FACT: grid_sensor_logs.csv
# ─────────────────────────────────────────────

print("Generating grid_sensor_logs.csv  (5,000+ rows) ...")

N_LOGS = 5500
START_DT = datetime(2022, 6, 1)
END_DT   = datetime(2024, 8, 31)

# Pull valid IDs from dimension tables
valid_sensor_ids  = sensor_ids                   # from sensors_metadata (sans discontinued subset)
valid_asset_ids   = asset_ids_clean
valid_location_ids = location_ids
valid_operator_ids = operator_ids

# ~6% of FK references point to NON-EXISTENT dimension records (orphaned / bad FKs)
def sample_with_orphans(valid_pool, orphan_pool, n, orphan_pct=0.06):
    vals = []
    for _ in range(n):
        if random.random() < orphan_pct:
            vals.append(random.choice(orphan_pool))
        else:
            vals.append(random.choice(valid_pool))
    return vals

orphan_sensor_ids   = discontinued_ids + [f"SEN-{str(i).zfill(4)}" for i in range(N_SENSORS+21, N_SENSORS+31)]
orphan_asset_ids_fk = orphan_asset_ids
orphan_loc_ids      = [f"LOC-{str(i).zfill(4)}" for i in range(N_LOCATIONS+1, N_LOCATIONS+11)]
orphan_op_ids       = [f"OPR-{str(i).zfill(3)}" for i in range(N_OPERATORS+1, N_OPERATORS+6)]

# Generate timestamps spanning 24+ months
timestamps = [random_date(START_DT, END_DT) for _ in range(N_LOGS)]
timestamps.sort()

# Normal ranges
voltage_norm    = np.random.normal(230, 15, N_LOGS).clip(180, 280)
current_norm    = np.random.normal(50,  10, N_LOGS).clip(5, 120)
pf_norm         = np.random.uniform(0.75, 1.0, N_LOGS)
frequency_norm  = np.random.normal(50, 0.3, N_LOGS).clip(48, 52)

# Inject outlier anomalies in ~3% of rows
outlier_mask = np.random.random(N_LOGS) < 0.03
voltage_v   = np.where(outlier_mask, np.random.choice([-9999, 0, 999, 1500], N_LOGS), voltage_norm)
outlier_mask2 = np.random.random(N_LOGS) < 0.025
frequency_hz = np.where(outlier_mask2, np.random.choice([0, 999, -1, 75], N_LOGS), frequency_norm)
outlier_mask3 = np.random.random(N_LOGS) < 0.02
current_a    = np.where(outlier_mask3, np.random.choice([-500, 9999, 0], N_LOGS), current_norm)
power_factor = np.where(np.random.random(N_LOGS) < 0.02,
                        np.random.choice([-0.5, 1.8, 99], N_LOGS), pf_norm)

EVENT_TYPES = ["Normal", "Fault", "Overload", "Undervoltage", "Overvoltage",
               "Frequency Deviation", "Maintenance", "Outage", "Load Shedding"]
LOAD_ZONES  = ["Residential", "Commercial", "Industrial", "Agricultural", "Critical Infrastructure"]

logs_df = pd.DataFrame({
    "log_id":         [f"LOG-{str(i).zfill(7)}" for i in range(1, N_LOGS + 1)],
    "timestamp":      [t.strftime("%Y-%m-%d %H:%M:%S") for t in timestamps],
    "sensor_id":      sample_with_orphans(valid_sensor_ids, orphan_sensor_ids, N_LOGS),   # matches sensors_metadata.sens_id (requires mapping)
    "asset_id":       sample_with_orphans(valid_asset_ids, orphan_asset_ids_fk, N_LOGS),
    "location_id":    sample_with_orphans(valid_location_ids, orphan_loc_ids, N_LOGS),
    "operator_id":    sample_with_orphans(valid_operator_ids, orphan_op_ids, N_LOGS),     # matches maintenance_operators.op_id
    "voltage_v":      np.round(voltage_v, 3),
    "current_a":      np.round(current_a, 3),
    "power_factor":   np.round(power_factor, 4),
    "frequency_hz":   np.round(frequency_hz, 3),
    "ambient_temp_c": np.round(np.random.normal(35, 8, N_LOGS).clip(-5, 55), 1),
    "load_zone":      [random.choice(LOAD_ZONES) for _ in range(N_LOGS)],
    "event_type":     [random.choice(EVENT_TYPES) for _ in range(N_LOGS)],
    "reading_quality": [random.choice(["GOOD", "SUSPECT", "BAD", "MISSING", "good", "Good"]) for _ in range(N_LOGS)],
})

# Business rule: current_a should be NaN when status is effectively Offline
# Simulate by nulling current_a where event_type is 'Outage'
outage_idx = logs_df[logs_df["event_type"] == "Outage"].index
logs_df.loc[outage_idx, "current_a"] = np.nan

# Generic null injection across key measurement columns
logs_df = inject_nulls(logs_df, ["current_a", "power_factor", "ambient_temp_c", "load_zone"], pct=0.12)

# Exact duplicate rows
logs_df = inject_duplicates(logs_df, pct=0.04)

# Near-duplicates: same log, different string casing in categorical columns
logs_df = inject_near_duplicates(logs_df, str_cols=["event_type", "load_zone", "reading_quality"], pct=0.015)

# Shuffle final dataframe
logs_df = logs_df.sample(frac=1, random_state=99).reset_index(drop=True)

logs_df.to_csv(f"{OUTPUT_DIR}/grid_sensor_logs.csv", index=False)
print(f"  → {len(logs_df)} rows saved.")

# ─────────────────────────────────────────────
# SUMMARY
# ─────────────────────────────────────────────

print("\n" + "="*55)
print("  DATASET GENERATION COMPLETE")
print("="*55)
files = [
    ("grid_sensor_logs.csv",     "Fact table — sensor readings"),
    ("grid_assets.csv",          "Dim — industrial assets"),
    ("sensors_metadata.csv",     "Dim — sensor metadata"),
    ("grid_geography.csv",       "Dim — grid locations"),
    ("maintenance_operators.csv","Lookup — operators"),
]
for fname, desc in files:
    path = f"{OUTPUT_DIR}/{fname}"
    df = pd.read_csv(path)
    print(f"  {fname:<32} {len(df):>5} rows  | {desc}")

print(f"\n  Output folder: ./{OUTPUT_DIR}/")
print("="*55)