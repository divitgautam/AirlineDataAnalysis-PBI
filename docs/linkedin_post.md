# LinkedIn post: AirlineDataAnalysis-PBI

## Update post (Nov 2026 revisit: the full analysis behind the dashboard)

**Attach, in this order:**
1. `docs/ds/rca_revenue_bridge.png` (the surprise)
2. `docs/ds/q4_international_like_for_like.png` (the like-for-like correction)
3. `docs/ds/q3_fare_vs_load_factor.png` (the null that de-risks a fare test)
4. `docs/ds/tests_sample_size.png` (the feasibility check)

Replace `<GitHub link>` before posting. About 2,200 characters.

### Post text (copy from here)

I went back to my airline dashboard and asked it harder questions. Two of its headlines needed a qualifier, and one was wrong.

The wrong one first. I had said Pune was the hub. No flight in the file ever departs Mumbai, which should have stopped me. The recorded distances showed why: Mumbai departures were coded PNQ and Delhi arrivals BOM on 30% of flights. I had trusted the codes and "fixed" the distances. It was the other way round. Corrected, Mumbai is the hub with 25% of revenue.

The dashboard said growth was "price-led": revenue +71%, passengers +25%. A revenue bridge splits that +₹10.3 Cr (Jan-May, illustrative rupees) into:
→ 65 new routes: +₹3.5 Cr
→ more passengers: +₹3.1 Cr
→ higher fares on the same routes: +₹2.6 Cr (25%)
→ route mix: +₹1.8 Cr
→ 23 dropped routes: -₹0.7 Cr
Fares mattered, but network expansion mattered more.

It also said international routes earn less per seat-km (24% less). They fly 2.5x as far, and longer flights usually earn less per km. At equal distance the gap is -5% (95% CI -33% to +34%): no evidence of a price problem. The real gap is load factor: -11.7 pp (CI -17.8 to -5.6).

Two more results, both with intervals:
📉 Did routes that raised fares lose passengers? +10% fare went with -0.20 pp load factor (CI -0.53 to +0.11) across 63 routes. That's a null, and it makes a 5% fare test low-risk.
🔁 Are the "star / review" route labels stable? Only 52% of routes kept theirs from one half-year to the next (kappa 0.35). They're a shortlist, not a verdict.

Then I turned each lever into a test with a sample size, and found the obvious design doesn't work. Weekly route revenue is so noisy that randomising whole routes would need years to detect +3%. Randomising departures within each route-week cancels that noise: 8 to 17 weeks per test.

Lessons: bridge before you headline, compare like with like, and check that a test is feasible before you recommend it.

Seven notebooks, 24 charts, every number reconciled to Power BI: <GitHub link>

#PowerBI #DataScience #Python #ExperimentDesign #AviationAnalytics #DataAnalytics

---

## Original launch post (Nov 2026)

**Attach, in this order:**
1. `docs/key_insights.png` (portrait, shows best in the feed)
2. `docs/approach_diagram.png`
3. `docs/dashboard/01_network_routes.png`
4. `docs/dashboard/02_demand_trends.png`
5. `docs/dashboard/03_kpi_rask.png`
6. `docs/dashboard/05_forecast_levers.png`

Replace `<GitHub link>` before posting. About 2,200 characters, under LinkedIn's 3,000 limit.

---

## Post text (copy from here)

Revenue up 71%. Passengers up only 25%. That gap was the whole story in 40,175 flights.

My second Power BI project: an airline network of 196 routes and 38 airports, January 2024 to May 2025. I set three questions:
1. Which routes and airports really drive the network?
2. How is demand moving, 2025 vs 2024?
3. What one KPI shows how well capacity turns into revenue?

First, the audit. 30% of flights carried the wrong city code: Mumbai departures were coded Pune, and Delhi arrivals were coded Mumbai. The recorded distance gave it away (Pune to Mumbai at 1,138 km is really Mumbai to Delhi). I corrected the codes before calculating a single route number. Python and Power BI now agree on every total, down to the last seat-km.

What the data said:

💸 Revenue outgrew passengers. Fares stepped up 39% from November 2024, and load factor still rose from 57.4% to 60.5%. Demand didn't flinch at the price rise.

📍 Mumbai is the hub. 25% of revenue departs BOM, and 88% of flights touch Mumbai, Bengaluru or Delhi. 53 of 196 routes make 80% of revenue.

🎯 66 "star" routes carry 36% of revenue. 44 routes trail the network on both load factor and revenue per seat-km (17% of revenue), led by Delhi–Goa and Bengaluru–Mumbai.

✈️ International is 4% of flights and 7% of revenue, but planes fly 49% full vs 59% domestic.

📅 July to October is the soft season. Weekday barely matters: ±1.5%.

The KPI: RASK, revenue per available seat-km = load factor × yield. It's the airline industry's standard for "did we earn on the capacity we flew?" 2025 so far: ₹0.163, up 15% and on target, with higher yield explaining 88% of the gain.

Forecast for 2025 (passengers backtested within 0.5%): about ₹64 Cr of revenue if fares hold, ₹60 Cr if they settle.

The levers, sized on the last 12 months:
→ Move capacity off the weakest routes: +₹1.3 Cr a year
→ 5% fare rise on full but low-earning routes: +₹0.7 Cr
→ Lift international load factor halfway to domestic: +₹0.5 Cr

Lesson from project two: when two fields disagree, find out which one is wrong before you fix either.

Built with Power BI (DAX, Power Query, 5 report pages) and Python (pandas, scipy, statsmodels).

Full project and notebooks: <GitHub link>

What's the first metric you'd sanity-check in an airline dataset?

#PowerBI #DataAnalytics #DAX #Python #AviationAnalytics #Forecasting #BusinessIntelligence #DataQuality

---

## Shorter alternative (about 850 characters)

Revenue +71%, passengers +25%: in 40,175 airline flights, the gap was the story.

Fares rose 39% from November 2024 and planes still got fuller (57.4% → 60.5%).

Mumbai drives 25% of revenue. 66 star routes earn 36%, while 44 routes trail on both load factor and revenue per seat-km.

Before any of that: 30% of flights carried the wrong city code (Mumbai departures coded as Pune). The recorded distance showed the right city, so the routes and the per-km KPI (RASK) are now right: ₹0.163, +15%, on target.

2025 outlook: about ₹64 Cr if fares hold. Biggest lever: move capacity off the weakest routes, +₹1.3 Cr a year.

Project two in Power BI + Python: <GitHub link>

#PowerBI #DataAnalytics #Python #AviationAnalytics
