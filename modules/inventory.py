"""
inventory.py – Standard textbook inventory parameter calculations.
Formulas are intentionally transparent and well-commented.
"""

from __future__ import annotations
import math


def compute_inventory_params(
    daily_demand: list[float],
    lead_time_days: int = 7,
    service_level: float = 0.95,
    review_period_days: int = 7,
) -> dict:
    """
    Compute inventory parameters from a 30-day scenario demand array.

    Formulas:
    ─────────
    Mean Demand (d̄):
        Average of the 30-day daily demand array.

    Demand Std Dev (σ_d):
        Standard deviation of the daily demand array.

    Safety Stock (SS):
        SS = z * σ_d * √(L + R)
        where:
          z   = service-level z-score (e.g. 1.645 for 95%)
          L   = lead time (days)
          R   = review period (days)
        Source: Silver, Pyke & Thomas (2017) §7.4

    Reorder Point (ROP):
        ROP = d̄ * L + SS
        The inventory level at which a replenishment order is triggered.

    Order-Up-To Level (OUT):
        OUT = d̄ * (L + R) + SS
        The target inventory level to order up to at each review.
        Source: Silver, Pyke & Thomas (2017) §7.5
    """

    import numpy as np

    arr = [float(x) for x in daily_demand]
    mean_d = float(np.mean(arr))
    std_d = float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0

    # z-score lookup (standard normal quantiles)
    z_map = {0.90: 1.282, 0.95: 1.645, 0.97: 1.88, 0.99: 2.326}
    z = z_map.get(service_level, 1.645)

    safety_stock = z * std_d * math.sqrt(lead_time_days + review_period_days)
    reorder_point = mean_d * lead_time_days + safety_stock
    order_up_to = mean_d * (lead_time_days + review_period_days) + safety_stock

    return {
        "mean_demand": round(mean_d, 2),
        "std_demand": round(std_d, 2),
        "safety_stock": round(safety_stock, 1),
        "reorder_point": round(reorder_point, 1),
        "order_up_to": round(order_up_to, 1),
        "lead_time_days": lead_time_days,
        "review_period_days": review_period_days,
        "service_level": service_level,
        "z_score": z,
    }
