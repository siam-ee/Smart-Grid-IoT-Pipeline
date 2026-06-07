# ⚡ Industrial IoT Smart Grid Data Pipeline & Analytics

A professional, end-to-end data engineering pipeline and interactive operational dashboard built to process, clean, and analyze high-stakes sensor telemetry from an industrial smart power grid. 

This project simulates a real-world industrial IoT ecosystem, converting chaotic, corrupted sensor logs into clean, schema-aligned relational tables, computing real-time power metrics, and serving diagnostic telemetry to grid operators.

---

## 🗺️ System Architecture & Data Model

The project implements a classic **Star Schema Relational Model** optimized for rapid analytical queries. It ties high-frequency operational telemetry back to corporate and hardware metadata.

* **Central Fact Table:** `grid_sensor_logs` (Contains over 5,500 raw time-series rows spanning 24+ months of grid voltage, current, and frequency logs).
* **Asset Dimension:** `grid_assets` (Tracks physical infrastructure properties including transformers, substations, inverters, and their rated capacities).
* **Hardware Metadata Dimension:** `sensors_metadata` (Manages active sensor properties, model series, tracking parameters, and calibration intervals).
* **Spatial Zone Dimension:** `grid_geography` (Maps grid nodes across geographic regions, regional states, and distinct electrical voltage levels).
* **Operations Lookup Bridge:** `maintenance_operators` (Links maintenance teams, operational certifications, and technicians back to specific log event dispatches).

---

## 🛠️ Data Quality Challenges Resolved

Real industrial environments suffer from communication drops, faulty hardware calibration, and configuration errors. The core data pipeline programmatically handles and rectifies the following live anomalies:

### 🔍 1. Structural Cleansing & Normalization
* **De-duplication:** Identified and dropped over 200 exact duplicate log fragments caused by transmission loops.
* **Text Normalization:** Resolved split-categorical inflation errors (e.g., merging mismatched cases like `AGRICULTURAL`, `Agricultural`, and `agricultural` into unified attributes via string stripping and casing standardization).
* **Format Alignment:** Standardized heterogeneous date signatures (e.g., mixed `YYYY-MM-DD` and `MM/DD/YYYY`) and boolean states (`YES`/`no`/`1`/`0`) into clean ISO-compliant datatypes.

### ⚠️ 2. Advanced Outlier & Anomaly Mitigation
* **Glitched Outliers:** Scanned and neutralized critical sensor corruption events (such as grid voltage readings spiking to impossible extremes like `-9999V` or `1500V` and frequency sync slips outside the standard operating margin).
* **Data Imputation:** Handled structural missingness caused by hardware outages (e.g., 1,200+ blank load current entries safely imputed using statistical grid baselines).

### 🧩 3. Relational Mapping & Key Reconciliation
* **Schema Alignment:** Resolved asymmetric join-key naming architecture between the logs table (`sensor_id`) and the sensor profile parameters (`sens_id`) using advanced relational mapping.

---

## 📈 Engineering Transformations & KPIs

Beyond structural cleanup, the pipeline drives real-time domain calculations using standard electrical engineering principles:

* **Active Power Computation:** Dynamically calculates three-phase equivalent active power loading across the network:
  $$P_{\text{kW}} = \frac{V \times I \times \text{Power Factor}}{1000}$$
* **Asset Health Monitoring:** Flags tight operational tolerance breaches. If grid voltage drops below $210\text{V}$, exceeds $250\text{V}$, or frequency slips outside $49.5\text{Hz} - 50.5\text{Hz}$, the line is isolated and routed into a dedicated **Real-Time Operator Alert Feed**.
