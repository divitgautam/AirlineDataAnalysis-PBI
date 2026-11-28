# Data audit

Written by `analysis/01_audit.ipynb` (cells in `analysis/_cells/01_audit.py`); do not edit by hand. 40,175 flights, 10 columns, 01 Jan 2024 to 31 May 2025.

![Quality matrix](eda/01_audit_quality_matrix.png)

| # | Check | Status | Rows | Finding | Decision |
|---|---|---|---:|---|---|
| 1 | Completeness | PASS | 0 | 40,175 rows x 10 columns, no missing values | None needed |
| 2 | Unique flight IDs | PASS | 0 | FlightID is unique; no fully duplicated rows | FlightID is the fact key |
| 3 | Repeated flight number + date + route | WARN | 930 | 930 flights share a flight number, date and route with another flight but differ in seats, passengers and revenue: kept as separate operations | Kept as separate flights (different seats, passengers, revenue) |
| 4 | Valid dates | PASS | 0 | All dates parse as dd-mm-yyyy; 01 Jan 2024 to 31 May 2025, no gaps | Parse as dd-mm-yyyy; both ends are full months, so no partial month is excluded |
| 5 | Airports known | PASS | 0 | All 38 airport codes found in reference/airports.csv | Airport coordinates and country come from reference/airports.csv |
| 6 | Distance matches geography | FAIL | 5,660 | 5,660 flights (14%) on 19 routes carry another route's distance (e.g. PNQ-BOM recorded 1,138 km = Delhi-Mumbai; true 124 km). Replaced with great-circle distance for ASK/RPK | Replaced by great-circle km outside 0.9x-1.25x; ASK, RPK and RASK use it |
| 7 | Same distance both directions | WARN | 3 | 3 route pairs still differ | Kept as recorded: PNQ-BLR 834 km vs 722, PNQ-CCU 1,665 vs 1,577, PNQ-GOX 388 vs 317 fall inside the tolerance band; same in Power BI |
| 8 | Domestic flag consistent | PASS | 0 | DomesticFlag = 0 exactly for flights touching AUH, DOH, JED, KWI or RUH | Market = Domestic / International from the airport country |
| 9 | Load factor plausibility | WARN | 1,393 | No flight is more than 66.7% full (max 66 passengers on 87-99 seats); real airlines run 80-90%. Passenger counts look scaled or synthetic: compare load factors relatively | Compare load factors relatively; no industry benchmark |
| 10 | Fare plausibility | WARN | 0 | Average revenue per passenger is ₹293, far below real Indian fares: revenue appears scaled. Trends and comparisons hold; absolute rupees are illustrative | Rupee amounts labelled illustrative |
| 11 | Fare outliers (3x route median) | WARN | 86 | 86 flights (0.5% of revenue) priced above 3x their route's median fare: flagged, kept | Flagged (Fare Outlier column), kept in totals |
| 12 | Very low loads | WARN | 327 | 327 flights carried fewer than 20 passengers (0.2% of revenue) | Kept: plausible thin flights, no rule to remove them |
| 13 | Aircraft capacities | PASS | 4 | Four standard seat counts (87, 93, 95, 99) cover all but 4 flights | None needed |
| 14 | Short route priced as long | WARN | 1,437 | PNQ-BOM is 124 km but averages ₹346 per passenger, more than BLR-BOM (834 km). Its fare looks based on the wrong 1,138 km distance; its RASK (₹1.68) is an outlier | Kept and named in the report notes; levers use network RASK so it does not inflate them |

## What this means for the analysis

- **Distances** are the only hard error; every seat-km KPI uses the corrected distance (`src/metrics.py`, the same rule in Power Query).
- **Scale.** Passengers and fares look scaled: load factor tops out at 66.7% and the average fare is ₹293. Every comparison between routes, months and markets holds; rupee sizes are illustrative.
- **Nothing is deleted.** Outliers are flagged, repeated flight numbers kept, so totals equal the source and the Power BI cards (`docs/reconciliation.md`).
- **No customer, cost or schedule fields.** Cohorts, RFM, profit (CASK) and on-time analyses are not possible; see the data science review, section 5.

Charts: ![Distance check](eda/02_distance_check.png) ![Load factor ceiling](eda/03_load_factor_ceiling.png)
