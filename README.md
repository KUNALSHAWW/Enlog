# NILM Analysis – Non-Intrusive Load Monitoring

A Python-based **Non-Intrusive Load Monitoring (NILM)** analysis tool that processes IoT smart-meter data to extract appliance load profiles, identify operating cycles, and estimate energy consumption patterns.

## 📋 Overview

This project analyzes burst-sampled smart-meter data from IoT devices to:

- **Aggregate high-frequency burst data** into meaningful time-series metrics
- **Extract key load characteristics** including standby power, active power, and inrush spikes
- **Identify appliance cycles** (ON/OFF patterns) and calculate cycle durations
- **Visualize load profiles** across voltage, current, and apparent power
- **Estimate energy consumption** over monitoring periods

### Use Case
Ideal for monitoring AC compressors, refrigerators, pumps, and other variable-load appliances where distinguishing between standby and active phases is critical for energy auditing and anomaly detection.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Required packages: `pandas`, `numpy`, `matplotlib`

### Installation

```bash
# Clone the repository
git clone <your-repo-url>
cd Enlog

# Install dependencies
pip install pandas numpy matplotlib openpyxl
```

### Running the Analysis

```bash
python nilm_analysis.py
```

**Outputs:**
- `ac_load_profile.png` – Multi-panel visualization (current, power, voltage)
- Console report with key metrics and cycle analysis

---

## 📊 Features

### 1. **Data Preparation**
- Loads burst-sampled smart-meter data from `for_assign.xlsx`
- Converts Unix timestamps (milliseconds) to IST (Indian Standard Time)
- Aggregates multiple samples per burst with statistics:
  - Mean/max current and voltage
  - Mean/max power (apparent: V × I)
  - Sample count per burst

### 2. **Baseline & Standby Analysis**
- Detects standby (baseline) current automatically
- Separates low-load (standby) from high-load (active) phases
- Reports median and mean values for each state

### 3. **Inrush Detection**
- Captures maximum current spike across entire dataset
- Useful for motor soft-starters and compressor analysis
- Preserved in aggregated data for transient analysis

### 4. **Cycle Analysis**
- Identifies contiguous high-load operating cycles
- Calculates duration, start/end times, and data point counts
- Ranks all cycles by duration for pattern analysis
- Useful for detecting compressor cycling and runtime patterns

### 5. **Energy Estimation**
- Calculates total monitoring period duration
- Estimates active runtime percentage
- Rough energy consumption calculation (kWh)

### 6. **Visualization**
Three-panel plot (time-synchronized):
1. **Current**: Mean current with inrush overlay (red scatter)
2. **Apparent Power**: V × I (filled area + line)
3. **Supply Voltage**: Burst-averaged voltage

---

## 📈 Example Output

```
============================================================
  KEY METRICS  (High-load threshold = 1.50 A)
============================================================

🔌 STANDBY (baseline)
   Median current : 0.045 A
   Median power   : 10.23 W
   Count          : 285 readings

⚡ INRUSH SPIKE (max observed)
   Max current    : 8.34 A
   Power at spike : 1523.6 W
   Timestamp      : 2024-03-15 14:32:15+05:30

🏋️ ACTIVE / HIGH-LOAD PHASE
   Median current : 3.42 A
   Median power   : 780.5 W
   Mean current   : 3.51 A
   Mean power     : 798.3 W
   Count          : 156 readings

⏱️  LONGEST CONTINUOUS HIGH-LOAD CYCLE
   Duration       : 18.5 min  (0.31 hr)
   Start          : 2024-03-15 14:32:30
   End            : 2024-03-15 14:51:00
   Data points    : 42

============================================================
  SUMMARY
============================================================
   Total monitoring period : 24.50 hours
   Active (compressor ON)  : 8.75 hours (35.7%)
   Estimated energy used   : 18.42 kWh (approx)
   Avg voltage             : 232.4 V
============================================================
```

---

## 🔧 How It Works

### Data Flow

```
for_assign.xlsx (raw burst data)
        ↓
   Parse & convert timestamps
        ↓
   Group by burst interval
        ↓
   Aggregate statistics (min/mean/max)
        ↓
   Calculate power (V × I)
        ↓
   ┌─────────────────────────────────┐
   │  Feature Extraction & Analysis   │
   ├─────────────────────────────────┤
   │ • Baseline detection            │
   │ • Threshold-based state machine │
   │ • Cycle detection & ranking     │
   │ • Energy estimation             │
   └─────────────────────────────────┘
        ↓
   ┌──────────────────────────────────┐
   │  Output                          │
   ├──────────────────────────────────┤
   │ • ac_load_profile.png (3 panels) │
   │ • Console metrics report         │
   └──────────────────────────────────┘
```

### Key Algorithms

**Adaptive Threshold Detection:**
- Separates standby and active phases automatically
- Threshold = (standby_median + active_median) / 2
- Fallback to overall median if no clear separation

**Cycle Identification:**
- Uses cumulative state-change counter
- Groups contiguous high-load periods
- Calculates duration and characteristics per cycle

---

## 📁 Input Data Format

`for_assign.xlsx` should contain columns:
- `device_timestamp` (Unix milliseconds)
- `voltage` (volts, RMS)
- `current` (amps, RMS)
- Optional: `device_id`, `phase`, etc.

**Example:**
| device_timestamp | voltage | current |
|------------------|---------|---------|
| 1710486735000    | 232.5   | 0.045   |
| 1710486735100    | 232.3   | 0.048   |
| 1710486735200    | 232.6   | 8.34    |

---

## 🎯 Interpretation Guide

### Understanding the Metrics

| Metric | Meaning | Typical Range |
|--------|---------|---------------|
| **Standby Current** | Baseline draw when OFF | 0.01–0.15 A |
| **Active Current** | Typical operating draw | 1–10 A |
| **Inrush Spike** | Peak transient current | 2–20 A |
| **Duty Cycle** | % time in high-load state | 10–80% |

### Warnings & Flags

- ⚠️ **Low inrush detection?** → Likely a resistive/heating load (not a motor)
- ⚠️ **High standby power?** → Possible phantom load or soft-start circuit
- ⚠️ **No cycles detected?** → Appliance may be stuck in one state

---

## 🛠 Customization

Edit the threshold in `nilm_analysis.py`:

```python
# Line ~120: Manual threshold override
THRESHOLD_A = 1.5  # Set custom threshold in Amps
```

Adjust for different appliances:
- **Compressor/AC**: 1.0–3.0 A
- **Heating element**: 5–15 A
- **Pump**: 0.5–2.0 A
- **Lighting**: 0.1–0.5 A

---

## 📚 References

- **NILM Overview**: Knottenbelt & Liao (2014) – "Exploring causality in smart meter data"
- **Smart Meter Data**: IEC 61557 (AC power measurement)
- **Load Profiling**: ASHRAE 90.1 (baseline definitions)

---

## 📝 Project Context

This analysis was developed as part of an **ML Internship Assignment** focused on:
- IoT data processing and aggregation
- Time-series feature extraction
- Appliance load profiling and anomaly detection
- Energy consumption estimation

---

## 📄 License

This project is provided as-is for educational and research purposes.

---

## 🤝 Contributing

For improvements, bug reports, or feature requests, please open an issue or submit a pull request.

---

**Last Updated:** March 2025  
**Python Version:** 3.8+  
**Status:** Active
