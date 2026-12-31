# Data audit

Written by `analysis/01_audit.ipynb` (cells in `analysis/_cells/01_audit.py`); do not edit by hand. 40,175 flights, 10 columns, 01 Jan 2024 to 31 May 2025.

![Quality matrix](eda/01_audit_quality_matrix.png)

| # | Check | Status | Rows | Finding | Decision |
|---|---|---|---:|---|---|
| 1 | Completeness | PASS | 0 | 40,175 rows x 10 columns, no missing values | None needed |
| 2 | Unique flight IDs | PASS | 0 | FlightID is unique; no fully duplicated rows | FlightID is the fact key |
| 3 | Repeated flight number + date + route | WARN | 683 | 683 flights share a flight number, date and route with another flight but differ in seats, passengers and revenue: kept as separate operations | Kept as separate flights (different seats, passengers, revenue) |
| 4 | Valid dates | PASS | 0 | All dates parse as dd-mm-yyyy; 01 Jan 2024 to 31 May 2025, no gaps | Parse as dd-mm-yyyy; both ends are full months, so no partial month is excluded |
| 5 | Airports known | PASS | 0 | All 38 airport codes found in reference/airports.csv | Airport coordinates and country come from reference/airports.csv |
| 6 | City codes match the recorded distance | FAIL | 11,974 | 11,974 flights (30%) carry the wrong city: 8,387 Mumbai departures are coded PNQ and 4,702 Delhi arrivals are coded BOM. Corrected, 100% of recorded distances fit (from 70%) and 99.6% of flights have a return route (from 49%) | City taken from the recorded distance; the recorded codes are kept beside it |
| 7 | Same distance both directions | PASS | 0 | After correction every route and its return leg have the same distance | Recorded distance kept; the three flights from HSR that match no city pair use the great-circle distance |
| 8 | Domestic flag consistent | PASS | 0 | DomesticFlag = 0 exactly for flights touching AUH, DOH, JED, KWI or RUH | Market = Domestic / International from the airport country |
| 9 | Load factor plausibility | WARN | 1,393 | No flight is more than 66.7% full (max 66 passengers on 87-99 seats); real airlines run 80-90%. Passenger counts look scaled or synthetic: compare load factors relatively | Compare load factors relatively; no industry benchmark |
| 10 | Fare plausibility | WARN | 0 | Average revenue per passenger is ₹293, far below real Indian fares: revenue appears scaled. Trends and comparisons hold; absolute rupees are illustrative | Rupee amounts labelled illustrative |
| 11 | Fare outliers (3x route median) | WARN | 67 | 67 flights (0.4% of revenue) priced above 3x their route's median fare: flagged, kept | Flagged (Fare Outlier column), kept in totals |
| 12 | Very low loads | WARN | 327 | 327 flights carried fewer than 20 passengers (0.2% of revenue) | Kept: plausible thin flights, no rule to remove them |
| 13 | Aircraft capacities | PASS | 4 | Four standard seat counts (87, 93, 95, 99) cover all but 4 flights | None needed |
| 14 | Arrivals and departures balance | PASS | 0 | Mumbai has 8,387 departures and 8,092 arrivals after the correction (0 and 12,794 as recorded); daily out-in imbalance per flight falls from 0.88 to 0.32 | Independent check of the city correction |

## What this means for the analysis

- **City codes** are the only hard error; every route and seat-km KPI uses the corrected cities (`src/metrics.py`, the same rule in Power Query). An earlier version of this project trusted the codes and rebuilt the distances instead; that was wrong.
- **Scale.** Passengers and fares look scaled: load factor tops out at 66.7% and the average fare is ₹293. Every comparison between routes, months and markets holds; rupee sizes are illustrative.
- **Nothing is deleted.** Outliers are flagged, repeated flight numbers kept, so totals equal the source and the Power BI cards (`docs/reconciliation.md`).
- **No customer, cost or schedule fields.** Cohorts, RFM, profit (CASK) and on-time analyses are not possible; see the data science review, section 5.

Charts: ![Distance check](eda/02_distance_check.png) ![Load factor ceiling](eda/03_load_factor_ceiling.png)
