# Reconciliation (R1)

Written by `analysis/00_load_clean.ipynb` (cells in `analysis/_cells/00_load_clean.py`); do not edit by hand.
Python (`src/metrics.py`) and the Power BI model (DAX query after refresh) must agree exactly; the notebook asserts every row.

| Measure | Python | Power BI | Match |
|---|---:|---:|---|
| flights | 40,175 | 40,175 | yes |
| passengers | 2,214,543 | 2,214,543 | yes |
| seats | 3,767,214 | 3,767,214 | yes |
| revenue | 648,972,690 | 648,972,690 | yes |
| routes | 179 | 179 | yes |
| distance_corrected_flights | 5,660 | 5,660 | yes |
| fare_outliers | 86 | 86 | yes |
| ask | 4,142,864,685 | 4,142,864,685 | yes |
| rpk | 2,424,978,029 | 2,424,978,029 | yes |

## Derived KPIs (from the asserted sums)

| KPI | Value |
|---|---:|
| Load factor (passengers / seats) | 58.78% |
| RASK (revenue / ASK) | ₹0.1566 |
| Yield (revenue / RPK) | ₹0.2676 |
| Average fare (revenue / passengers) | ₹293.05 |
| Jan-May 2024 RASK | ₹0.1527 |
| Jan-May 2025 RASK | ₹0.1755 |
| Jan-May 2025 vs 2024 revenue | +71.1% |
| Jan-May 2025 vs 2024 passengers | +24.6% |

Cleaning rules behind these totals: `docs/audit.md`. No rows are removed; 5,660 distances are replaced and 86 fare outliers flagged.
