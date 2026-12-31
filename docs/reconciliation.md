# Reconciliation (R1)

Written by `analysis/00_load_clean.ipynb` (cells in `analysis/_cells/00_load_clean.py`); do not edit by hand.
Python (`src/metrics.py`) and the Power BI model (DAX query after refresh) must agree exactly; the notebook asserts every row.

| Measure | Python | Power BI | Match |
|---|---:|---:|---|
| flights | 40,175 | 40,175 | yes |
| passengers | 2,214,543 | 2,214,543 | yes |
| seats | 3,767,214 | 3,767,214 | yes |
| revenue | 648,972,690 | 648,972,690 | yes |
| routes | 196 | 196 | yes |
| city_corrected_flights | 11,974 | 11,974 | yes |
| distance_corrected_flights | 3 | 3 | yes |
| fare_outliers | 67 | 67 | yes |
| ask | 4,450,097,847 | 4,450,097,847 | yes |
| rpk | 2,609,707,811 | 2,609,707,811 | yes |

## Derived KPIs (from the asserted sums)

| KPI | Value |
|---|---:|
| Load factor (passengers / seats) | 58.78% |
| RASK (revenue / ASK) | ₹0.1458 |
| Yield (revenue / RPK) | ₹0.2487 |
| Average fare (revenue / passengers) | ₹293.05 |
| Jan-May 2024 RASK | ₹0.1415 |
| Jan-May 2025 RASK | ₹0.1631 |
| Jan-May 2025 vs 2024 revenue | +71.1% |
| Jan-May 2025 vs 2024 passengers | +24.6% |

Cleaning rules behind these totals: `docs/audit.md`. No rows are removed; 11,974 flights get a corrected city code, 3 a rebuilt distance, and 67 fare outliers are flagged.
