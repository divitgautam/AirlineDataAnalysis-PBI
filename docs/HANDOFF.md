# Handoff: AirlineDataAnalysis-PBI

## 29 Nov 2026: report fix round (generated, awaiting the Desktop export)

- **Done:** header alt text, shorter RASK-market / LF-month / weekday titles, wider RASK-market bars (missing ₹0.116 label), darker
  status green and amber, darker grey scatter markers, Key Insights items 1 and 5 and the page 2 headline reworded from the data science
  review; checker calibrated on the 24 Nov export (`_build/check_config.json`, `_build/row_hints.json`). Model and report regenerated.
- **Preflight:** lint, BPA, TE BPA, cache pass; `check_report` keeps three documented false positives (card padding, scatter-marker
  colours tested as text, insights text estimate); see `docs/review/preflight_layout.md`.
- **Next step:** user opens the .pbip, Refresh All, Ctrl+S, Ctrl+0, exports the PDF and tests the Market slicer on page 3; render with
  `_build/pdf_to_png.ps1`, check pages 2-4, re-score, then push after the user's yes.
- **Tokens:** this round about 60K main context, 0 subagents, about 30 minutes, 1 user round so far.

## 28 Nov 2026: complete-analysis revisit (ANALYSIS.md standard)

- **Done:** notebooks rebuilt from cell files (`analysis/_cells`, template generator `_make_notebooks.py`, `_setup.py`, `config.json`
  with the Runway palette); 00-04 outputs byte-identical (CSV/JSON unchanged); new `05_data_science` (Q1-Q6 with CIs, fair null, stated
  nulls) and `06_deep_dives` (bridge, fare contribution, load-factor drivers, pricing curve, season repeat, tests, considered and rejected).
  Generated `docs/audit.md` and `docs/reconciliation.md`; wrote `docs/data_science_review.md`, `docs/analysis_gallery.md` (25 charts),
  `docs/review/preflight_layout.md`; README Analysis section, guide chapters 9/10b/10c, LinkedIn update post. Old-palette figures removed.
- **Decisions:** test sample sizes use route + week fixed effects; whole-route designs are infeasible (years), so tests randomise departures
  within route-weeks (4-17 weeks) with a whole-route confirmation step for spillover. Week-block bootstrap (daily load factor autocorrelation 0.81).
- **Preflight:** model lint, BPA, Tabular Editor BPA and cache pass; `check_report` fails on items judged against the 24 Nov export:
  most are false positives, four are real and minor (header alt text, `Title RASK Market` wraps, missing international 2025 label, grey
  scatter markers under 3:1). See `docs/review/preflight_layout.md`.
- **Next step:** one report round: fix the four items plus Key Insights item 1 wording ("growth came from new routes, volume and fares
  together"), regenerate with Desktop closed, one export ask (PDF + Market slicer on page 3), re-score. Then push after the user's yes.
- **Open risks:** toolkit `colorbrewer.py` lacks `colorbrewer_schemes.txt` (every project silently falls back to YlGnBu); worked around
  in `analysis/_setup.py` by loading `D:\Wolf\PBI\_knowledge\colorbrewer.py`. The toolkit's `check_report.py` has uncommitted rule changes.

| Phase | Main-context tokens (approx.) | Subagents | Minutes (approx.) | User rounds |
|---|---|---|---|---|
| Read standard + reference | 35K | 0 | 5 | 0 |
| Port notebooks 00-04, restyle EDA charts | 70K | 0 | 25 | 0 |
| 05 data science + 06 deep dives (3 fix loops) | 90K | 0 | 40 | 0 |
| Docs, preflight verdicts, README, guide, LinkedIn | 60K | 0 | 25 | 0 |
