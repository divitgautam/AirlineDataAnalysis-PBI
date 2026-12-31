# Scorecard: AirlineDataAnalysis-PBI

Reviewer: Claude (self-review), 31 Dec 2026, report v3 on branch `premium-v3`. Rubric: `D:\Wolf\PBI\_knowledge\dashboard_scorecard.md`;
look: `D:\Wolf\PBI\_knowledge\premium_standard.md`. "Before" is the 1 Dec version, re-scored with what we know now.

| # | Criterion | Before | After | What changed |
|---|---|---|---|---|
| 1 | Purpose and message | 0.75 | 1.0 | Headlines are measures and stay true under each filter tested. A selection with no full prior year says so ("Flights began in Mar 2024") instead of showing +2042%. |
| 2 | Data trust and accuracy | 0 | 1.0 | 11,974 wrong city codes corrected (they had made Pune the hub). `_build/reconcile_pbi.py` compares totals, every route and airport, levers and forecast with Python; it caught a stale lever table. |
| 3 | KPI design | 0.75 | 1.0 | Tiles carry number, change, trend, low and peak. |
| 4 | Chart choice and honesty | 0.75 | 1.0 | Route map, equal-RASK curves, revenue bridge that matches notebook 06 to the rupee, estimates shown with their 95% range. |
| 5 | Layout and hierarchy | 0.75 | 1.0 | One main chart per page. Nothing clipped or blank in the PDF export. |
| 6 | Colour and accessibility | 1.0 | 1.0 | Alt text on every visual, checked by preflight. Orange and blue groups also differ by label. |
| 7 | Declutter, text, formatting | 0.75 | 1.0 | The text panels are gone; one unit system. |
| 8 | Interaction, navigation, devices | 1.0 | 0.75 | Tested in Desktop: rail links, Market, Year and scenario slicers, airport, route and month hover, drill-through menu. Phone (31 Dec 2026): every chart has its own phone version, checked on all five pages in Desktop's phone view; not yet on a real phone. |
| 9 | Insight and action | 0.75 | 1.0 | Page 4 answers five questions with a decision each; page 5 gives the weeks every test needs. |
| 10 | Model and engineering | 1.0 | 1.0 | Preflight passes: model lint, 27 BPA rules, 71 Tabular Editor rules, layout check, kit in sync. |
| | Gates applied | max 5 (wrong numbers) | none | |
| | **Total** | **5 / 10** | **9.75 / 10** | |

**Premium look: 5 / 5** (signature visual, clear hero, KPIs with trend, designed navigation, interaction that reveals something). The hovers were
driven by Claude through the real pointer in Desktop, not by a person. Before and after: `docs/review/premium/pages_before_after.png`.

**Evidence:** PDF export of 31 Dec 2026 (`docs/dashboard/AirlineDataAnalysis-PBI.pdf`), `reconcile_pbi.py` and `preflight.py` run the same evening.

**To reach 10:** open the report once on a real phone (Power BI app). Also open: load every page once before a PDF export, because the first export left two panels of page 4 blank.

**History:** the 10 / 10 of 1 Dec 2026 does not stand, because the city codes were wrong then. Its rounds are in the Git history of this file.
