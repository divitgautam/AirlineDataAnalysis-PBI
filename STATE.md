# STATE (overwrite, ≤ 30 lines; read before HANDOFF.md). Updated 2026-12-31 by Claude (premium dashboards session).

**Project / current item:** AirlineDataAnalysis-PBI, report v3 (premium look) with corrected city codes; merged and pushed 31 Dec 2026 (`695807a`)
**Writer:** none (idle)
**Branch:** `main`, with `phone-layout` merged locally (31 Dec 2026); not pushed yet.
**Score / gates:** 9.75 / 10, premium 5 / 5, self-review - evidence: docs/review/scorecard.md. The 10/10 of 1 Dec does not stand.
**Data:** 11,974 of 40,175 flights had a wrong city code; corrected from the recorded distance (rule in analysis/src/metrics.py, evidence in notebook 01).
**Checks (31 Dec):** `_build/reconcile_pbi.py` passes (totals, airports, routes, levers, forecast; needs Desktop open). Preflight passes, 9 pinned facts.
**Key numbers:** Mumbai 25% of revenue; 196 routes (66 star, 44 review); revenue +71%, passengers +25%; RASK +15.3%; levers ₹2.92 Cr.
**Build:** `python _build/premium_measures.py`, `python _build/build_report.py`, then "Apply external changes" in Desktop, Refresh, save.
**Before a PDF export:** open every page once, page 4 last, then check that no panel is blank.
**Phone:** `_build/premium_phone.py` holds the phone charts, stored in mobile.json only; desktop files unchanged. Checked in Desktop's phone view, all 5 pages.
**Open:** look at it on a real phone; PDF and page 4 image still show the lighter label; drill-through not re-run after the last page 1 build.
**Outside this repo:** Airline-Looker and the looker-migration Airline case use the same wrong codes.
**Performance:** `docs/review/performance_dax.md`: 61 visuals, slowest 45 ms; model 29.65 MB. In Desktop each page opens in 0.7-1.0 s (`performance_analyzer.md`).
**Next step:** push `main` (needs Divit's OK); LinkedIn update post with the correction (Divit posts it).
**Links:** repo https://github.com/divitgautam/AirlineDataAnalysis-PBI · gates D:\Wolf\Wolf-Agent-System\GATES.md#power-bi-project
