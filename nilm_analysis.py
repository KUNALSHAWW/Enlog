"""
NILM (Non-Intrusive Load Monitoring) Analysis Script
=====================================================
Analyses IoT smart-meter data from for_assign.xlsx
Handles burst-sampled data, extracts features, and produces a load-profile plot.
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")  # non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from pathlib import Path

# ──────────────────────────────────────────────────────────────
# Phase 1 – Data Preparation
# ──────────────────────────────────────────────────────────────

DATA_FILE = Path(__file__).parent / "for_assign.xlsx"
PLOT_FILE = Path(__file__).parent / "ac_load_profile.png"

# 1. Load
df = pd.read_excel(DATA_FILE)
print(f"Loaded {len(df)} raw rows  |  Columns: {df.columns.tolist()}")

# 2. Convert device_timestamp (ms epoch) → IST datetime
df["datetime_ist"] = pd.to_datetime(df["device_timestamp"], unit="ms", utc=True) \
                       .dt.tz_convert("Asia/Kolkata")

# 3. Aggregate burst data  -  mean voltage/current  +  max current (inrush)
agg = df.groupby("device_timestamp").agg(
    voltage_mean=("voltage", "mean"),
    current_mean=("current", "mean"),
    current_max=("current", "max"),        # preserve inrush spike
    current_min=("current", "min"),
    voltage_max=("voltage", "max"),
    n_samples=("current", "size"),
).reset_index()

agg["datetime_ist"] = pd.to_datetime(agg["device_timestamp"], unit="ms", utc=True) \
                        .dt.tz_convert("Asia/Kolkata")

# 4. Power columns
agg["power_mean_W"] = agg["voltage_mean"] * agg["current_mean"]
agg["power_max_W"]  = agg["voltage_max"]  * agg["current_max"]

agg = agg.sort_values("datetime_ist").reset_index(drop=True)

print(f"After burst aggregation: {len(agg)} unique timestamps "
      f"(~{agg['n_samples'].median():.0f} samples per burst)")
print(f"Time span: {agg['datetime_ist'].iloc[0]}  →  {agg['datetime_ist'].iloc[-1]}")
print()

# ──────────────────────────────────────────────────────────────
# Phase 2 – Visualization
# ──────────────────────────────────────────────────────────────

fig, axes = plt.subplots(3, 1, figsize=(16, 12), sharex=True)

# --- Current (mean + max overlay) ---
ax1 = axes[0]
ax1.plot(agg["datetime_ist"], agg["current_mean"], linewidth=0.9,
         color="#1f77b4", label="Mean current (burst avg)")
ax1.scatter(agg["datetime_ist"], agg["current_max"], s=6, alpha=0.4,
            color="red", label="Max current (inrush preserved)")
ax1.set_ylabel("Current (A)")
ax1.set_title("AC Load Profile – Smart-Meter Data (IST)", fontsize=14, fontweight="bold")
ax1.legend(loc="upper right")
ax1.grid(True, alpha=0.3)

# --- Power (mean) ---
ax2 = axes[1]
ax2.fill_between(agg["datetime_ist"], agg["power_mean_W"], alpha=0.35, color="#2ca02c")
ax2.plot(agg["datetime_ist"], agg["power_mean_W"], linewidth=0.9, color="#2ca02c")
ax2.set_ylabel("Power (W)")
ax2.set_title("Apparent Power (V × I, burst mean)", fontsize=12)
ax2.grid(True, alpha=0.3)

# --- Voltage ---
ax3 = axes[2]
ax3.plot(agg["datetime_ist"], agg["voltage_mean"], linewidth=0.9, color="#ff7f0e")
ax3.set_ylabel("Voltage (V)")
ax3.set_xlabel("Time (IST)")
ax3.set_title("Supply Voltage (burst mean)", fontsize=12)
ax3.grid(True, alpha=0.3)

for ax in axes:
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=agg["datetime_ist"].dt.tz))
    ax.xaxis.set_major_locator(mdates.HourLocator(interval=2))
    plt.setp(ax.xaxis.get_majorticklabels(), rotation=30, ha="right")

fig.tight_layout()
fig.savefig(PLOT_FILE, dpi=150, bbox_inches="tight")
print(f"✅  Plot saved → {PLOT_FILE}")
print()

# ──────────────────────────────────────────────────────────────
# Phase 2 – Feature Extraction & Key Metrics
# ──────────────────────────────────────────────────────────────

# Define "High Load" threshold  –  use a simple current threshold.
# Standby current is ~0.03-0.09 A; active compressor draws several amps.
# We'll use a robust approach: separate into clusters with a threshold.

# Quick histogram look to pick threshold
q10 = agg["current_mean"].quantile(0.10)
q90 = agg["current_mean"].quantile(0.90)

# Adaptive threshold: midpoint between standby median and active median
standby_mask = agg["current_mean"] < 1.0  # initial rough cut
active_mask  = agg["current_mean"] >= 1.0

if active_mask.sum() == 0:
    # fallback: use median
    THRESHOLD_A = agg["current_mean"].median()
else:
    standby_med = agg.loc[standby_mask, "current_mean"].median()
    active_med  = agg.loc[active_mask, "current_mean"].median()
    THRESHOLD_A = (standby_med + active_med) / 2

print(f"{'='*60}")
print(f"  KEY METRICS  (High-load threshold = {THRESHOLD_A:.2f} A)")
print(f"{'='*60}")

# ── 1. Baseline / Standby ──
standby = agg[agg["current_mean"] < THRESHOLD_A]
standby_current = standby["current_mean"].median()
standby_power   = standby["power_mean_W"].median()
print(f"\n🔌 STANDBY (baseline)")
print(f"   Median current : {standby_current:.3f} A")
print(f"   Median power   : {standby_power:.2f} W")
print(f"   Count          : {len(standby)} readings")

# ── 2. Maximum Inrush Spike ──
inrush_idx = agg["current_max"].idxmax()
inrush_row = agg.loc[inrush_idx]
print(f"\n⚡ INRUSH SPIKE (max observed)")
print(f"   Max current    : {inrush_row['current_max']:.2f} A")
print(f"   Power at spike : {inrush_row['power_max_W']:.1f} W")
print(f"   Timestamp      : {inrush_row['datetime_ist']}")

# ── 3. Active / High-Load Phase ──
active = agg[agg["current_mean"] >= THRESHOLD_A]
active_current_median = active["current_mean"].median()
active_power_median   = active["power_mean_W"].median()
print(f"\n🏋️ ACTIVE / HIGH-LOAD PHASE")
print(f"   Median current : {active_current_median:.2f} A")
print(f"   Median power   : {active_power_median:.1f} W")
print(f"   Mean current   : {active['current_mean'].mean():.2f} A")
print(f"   Mean power     : {active['power_mean_W'].mean():.1f} W")
print(f"   Count          : {len(active)} readings")

# ── 4. Longest Continuous High-Load Cycle ──
agg["is_active"] = (agg["current_mean"] >= THRESHOLD_A).astype(int)
# Identify contiguous groups
agg["state_change"] = agg["is_active"].diff().fillna(0).abs().cumsum()

cycles = []
for gid, grp in agg.groupby("state_change"):
    if grp["is_active"].iloc[0] == 1:
        start = grp["datetime_ist"].iloc[0]
        end   = grp["datetime_ist"].iloc[-1]
        dur   = (end - start).total_seconds()
        cycles.append({"start": start, "end": end, "duration_s": dur, "n_points": len(grp)})

if cycles:
    cycles_df = pd.DataFrame(cycles).sort_values("duration_s", ascending=False)
    longest = cycles_df.iloc[0]
    dur_min = longest["duration_s"] / 60
    dur_hr  = longest["duration_s"] / 3600
    print(f"\n⏱️  LONGEST CONTINUOUS HIGH-LOAD CYCLE")
    print(f"   Duration       : {dur_min:.1f} min  ({dur_hr:.2f} hr)")
    print(f"   Start          : {longest['start']}")
    print(f"   End            : {longest['end']}")
    print(f"   Data points    : {int(longest['n_points'])}")
    print(f"\n📊 ALL HIGH-LOAD CYCLES (sorted by duration):")
    for i, row in cycles_df.iterrows():
        print(f"   • {row['duration_s']/60:.1f} min  "
              f"({row['start'].strftime('%H:%M')} → {row['end'].strftime('%H:%M')})  "
              f"[{int(row['n_points'])} pts]")
else:
    print("\n⚠️  No high-load cycles detected.")

# ── Summary Table ──
print(f"\n{'='*60}")
print(f"  SUMMARY")
print(f"{'='*60}")
total_time_h = (agg["datetime_ist"].iloc[-1] - agg["datetime_ist"].iloc[0]).total_seconds() / 3600
active_time_h = sum(c["duration_s"] for c in cycles) / 3600 if cycles else 0
energy_kwh = (agg["power_mean_W"].mean() * total_time_h) / 1000

print(f"   Total monitoring period : {total_time_h:.2f} hours")
print(f"   Active (compressor ON)  : {active_time_h:.2f} hours ({active_time_h/total_time_h*100:.1f}%)")
print(f"   Estimated energy used   : {energy_kwh:.2f} kWh (approx)")
print(f"   Avg voltage             : {agg['voltage_mean'].mean():.1f} V")
print(f"{'='*60}")
