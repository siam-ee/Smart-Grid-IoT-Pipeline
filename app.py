import streamlit as st
import pandas as pd

# Set up the web page title
st.set_page_config(page_title="Industrial IoT Smart Grid Dashboard", layout="wide")

st.title("⚡ Industrial IoT Smart Grid Performance Analytics")
st.markdown("This dashboard displays data processed through an automated Python data-cleaning pipeline.")

# Load the clean dataset you just generated
@st.cache_data
def load_data():
    return pd.read_csv("grid_raw_data/cleaned_grid_master.csv")

df = load_data()

# --- SIDEBAR FILTERS ---
st.sidebar.header("Grid Controls")

# 1. Zone Filter
selected_zone = st.sidebar.selectbox("Select Grid Zone:", options=["All"] + list(df['grid_zone'].unique()))

# Apply Zone Filter first
if selected_zone != "All":
    df_filtered = df[df['grid_zone'] == selected_zone]
else:
    df_filtered = df

# 2. NEW: ANOMALY FILTER
# Let's give operators a dropdown to view safe operations or grid alerts
st.sidebar.markdown("---")
st.sidebar.header("Health Status")
health_filter = st.sidebar.selectbox(
    "Filter Asset Health:",
    options=["Show All", "Alerts Only (Anomalies)", "Normal Operation Only"]
)

# Engineering Logic: Define what an "Alert" means based on grid deviations
# True normal grid voltage is 230V and frequency is 50Hz. Let's flag tight tolerances:
voltage_deviation = (df_filtered['voltage_v'] < 210) | (df_filtered['voltage_v'] > 250)
frequency_deviation = (df_filtered['frequency_hz'] < 49.5) | (df_filtered['frequency_hz'] > 50.5)
is_anomaly = voltage_deviation | frequency_deviation

if health_filter == "Alerts Only (Anomalies)":
    df_filtered = df_filtered[is_anomaly]
elif health_filter == "Normal Operation Only":
    df_filtered = df_filtered[~is_anomaly] # The '~' symbol means 'NOT' in pandas

# --- METRIC CARDS ---
st.markdown("### Core Grid Operational KPIs")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(label="Total Processed Logs", value=f"{len(df_filtered):,}")
with col2:
    # Use .mean() safely, handle empty filtered states with a fallback if 0 lines match
    avg_v = df_filtered['voltage_v'].mean() if len(df_filtered) > 0 else 0
    st.metric(label="Avg Operating Voltage", value=f"{avg_v:.2f} V")
with col3:
    avg_i = df_filtered['current_a'].mean() if len(df_filtered) > 0 else 0
    st.metric(label="Avg Current Load", value=f"{avg_i:.2f} A")
with col4:
    total_p = df_filtered['calculated_power_kw'].sum() if len(df_filtered) > 0 else 0
    st.metric(label="Total Generated Power", value=f"{total_p:,.2f} kW")

st.markdown("---")

# --- DATA CHARTS ---
if len(df_filtered) > 0:
    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("### Power Consumption by Load Zone")
        zone_power = df_filtered.groupby("load_zone")["calculated_power_kw"].sum().reset_index()
        st.bar_chart(data=zone_power, x="load_zone", y="calculated_power_kw")

    with col_right:
        st.markdown("### Equipment Type Breakdown")
        asset_counts = df_filtered['asset_type'].value_counts()
        st.bar_chart(asset_counts)
else:
    st.warning("⚠️ No records match the current filter criteria. The selected grid sector is perfectly stable!")

# --- RAW DATA VIEW ---
st.markdown("### Cleaned Production Data (Live View)")
st.dataframe(df_filtered[['log_id', 'asset_name', 'grid_zone', 'voltage_v', 'frequency_hz', 'calculated_power_kw']].head(100))