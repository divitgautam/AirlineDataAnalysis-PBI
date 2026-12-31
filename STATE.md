# STATE (overwrite, ≤ 30 lines; read before HANDOFF.md). Updated 2026-12-31 by Claude (premium dashboards session).

**Project / current item:** AirlineDataAnalysis-PBI, report v3 (premium look) with corrected city codes; pages committed (`855b663`), not pushed
**Writer:** none (idle)
**Branch:** `premium-v3` (local). `main` and GitHub still show the old version, which names Pune the hub.
**Score / gates:** 9.75 / 10, premium 5 / 5, self-review - evidence: docs/review/scorecard.md. The 10/10 of 1 Dec does not stand.
**Data:** 11,974 of 40,175 flights had a wrong city code; corrected from the recorded distance (rule in analysis/src/metrics.py, evidence in notebook 01).
**Checks (31 Dec):** `_build/reconcile_pbi.py` passes (totals, airports, routes, levers, forecast; needs Desktop open). Preflight passes, 9 pinned facts.
**Key numbers:** Mumbai 25% of revenue; 196 routes (66 star, 44 review); revenue +71%, passengers +25%; RASK +15.3%; levers ₹2.92 Cr.
**Build:** `python _build/premium_measures.py`, `python _build/build_report.py`, then "Apply external changes" in Desktop, Refresh, save.
**Before a PDF export:** open every page once, page 4 last, then check that no panel is blank.
**Open:** phone layout (Deneb charts do not shrink); drill-through not re-run after the last page 1 build.
**Outside this repo:** Airline-Looker and the looker-migration Airline case use the same wrong codes.
**Performance:** `docs/review/performance_dax.md`: 61 visuals, slowest 45 ms; model 29.65 MB. In Desktop each page opens in 0.7-1.0 s (`performance_analyzer.md`).
**Uncommitted:** darker "as recorded" label on page 4 (contrast 3.1 to 5.5), performance files. Applied and saved in Desktop 31 Dec 23:00.
**Next step:** Divit says whether to merge and push. The LinkedIn update post already carries the correction.
**Links:** repo https://github.com/divitgautam/AirlineDataAnalysis-PBI · gates D:\Wolf\Wolf-Agent-System\GATES.md#power-bi-project
