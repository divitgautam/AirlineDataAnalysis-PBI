# AirlineDataAnalysis-PBI: Network, Demand and RASK for an Airline

An end-to-end analysis of 40,175 flights (196 routes, 38 airports, Jan 2024 to May 2025) in **Power BI** and **Python**:
route and network performance, demand trends, a revenue-per-seat-km KPI, a 2025 forecast and sized revenue levers.

![Approach](docs/approach_diagram.png)

---

## The brief, answered

| Question | Answer |
|---|---|
| **1. Network & route performance** | Mumbai is the hub: 25% of revenue departs BOM and 88% of flights touch BOM, BLR or DEL. 53 of 196 routes make 80% of revenue. 66 "star" routes (above the network on load factor and RASK) earn 36%; 44 routes trail on both (17%), led by DEL-GOX and BLR-BOM. |
| **2. Demand trends** | Jan–May 2025 vs 2024: flights +19%, passengers +25%, revenue +71%. Fares stepped up 39% from Nov 2024 and load factor still rose (57.4% → 60.5%). July–October is the weak season; weekday makes almost no difference. |
| **3. KPI** | **RASK** (revenue per available seat-km) = seat-km load factor × yield per RPK. 2025 YTD ₹0.163, +15% vs last year and above its target (last year + 5%). Yield explains 88% of the gain. |

## Key findings

![Key insights](docs/key_insights.png)

- **Growth came from more routes, more passengers and higher fares.** Revenue rose almost three times faster than passengers, and demand did not fall when fares rose. The revenue bridge shows fares within a route are 25% of the growth; 65 new routes and more passengers add more ([analysis](#analysis)).
- **International underperforms on load factor.** It's 4% of flights and 7% of revenue, but load factor is 49% vs 59% domestic and RASK is ₹0.114 vs ₹0.149. At equal stage length the RASK gap shrinks to -5% and is not significant (95% CI -33% to +34%); the load-factor gap stays (-11.7 pp, CI -17.8 to -5.6).
- **2025 forecast:**
  - About ₹63.9 Cr revenue if fares hold (80% range ₹62.0–66.1 Cr), or ₹60.2 Cr if they settle at the Mar–May level, against ₹40.1 Cr in 2024.
  - About 1.86 M passengers (+25%).
  - The passenger model was within 0.5% on the held-out Mar–May 2025.

### Revenue levers (per year, sized on Jun 2024 – May 2025)

| Lever | Uplift |
|---|---|
| Move capacity off the weakest "review" routes (valued at network-average RASK) | +₹1.26 Cr (2.5%) |
| 5% fare rise on full but low-RASK routes | +₹0.75 Cr (1.5%) |
| International load factor halfway to domestic | +₹0.47 Cr (0.9%) |
| Fill seats on high-RASK, low-load routes to the network average | +₹0.45 Cr (0.9%) |

---

## Analysis

Beyond the dashboard: a data audit, EDA, reconciliation, a rolling forecast backtest, a data-science review of the brief's questions with
confidence intervals and stated nulls, deep dives and recommendations framed as tests. Full write-up: [data science review](docs/data_science_review.md);
all 24 charts with one-line findings: [analysis gallery](docs/analysis_gallery.md); [data audit](docs/audit.md); [reconciliation](docs/reconciliation.md).

**Read this first.** The data keep real airline structure (fares rise with distance, strong seasons) but the levels look scaled: no flight is
more than 66.7% full and fares average ₹293. Comparisons hold; rupee sizes are illustrative.

| | |
|---|---|
| ![Revenue bridge](docs/ds/rca_revenue_bridge.png) | ![International at equal stage](docs/ds/q4_international_like_for_like.png) |
| **Where growth came from.** Revenue +71% (Jan-May): new routes +₹3.47 Cr, volume +₹3.11 Cr, like-for-like fares +₹2.61 Cr (25%), route mix +₹1.81 Cr, dropped routes -₹0.69 Cr. | **International.** At equal stage length the RASK gap goes from -24% to -5% (CI -33% to +34%); the -11.7 pp load-factor gap is real. |
| ![Fare vs load factor](docs/ds/q3_fare_vs_load_factor.png) | ![Quadrant stability](docs/ds/q2_quadrant_stability.png) |
| **The null that de-risks a fare test.** Across 63 routes, +10% fare goes with -0.20 pp load factor (95% CI -0.53 to +0.11). | **Route labels are a shortlist.** Only 52% of routes keep their quadrant between half-years (kappa 0.35). |
| ![RASK change](docs/ds/q6_rask_change_split.png) | |
| **The KPI result is real.** RASK +15.3% (95% CI +8.5% to +22.4%) clears the +5% target; yield supplies 88% of the gain. | |

**Recommendations as tests** (alpha 0.05, power 0.8, observed variance after route and week effects; [details](docs/data_science_review.md#5-experiment-design-for-the-top-tests)):

| # | Recommendation | Unit | Metric (baseline) | MDE | Per arm | Weeks | Decision rule |
|---|---|---|---|---|---|---|---|
| 0 | Fix the city codes at source | - | Flights with a wrong city code (11,974, 30%) | - | - | - | Done when every recorded distance fits its city pair |
| 1 | 5% fare rise on "Raise yield" routes | Departure, alternate days (30 routes) | Revenue per seat (₹183) | +3% | 670 | 9 | Roll out if the CI excludes 0 and load factor holds; confirm on whole routes |
| 2 | International load-factor push | Departure (12 routes) | Load factor (49.6%) | +3 pp | 240 | 17 | Scale if +3 pp with the CI above 0; else stop |
| 3 | 10% promotion on "Fill seats" routes | Departure (38 routes) | Load factor (56.2%) | +2 pp | 246 | 8 | Keep only where load factor rises 2 pp and revenue per seat holds |
| 4 | Capacity pilot on the 11 weakest routes | Route, matched pairs | RASK | +26% achievable | 60 route-weeks | 12 | Go/no-go only |

Randomising whole routes would need years (weekly route revenue varies by 19%); randomising departures inside each route-week cancels the
shared shocks, at the risk of passengers switching departures, hence the confirmation step.

## Power BI report

Five pages in a custom **Runway** aviation theme ([`_build/airline_theme.py`](_build/airline_theme.py)):

- **Colours:** night-sky navy `#0A2540` headers, sky blue `#1673C8`, contrail cyan `#5BC0EB`, and runway amber `#F5A623` for highlights.
- **Fonts:** Bahnschrift (the DIN-style airport-signage face) for titles and numbers.
- **Header artwork:** a flight-path band with a plane emblem, built as SVG ([docs/theme/header_runway.svg](docs/theme/header_runway.svg)).

The same theme module styles the LinkedIn visuals.

| Page | What it shows |
|---|---|
| 1. Network | Route map with every route as wide as its revenue, KPI trend tiles, revenue by the action each route group needs, biggest review routes |
| 2. Demand | Revenue against passengers with the fare step marked, revenue bridge Jan–May 2024 to 2025, load factor by month and weekday |
| 3. RASK | Every month placed by load factor and yield on equal-RASK curves with the 2025 target, RASK against route length, domestic and international |
| 4. Insights | Five questions with their estimate, 95% range and decision, the city-code check, and what the data cannot tell |
| 5. Forecast | 2025 forecast with its 80% range under two fare scenarios, four sized levers, and the weeks each test needs |
| Route detail | Drill-through page: right-click any route for its revenue, load factor vs network, fares and weekday pattern |
| Route tooltip | Report-page tooltip on the route visuals: position, revenue, load factor, RASK and a mini trend |

**Report design (v3, scored 9.75/10 on [a 10-point dashboard scorecard](docs/review/scorecard.md); the phone layout has its own charts and still needs a look on a real phone):**
- One main chart per page, drawn from the subject, on a dark panel. The charts use [Deneb](https://deneb.guide) (free, certified); Desktop loads it from AppSource when the report opens.
- KPI tiles show the number, its change, the trend, and the low and peak months.
- Headlines are measures, so they follow the slicers. A selection with no full prior year says so instead of showing a growth rate.
- An icon rail links the five pages, and the Market slicer is synced across pages 1–3.
- Page 4 shows fixed results from the notebooks for all flights, and says that no slicer applies.
- Every page has a footer with the source or the main caveat, and every visual has alt text.

| | | |
|---|---|---|
| ![Network](docs/dashboard/01_network_routes.png) | ![Trends](docs/dashboard/02_demand_trends.png) | ![KPI](docs/dashboard/03_kpi_rask.png) |
| ![Insights](docs/dashboard/04_key_insights.png) | ![Forecast](docs/dashboard/05_forecast_levers.png) | |

**Model:**
- `Flights` fact table with role-playing `Origin Airport` and `Destination Airport` dimensions (from [reference/airports.csv](reference/airports.csv)) and a `Date` table.
- 152 DAX measures in `_Measures`, organised in 9 display folders.
- Every visible table, column and measure has a description.
- Best Practice Analyzer: 27 of 27 rules pass ([results](docs/review/bpa_results.json)), and Tabular Editor's 71 Microsoft rules report 0 errors. Layout check items are reviewed in [docs/review/preflight_layout.md](docs/review/preflight_layout.md).
- Folder 7 holds the display measures: card text, change lines and colours, and the footer.
- Forecast and lever tables are loaded from the notebooks' output.

**Data rules in Power Query** (mirrored in [`analysis/src/metrics.py`](analysis/src/metrics.py)):
- **City codes:** the file codes Mumbai departures as PNQ and Delhi arrivals as BOM on 11,974 flights (30%). The recorded distance is right, so each flight takes the city pair that fits its distance best. Corrected, every city pair fits its distance and 99.6% of flights have a return route (49% as recorded). The recorded codes stay in the model as `Origin Recorded` and `Destination Recorded`.
- **Distance:** the recorded distance is kept; 3 flights that fit no city pair use the great-circle distance.
- **Seat-km:** ASK = seats × km and RPK = passengers × km; RASK = revenue / ASK.
- **Fare outliers:** a flight is flagged when its fare per passenger is above 3× its route's median. 67 flights are flagged, not removed.

## Python analysis

| Notebook | Purpose |
|---|---|
| `00_load_clean` | Applies the rules, **asserts every total matches Power BI** and writes [docs/reconciliation.md](docs/reconciliation.md) |
| `01_audit` | 14 data-quality checks (8 pass, 5 warn, 1 fail: city codes), each with a decision; writes [docs/audit.md](docs/audit.md) |
| `02_eda` | Distributions, month x weekday heatmap, route quadrants, trends, route KPI correlations, markets |
| `03_forecast` | Passengers (trend + seasonality) × fare scenarios → Jun–Dec 2025 with bands; rolling-origin backtest against simple models |
| `04_levers` | Four revenue levers (illustrative), plus the facts that feed the report's text |
| `05_data_science` | The brief's questions with intervals: concentration vs a fair null, quadrant stability, fare vs load factor, international at equal stage, weekday vs month, RASK change |
| `06_deep_dives` | Revenue bridge, fare contribution by route, load-factor drivers, stage-length pricing, season repeat, tests with sample sizes, considered and rejected |

The notebooks are generated from plain cell files in `analysis/_cells/` by `analysis/_make_notebooks.py` (the toolkit generator) and executed
in about 90 seconds; charts use the toolkit's `viz_style.py` with the Runway palette (`analysis/config.json`). The model and pages are
generated by `_build/make_semantic_model.py` and `_build/build_report.py`.

---

## Repository layout

```
AirlineDataAnalysis-PBI.pbip            Power BI project (open in Power BI Desktop)
AirlineDataAnalysis-PBI.SemanticModel/  Model as TMDL: tables, DAX, Power Query, relationships
AirlineDataAnalysis-PBI.Report/         Report as PBIR JSON
reference/airports.csv                  38 airports: city, state, country, region, coordinates
analysis/                               Notebooks, their cell files (_cells), metrics module, outputs
_build/                                 Generators for the model, pages and LinkedIn visuals
docs/                                   Audit, reconciliation, data science review, gallery (eda/, ds/), dashboard images, guide, LinkedIn post
```

## How to run

**Data.** The source file `Flight Data Assessment 2025.csv` is not committed. Put it in `Raw Data/`.

**Power BI.**
1. Open `AirlineDataAnalysis-PBI.pbip` in Power BI Desktop.
2. In **Transform data → Manage Parameters**, set `ProjectFolder` to your clone and `SourceFile` to the CSV.
3. Refresh.

**Python.**

```bash
pip install -r requirements.txt
python analysis/_make_notebooks.py          # builds and executes notebooks 00-06; charts to docs/eda and docs/ds
python analysis/_make_notebooks.py 05 06    # only some notebooks
```

## Caveats

- **The data looks scaled or synthetic.** No flight is more than 66.7% full and fares average ₹293 per passenger. Comparisons and trends hold; the absolute rupee and passenger figures are illustrative.
- **An earlier version had the hub wrong.** It trusted the city codes and rebuilt the distances instead, which made Pune the hub and Pune–Mumbai a pricing outlier. Both came from the wrong codes; the numbers here replace it.
- **The forecast has only 17 months of history.** Seasonality comes from a single year and is shrunk by half.

## Tools

Power BI Desktop (DAX, Power Query, TMDL/PBIR) · Python (pandas, NumPy, SciPy, statsmodels, matplotlib, seaborn) · Jupyter
