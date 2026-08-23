"""
Phase 1: Synthetic data generation for SURECast.
Run this script once to create the CSV files.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random

np.random.seed(42)
random.seed(42)

# ── 1. Synthetic daily demand (5 years) ─────────────────────────────────────

def generate_demand(sku_id: str, base: float, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2019-01-01", "2023-12-31", freq="D")
    n = len(dates)

    # Weekly seasonality (peak Mon-Wed, trough Sat-Sun)
    day_of_week = np.array([d.weekday() for d in dates])
    weekly = 1 + 0.15 * np.cos(2 * np.pi * day_of_week / 7)

    # Yearly seasonality (peak Q4)
    day_of_year = np.array([d.timetuple().tm_yday for d in dates])
    yearly = 1 + 0.20 * np.sin(2 * np.pi * (day_of_year - 60) / 365)

    # Slight upward trend
    trend = 1 + 0.0001 * np.arange(n)

    # Random noise
    noise = rng.normal(1.0, 0.08, n)

    demand = base * trend * weekly * yearly * noise
    demand = np.clip(demand, 0, None).round(1)

    return pd.DataFrame({"date": dates, "sku": sku_id, "demand": demand})


skus = [
    ("SKU-001", 200),
    ("SKU-002", 350),
    ("SKU-003", 120),
    ("SKU-004", 500),
    ("SKU-005", 80),
]

frames = [generate_demand(sid, base, i) for i, (sid, base) in enumerate(skus)]
demand_df = pd.concat(frames, ignore_index=True)
demand_df.to_csv("data/synthetic_demand.csv", index=False)
print(f"Demand records: {len(demand_df):,}")

# ── 2. Historical disruptions (20 events) ───────────────────────────────────

disruptions = [
    {
        "id": "D001",
        "date": "2019-03-15",
        "type": "supplier_failure",
        "sku": "SKU-001",
        "magnitude": 0.7,
        "description": "Primary supplier factory fire caused 70% supply reduction for 3 weeks.",
        "impact_pct": -35,
        "recovery_days": 21,
        "recovery_type": "gradual",
        "residual_shift": -0.05,
        "outcome_summary": "Demand spiked initially as buyers panic-bought; supply recovered after 21 days with 5% permanent supplier diversification.",
    },
    {
        "id": "D002",
        "date": "2019-07-01",
        "type": "demand_spike",
        "sku": "SKU-002",
        "magnitude": 1.5,
        "description": "Viral social media campaign drove 50% demand surge for SKU-002.",
        "impact_pct": 50,
        "recovery_days": 14,
        "recovery_type": "sharp",
        "residual_shift": 0.10,
        "outcome_summary": "Demand surged 50% for 2 weeks; settled 10% above baseline due to new customer acquisition.",
    },
    {
        "id": "D003",
        "date": "2019-11-20",
        "type": "logistics_disruption",
        "sku": "SKU-003",
        "magnitude": 0.5,
        "description": "Port strike halved inbound shipments for SKU-003 for 10 days.",
        "impact_pct": -20,
        "recovery_days": 10,
        "recovery_type": "sharp",
        "residual_shift": 0.0,
        "outcome_summary": "Short-term stockout risk; alternative routing resolved in 10 days with no permanent demand shift.",
    },
    {
        "id": "D004",
        "date": "2020-01-25",
        "type": "demand_drop",
        "sku": "SKU-004",
        "magnitude": 0.6,
        "description": "Competitor launched substitute product causing 40% demand erosion.",
        "impact_pct": -40,
        "recovery_days": 60,
        "recovery_type": "gradual",
        "residual_shift": -0.15,
        "outcome_summary": "Sustained demand loss over 60 days; permanent 15% baseline reduction after price repositioning.",
    },
    {
        "id": "D005",
        "date": "2020-03-10",
        "type": "demand_spike",
        "sku": "SKU-005",
        "magnitude": 2.0,
        "description": "Pandemic-driven panic buying doubled demand for SKU-005 household essentials.",
        "impact_pct": 100,
        "recovery_days": 45,
        "recovery_type": "gradual",
        "residual_shift": 0.20,
        "outcome_summary": "Demand doubled for 6 weeks; permanently elevated 20% due to changed consumer behaviour.",
    },
    {
        "id": "D006",
        "date": "2020-06-01",
        "type": "supplier_failure",
        "sku": "SKU-002",
        "magnitude": 0.4,
        "description": "Sole-source component supplier filed for bankruptcy mid-year.",
        "impact_pct": -60,
        "recovery_days": 90,
        "recovery_type": "gradual",
        "residual_shift": 0.0,
        "outcome_summary": "Prolonged supply gap requiring 3-month onboarding of replacement supplier.",
    },
    {
        "id": "D007",
        "date": "2020-09-15",
        "type": "logistics_disruption",
        "sku": "SKU-001",
        "magnitude": 0.8,
        "description": "Typhoon disrupted regional distribution network for 2 weeks.",
        "impact_pct": -25,
        "recovery_days": 14,
        "recovery_type": "sharp",
        "residual_shift": 0.0,
        "outcome_summary": "Two-week regional stockout; rapid recovery as alternative routes activated.",
    },
    {
        "id": "D008",
        "date": "2020-12-01",
        "type": "demand_spike",
        "sku": "SKU-003",
        "magnitude": 1.3,
        "description": "Holiday season combined with delayed promotions created 30% demand uplift.",
        "impact_pct": 30,
        "recovery_days": 21,
        "recovery_type": "sharp",
        "residual_shift": 0.05,
        "outcome_summary": "Seasonal peak amplified; 5% new loyal customers retained after promotion ended.",
    },
    {
        "id": "D009",
        "date": "2021-02-14",
        "type": "supplier_failure",
        "sku": "SKU-004",
        "magnitude": 0.3,
        "description": "Severe winter storm shut down Texas-based supplier for 3 weeks.",
        "impact_pct": -50,
        "recovery_days": 21,
        "recovery_type": "gradual",
        "residual_shift": -0.03,
        "outcome_summary": "Critical supply gap; safety stock depleted; minor permanent demand shift to alternatives.",
    },
    {
        "id": "D010",
        "date": "2021-05-20",
        "type": "demand_drop",
        "sku": "SKU-005",
        "magnitude": 0.7,
        "description": "Regulatory change restricted usage of SKU-005 in commercial applications.",
        "impact_pct": -30,
        "recovery_days": 45,
        "recovery_type": "gradual",
        "residual_shift": -0.10,
        "outcome_summary": "Regulatory demand destruction; commercial segment shrank 30% permanently.",
    },
    {
        "id": "D011",
        "date": "2021-08-10",
        "type": "logistics_disruption",
        "sku": "SKU-002",
        "magnitude": 0.6,
        "description": "Global container shortage added 3-week delay to all inbound shipments.",
        "impact_pct": -15,
        "recovery_days": 30,
        "recovery_type": "gradual",
        "residual_shift": 0.0,
        "outcome_summary": "Inventory depletion led to partial stockouts; demand transferred to competitor temporarily.",
    },
    {
        "id": "D012",
        "date": "2021-11-01",
        "type": "demand_spike",
        "sku": "SKU-001",
        "magnitude": 1.4,
        "description": "Supply chain news drove precautionary buying; demand jumped 40% for 3 weeks.",
        "impact_pct": 40,
        "recovery_days": 21,
        "recovery_type": "sharp",
        "residual_shift": 0.0,
        "outcome_summary": "Pure panic-buying episode; demand returned exactly to baseline after 3 weeks.",
    },
    {
        "id": "D013",
        "date": "2022-01-15",
        "type": "demand_drop",
        "sku": "SKU-003",
        "magnitude": 0.5,
        "description": "Economic downturn forecast caused enterprise customers to defer purchases.",
        "impact_pct": -25,
        "recovery_days": 60,
        "recovery_type": "gradual",
        "residual_shift": -0.05,
        "outcome_summary": "Soft demand for 2 months; partial recovery as macro uncertainty reduced.",
    },
    {
        "id": "D014",
        "date": "2022-04-01",
        "type": "supplier_failure",
        "sku": "SKU-005",
        "magnitude": 0.9,
        "description": "Geopolitical sanctions cut off key raw material supplier overnight.",
        "impact_pct": -80,
        "recovery_days": 120,
        "recovery_type": "gradual",
        "residual_shift": 0.05,
        "outcome_summary": "Severe supply crisis; 4-month ramp to alternative supplier; slight demand premium captured.",
    },
    {
        "id": "D015",
        "date": "2022-07-20",
        "type": "demand_spike",
        "sku": "SKU-004",
        "magnitude": 1.6,
        "description": "Government stimulus program created 60% demand surge for SKU-004.",
        "impact_pct": 60,
        "recovery_days": 30,
        "recovery_type": "gradual",
        "residual_shift": 0.08,
        "outcome_summary": "Stimulus-driven spike sustained for 30 days; residual 8% uplift from new institutional buyers.",
    },
    {
        "id": "D016",
        "date": "2022-10-05",
        "type": "logistics_disruption",
        "sku": "SKU-003",
        "magnitude": 0.4,
        "description": "Rail strike halted domestic distribution for SKU-003 for 2 weeks.",
        "impact_pct": -20,
        "recovery_days": 14,
        "recovery_type": "sharp",
        "residual_shift": 0.0,
        "outcome_summary": "Localised distribution failure; emergency trucking mitigated most impact.",
    },
    {
        "id": "D017",
        "date": "2022-12-15",
        "type": "demand_drop",
        "sku": "SKU-001",
        "magnitude": 0.6,
        "description": "Major retail customer filed for bankruptcy, removing 35% of channel demand.",
        "impact_pct": -35,
        "recovery_days": 90,
        "recovery_type": "gradual",
        "residual_shift": -0.12,
        "outcome_summary": "Channel consolidation reduced baseline; partial replacement via e-commerce in 90 days.",
    },
    {
        "id": "D018",
        "date": "2023-02-01",
        "type": "supplier_failure",
        "sku": "SKU-003",
        "magnitude": 0.5,
        "description": "Quality recall forced suspension of primary supplier for 30 days.",
        "impact_pct": -45,
        "recovery_days": 30,
        "recovery_type": "sharp",
        "residual_shift": 0.0,
        "outcome_summary": "Quality-driven supply gap; secondary supplier activated; full recovery after recall lifted.",
    },
    {
        "id": "D019",
        "date": "2023-05-10",
        "type": "demand_spike",
        "sku": "SKU-002",
        "magnitude": 1.2,
        "description": "Industry conference and product launch generated 20% demand uplift.",
        "impact_pct": 20,
        "recovery_days": 14,
        "recovery_type": "sharp",
        "residual_shift": 0.03,
        "outcome_summary": "Event-driven spike; minor residual from new accounts opened at conference.",
    },
    {
        "id": "D020",
        "date": "2023-09-01",
        "type": "logistics_disruption",
        "sku": "SKU-004",
        "magnitude": 0.7,
        "description": "Heatwave damaged refrigerated logistics network, delaying perishable SKU-004 shipments.",
        "impact_pct": -30,
        "recovery_days": 21,
        "recovery_type": "gradual",
        "residual_shift": 0.0,
        "outcome_summary": "Temperature-related logistics failure; demand suppressed for 3 weeks; full recovery post-heatwave.",
    },
]

disruptions_df = pd.DataFrame(disruptions)
disruptions_df.to_csv("data/disruptions.csv", index=False)
print(f"Disruption records: {len(disruptions_df)}")
print("Data generation complete.")
