# Data science review: AirlineDataAnalysis-PBI

Charts and numbers come from `analysis/05_data_science.ipynb` and `analysis/06_deep_dives.ipynb` (cells in `analysis/_cells/`, numbers in
`docs/ds/results.json`; regenerate everything with `python analysis/_make_notebooks.py`, about 90 seconds). Data: 40,175 flights, 1 Jan 2024 to
31 May 2025, with distances corrected as described in [audit.md](audit.md). No personal fields exist in the source. Tools: Python, pandas 3.0, scipy, statsmodels 0.14.
Amounts in ₹ and illustrative (see section 0).

## 0. Read this first: what the diagnostics say about the data

| Diagnostic | Result | What real airline data looks like |
|---|---|---|
| Highest load factor on any flight | 66.7% (59% of flights are above 60%, none above 66.7%) | Full flights are common; network load factor 80-90% |
| Average revenue per passenger | ₹293 | ₹4,000-6,000 on Indian domestic routes |
| Fare vs distance (flight level, log-log) | r = 0.51; route-level elasticity 0.35 | Positive and concave: yes |
| Passengers vs seats per flight | r = 0.20 | Positive |
| Daily load factor, day-to-day correlation | 0.81 | High: demand moves in seasons |
| Monthly seasonality | Month explains 57% of daily load-factor variance | Strong seasonality: yes |
| Recorded distances | 14% of flights carry another route's distance | Near 0% |

Unlike a random generator, the data keep the structure real airline data has (fares rise with distance, seasons, persistence). The levels look
scaled: no flight is more than two-thirds full and fares are about a twentieth of real fares. So **comparisons between routes, months and
markets are trustworthy; rupee amounts are illustrative**, and every recommendation below is a test to run, not a result to roll out.

## 1. Questions, methods, results

Resampling respects the data's structure: weeks for network totals (daily values are autocorrelated), routes for route-level slopes, flights
within their route for the concentration null.

### A. Network and routes (brief question 1)

**A1. How concentrated is revenue, and is that more than flight counts explain?** Gini of route revenue with a bootstrap CI (flights resampled
within route) against a **fair null** that keeps every route's flight count and reassigns flight revenues at random (200 draws). Result: Gini
0.705 (95% CI 0.704 to 0.706); 45 of 179 routes make 80% of revenue. The fair null gives 0.709 (95% range 0.708 to 0.710), and flights alone
0.709. So route fares and loads make revenue slightly *less* concentrated than the schedule. So what: concentration is a frequency question
(where the aircraft fly), not a pricing one. ![](ds/q1_route_concentration.png)

**A2. Are the quadrant labels (Star / Fill seats / Raise yield / Review) stable enough to act on?** Each route classified against its own
window's network average in Jun-Nov 2024 and Dec 2024-May 2025 (77 routes with 30+ flights in both); Cohen's kappa with a route bootstrap.
Result: 53% keep their quadrant (95% CI 42 to 65%), kappa 0.36 (0.22 to 0.50): fair, not strong. 42% of Review routes stay Review. So what:
the report's quadrant page is a shortlist; act on routes that hold their label in both windows, and test before moving capacity.
![](ds/q2_quadrant_stability.png)

### B. Demand and price (brief question 2)

**B1. When a route's fare rose, did its load factor fall?** Same months a year apart (Jan-May 2025 vs 2024), 56 routes with 30+ flights in
both; flight-weighted slope of load-factor change on log fare change, bootstrap over routes. Result: +10% fare goes with -0.19 pp load factor
(95% CI -0.50 to +0.19); the median route raised fares 16%, 43% raised them 20% or more. Null: the interval rules out a loss larger than half a
point per +10%. Association only, because fares were not set at random. So what: a 5% fare test on full routes is low-risk (test T1).
![](ds/q3_fare_vs_load_factor.png)

**B2. Do weekday and month matter?** Daily load factor (517 days), eta-squared with week-block bootstrap CIs. Result: month eta² 0.57 (0.52
to 0.68), weekday eta² 0.055 (0.032 to 0.089); the weekday range is 1.8 pp, the monthly range 6.1 pp. Both are "significant" (p < 0.001)
but only the month is large. Seven weekdays at 95% would flag 0.35 by chance; the weekend pattern (Sat highest) is small. So what: plan
capacity by season, not by weekday. Month and the Nov 2024 fare step overlap. ![](ds/q5_weekday_vs_month.png)

**B3. Does the season repeat?** Jan-May load factor in both years, each centred on its own mean: r = 0.45 on five paired months; Mar-Apr fell
1.7 pp below the mean in 2024 and 0.4 pp in 2025. With 17 months the Jul-Oct dip is seen once. So what: the forecast's halved seasonal index
is right; refit it before planning summer capacity on it. ![](ds/network_season_repeat.png)

### C. The RASK KPI (brief question 3)

**C1. Is the +15% RASK gain real, and what drove it?** Jan-May 2025 vs 2024, week-block bootstrap (1,000 draws) of the change and its log split
RASK = seat-km load factor x yield per RPK. Result: RASK ₹0.1527 to ₹0.1755, +14.9% (95% CI +8.4% to +22.1%); no draw falls below the +5%
target. Yield per RPK supplies 88% of the gain, load factor 12%. So what: the KPI card's "on target" status stands.
![](ds/q6_rask_change_split.png)

**C2. Does international underperform at equal stage length?** Route-level WLS with HC3 errors: log RASK ~ log stage + international
(weights ASK) and load factor ~ log stage + international (weights seats); 12 international routes. Result: the raw RASK gap of -30% becomes
+4% at equal stage (95% CI -28% to +51%, p = 0.84): null, and wide. The load-factor gap is real: -10.8 pp (95% CI -17.0 to -4.5, p < 0.001).
So what: international's problem is empty seats, not price per km; the report should compare international RASK only with domestic routes of
similar length. ![](ds/q4_international_like_for_like.png)

### D. Forecast

**D1. Is the passenger model better than simple alternatives?** Rolling-origin backtest, 8 origins (Sep 2024 to Apr 2025), 1-3 months ahead.
MAPE: log-linear trend 3.9%, trend + seasonal (used) 4.2%, naive last month 5.4%, mean of last 3 months 6.2%. The two trend models overlap
within their bootstrap intervals; the single Mar-May 2025 holdout was -0.5% on the total. So what: keep the model and the 80% band (₹62.0 to
66.1 Cr for 2025 if fares hold); refit when Jun-Aug 2025 arrive. ![](ds/forecast_backtest.png)

## 2. What the nulls mean

| Null | Smallest effect still allowed | Could the data have found a useful effect? |
|---|---|---|
| Fare change vs load factor (B1) | A loss of up to 0.50 pp per +10% fare | Yes: 56 routes and a 16% median fare change; a real elasticity near -1 would show as about -6 pp |
| International RASK at equal stage (C2) | Anything from -28% to +51% | No: 12 routes is too few; the result says "unknown", not "no gap" |
| Fares and route concentration (A1) | Route fares lower the Gini by 0.003 to 0.005; they add none | Yes: the bootstrap interval is narrow |

## 3. What this changes in the dashboard reading

- **"Growth is price-led" needs a qualifier.** The revenue bridge (section 7.1) splits the +71% (₹14.51 Cr to ₹24.83 Cr, Jan-May) into
  62 new routes +₹3.41 Cr, passenger volume +₹3.03 Cr, like-for-like fares +₹2.93 Cr, route mix +₹1.57 Cr and 20 dropped routes -₹0.63 Cr.
  Fares within a route are 28% of the growth; network expansion and volume are the larger part. Revenue per passenger did rise sharply,
  which is what the report's phrase describes.
- **International RASK** is low mainly because its stages are long; at equal distance only load factor differs.
- **Quadrants** are a shortlist (kappa 0.36), so the largest lever (re-deploying weak-route capacity) is the least certain.
- The RASK target result, the July-October soft season and "no weekday effect worth scheduling around" all stand.

Report text changed in the generators (29 Nov 2026, pending the Desktop export check): Key Insights item 1 now reads "Growth came from
routes, volume and fares: new routes 33% of the gain, more passengers 29%, same-route fares 28%"; item 5 "International flies emptier ...
its lower RASK is mostly longer stages"; the page 2 headline says "Revenue outgrew passengers" instead of "Growth is price-led".

## 4. Recommendations (illustrative sizing)

Basis: last 12 months (Jun 2024 to May 2025), revenue ₹50.38 Cr. Scores 1 to 5 (5 = best; effort 5 = cheapest); priority = impact x confidence x effort.

| # | Recommendation | Evidence | Annual size (illustrative) | Impact | Conf. | Effort | Priority |
|---|---|---|---|---|---|---|---|
| 0 | Fix the distance field and the PNQ-BOM fare basis at source | Audit check 6 (14% of flights wrong), check 14; PNQ-BOM 2.6x the pricing curve (3.0 SD) | Enables every per-km KPI | 4 | 5 | 4 | 80 |
| 1 | T1: 5% fare rise on "Raise yield" routes | B1 null (no load loss per +10% fare, CI to -0.50 pp); broad fare gain held (7.2) | +₹0.74 Cr (1.5%) | 3 | 4 | 4 | 48 |
| 2 | T4: international load-factor push | C2: -10.8 pp at equal stage (CI -17.0 to -4.5) | +₹0.47 Cr (0.9%) | 2 | 4 | 3 | 24 |
| 3 | T2: 10% promotion on "Fill seats" routes | Quadrants only fairly stable (A2); route explains 18% of flight load factor (7.3) | +₹0.32 Cr (0.6%) | 2 | 3 | 4 | 24 |
| 4 | T3: capacity pilot on the 12 weakest Review routes | Largest lever in notebook 04, but rests on unstable labels (A2) | +₹1.42 Cr (2.8%) | 4 | 2 | 2 | 16 |

## 5. Experiment design for the top tests

All sample sizes: two-sided alpha 0.05, power 0.8, equal arms, last-12-month variance after removing route and week effects (a concurrent
control removes network-wide shocks such as the Nov 2024 fare step). Table from `analysis/output/recommendation_tests.csv`.

| Test | Unit | Primary metric (baseline) | Guardrail | MDE | Per arm | Weeks | Decision rule |
|---|---|---|---|---|---|---|---|
| T1 fare +5% | Departure, alternate days within each route-week (35 routes) | Revenue per seat (₹189) | Load factor, stop at -2 pp | +3% | 680 departures | 10 | Roll out if the CI excludes 0 and the guardrail holds, then confirm on whole routes for a quarter; if the CI includes 0 and its upper bound is under +3%, keep fares |
| T2 promotion -10% | Departure (33 routes) | Load factor (57.6%) | Revenue per seat, stop at -5% | +2 pp | 170 departures | 4 | Keep only where load factor rises 2 pp or more and revenue per seat does not fall |
| T4 international | Departure (12 routes) | Load factor (49.6%) | No discount deeper than 10% | +3 pp | 240 departures | 17 | Scale if +3 pp or more with the CI above 0; stop if the CI includes 0 and its upper bound is below 3 pp |
| T3 capacity pilot | Route, matched pairs (6 per arm) | RASK of the route-week | Load factor on receiving routes | +24% achievable | 72 route-weeks | 12 | Go/no-go only: the pilot cannot see a small effect |

**Feasibility.** Randomising whole routes would need years: weekly route revenue per seat varies with an SD of 22% even after route and week
effects, so a 13-week whole-route T1 could only detect +17%. Randomising departures inside each route-week cancels the shared route-week
shocks (intraclass correlation 0.36 to 0.48), which brings T1 to 10 weeks. The cost is **spillover**: passengers can move to a cheaper
departure on the same route, which overstates a fare test's harm and a promotion's gain. Hence the rule to confirm a win on whole routes.
![](ds/tests_sample_size.png)

## 6. Data we would need

1. **Correct distances at source** (and the fare basis of PNQ-BOM): the one hard data error.
2. **Unscaled passengers and fares**, or the scaling factor, to quote rupees and benchmark load factor against the industry.
3. **Cost per flight** (fuel, crew, leases, charges) for CASK, route profit and break-even load factor; today RASK is revenue only.
4. **Bookings with dates and fare class** for price elasticity by days-to-departure and a real demand curve.
5. **Schedules and actual times** for on-time performance.
6. **Itineraries (O&D)** to value connecting traffic through PNQ, BOM and BLR before cutting any spoke.
7. **More history**: a second summer to confirm the Jul-Oct dip.

## 7. Deep dives (notebook `analysis/06_deep_dives.ipynb`)

### 7.1 Revenue bridge: volume, mix, fare, new and dropped routes
Jan-May 2024 ₹14.51 Cr to Jan-May 2025 ₹24.83 Cr: volume +₹3.03 Cr (95% CI 1.77 to 3.86), route mix +₹1.57 Cr (1.12 to 1.75), like-for-like
fare +₹2.93 Cr (1.75 to 4.23), 62 new routes +₹3.41 Cr (3.08 to 5.03), 20 dropped -₹0.63 Cr. The parts add exactly to the change (asserted).
![](ds/rca_revenue_bridge.png)

### 7.2 Where the fare gain came from
65% of 78 continuing routes raised revenue per passenger; the top 10 (led by PNQ-BLR, PNQ-BOM, BLR-BOM) supply 61% of the ₹2.93 Cr. The
gain is broad, so the Nov 2024 fare step behaved like a network policy. ![](ds/rca_fare_contribution.png)

### 7.3 What explains a flight's load factor
Flight-level OLS with route, month, weekday and aircraft size (type II sums of squares): route 17.7%, month 4.5%, weekday 0.4%, aircraft
size 0.1%, unexplained 76% (R² 0.24). Single departures are mostly noise; routes must be judged on months of flights.
![](ds/rca_load_factor_drivers.png)

### 7.4 Stage-length pricing and its outliers
Fare per passenger rises with distance with an elasticity of 0.35 (log-log WLS). Of 85 routes with 100+ flights, 9 sit outside +/-1.96
residual SD (about 4 expected by chance): short routes priced low (IXA-GAU, GAU-IXA, MAA-BLR, BLR-GOX) and PNQ-BOM, priced 2.6x the curve
(3.0 SD) because its fare follows the wrong 1,138 km recorded distance. ![](ds/network_stage_pricing.png)

### 7.5 Route concentration and the season
See A1 (Pareto and Gini against the fair null) and B3 (season repeat).

### 7.6 Considered and rejected

| Analysis | Why not here |
|---|---|
| Cohort retention, RFM, Kaplan-Meier time to repeat | No passenger or booking ID: the data are flight totals |
| Marketing funnel, ROAS | No spend, channel or campaign fields |
| Profitability, CASK, break-even load factor | No cost data |
| On-time performance, delay root cause | No scheduled or actual times |
| Causal price elasticity | Fares were never randomised; B1 gives an association and T1 the test |
| STL seasonal decomposition | 17 months: the Jul-Oct dip is observed once |
| Machine-learning forecast | 17 monthly points; simple models are already within 4-6% |
| Hub connectivity / O&D flows | Flights are point-to-point legs with no itinerary link |
| Fleet assignment by aircraft size | Seat counts vary only from 87 to 99; aircraft size explains 0.1% of load factor |

## 8. Reproduce

```
pip install -r requirements.txt
python analysis/_make_notebooks.py          # builds and executes notebooks 00-06, writes docs/eda, docs/ds, docs/audit.md, docs/reconciliation.md
```
Notebook 00 needs the source CSV in `Raw Data/` (kept out of git); the others read `analysis/data/flights.parquet`.
