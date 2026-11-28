# Preflight layout check: item-by-item verdicts (28 Nov 2026)

`python D:\Wolf\PBI\powerbi-modelling-mcp\toolkit\preflight.py D:\Wolf\PBI\AirlineDataAnalysis-PBI`: model lint, BPA (27 rules), Tabular Editor
BPA (71 Microsoft rules, 0 errors) and the cache check pass. `check_report` fails. Its rules were extended after this report was scored 10/10
(card padding, colour contrast and title-width rules, plus an uncommitted change to `check_report.py` in the toolkit), so every item was checked
against the last PDF export (`docs/dashboard/*.png`, 24 Nov 2026). The report layout has not changed since then: commit e584c6a touched only the
model and `report.json`.

| Item | Pages | Verdict | Evidence |
|---|---|---|---|
| Card bottom padding 0 "leaves the value under the change line" (9 cards) | kpi_rask, forecast | False positive | Every change line sits below its value with clear space (page 3 and page 5 exports) |
| Navigator 30 px "labels clip below 32" | all | False positive | Pill labels render in full at 30 px on every page |
| Footer "ends 2 px above page bottom, needs 4" | all | False positive | Footer text fully visible on every export |
| `insights/txt_findings` needs ~603 px of 592 | insights | False positive | All eight findings fit with about 60 px spare; no scrollbar |
| `forecast/bar_levers` has no row hint | forecast | Checker gap, not a defect | Four bars, all labels visible; add `hint()` when the report is next rebuilt |
| Change-line colours `#1E7F4B` on `#EEF3F8` = 4.49:1 | cards | False positive | The text sits on white cards: 5.01:1 |
| `RASK Status Color` `#B26B00` = 4.20:1 on white | kpi_rask | Passes as large text | Shown only as the large bold status value ("Watch", e.g. Market = International); large text needs 3:1 |
| `Route Quadrant Color` `#E4572E` = 3.68:1 | network | Passes | Scatter markers are graphics (WCAG 1.4.11 needs 3:1) |
| `Route Quadrant Color` grey `#A7B4C4` = 2.11:1 | network | **Real, minor** | Grey "mixed" markers fall below 3:1 for graphics; darken to about `#7F8C9D` |
| `hdr_art` has no alt text | all | **Real, minor** | Decorative header image; give it alt text ("Decorative header: flight path") in `_build/pbir_kit.py` |
| `col_rask_market` title needs 539 px of 446 | kpi_rask | **Real** | The title wraps to two lines and crowds the subtitle; shorten `Title RASK Market` to about 57 characters |
| (not flagged) international 2025 bar has no data label | kpi_rask | **Real** | `₹0.116` label is missing on the export; the checker does not see label collisions |

## Fix plan (one Desktop export round)

The four real items need a model and report regeneration (`make_semantic_model.py`, `build_report.py`) with Desktop closed, then one export
round (PDF plus the Market slicer test on page 3). Bundle it with the dashboard wording change from the data science review, section 3
(Key Insights item 1: growth came from new routes, volume and fares together). Until then the report stays as scored (10/10 on 24 Nov 2026)
and these items are known.
