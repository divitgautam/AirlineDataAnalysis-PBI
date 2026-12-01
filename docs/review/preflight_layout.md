# Preflight layout check: item-by-item verdicts

`python D:\Wolf\PBI\powerbi-modelling-mcp\toolkit\preflight.py D:\Wolf\PBI\AirlineDataAnalysis-PBI`: model lint, BPA (27 rules), Tabular Editor
BPA (71 Microsoft rules, 0 errors) and the cache check pass. The report layout check (`check_report`) was extended after this report scored
10/10, so each item was judged against the last PDF export (`docs/dashboard/*.png`, 24 Nov 2026; the layout had not changed since).

## Round 1 (28-29 Nov 2026): fixed in the generators

| Item | Fix |
|---|---|
| Header image without alt text (all pages) | `alt="Decorative header: flight-path band with a plane emblem"` in `_build/pbir_kit.py` |
| `Title RASK Market` wrapped to two lines | Shortened to "RASK 2025: domestic ₹0.184, international ₹0.116, both up" (57 characters max) |
| International 2025 bar lost its data label (₹0.116 next to ₹0.112) | Wider bars: `categoryAxis.innerPadding` 10 on `col_rask_market` |
| `Title LF Months` wrapped to two lines; `Title Weekday` could reach 76 characters under a filter | Shortened to 46 and 49 characters max |
| Status colours: green `#1E7F4B` 4.49:1 and amber `#B26B00` 3.77:1 on the page background | Darker green `#1B7A47` (4.80:1) and amber `#9A5C00` (4.82:1) |
| Grey "mixed" scatter markers `#A7B4C4` 2.11:1 (below 3:1 for graphics) | `#7F8C9D` (3.42:1 on white, 3.06:1 on the page) |
| Bar charts and matrices without row counts | `_build/row_hints.json` (levers 4, top routes 8, regions 6, weak routes 5, market matrix 3) |

## Checker calibration (`_build/check_config.json`), measured on the 24 Nov export

| Key | Default | Set | Evidence |
|---|---|---|---|
| `title_px` | 7.7 | 7.0 | A 54-character title fills ~359 px (6.65 px per character) in Bahnschrift |
| `sub_px` | 6.3 | 5.6 | The 123-character scatter subtitle fills ~652 px (5.3 px per character) on one line |
| `bar_row` | 26 | 23 | Bars are 20-22 px apart on the network page; neither bar chart scrolls |
| `nav_min_h` | 32 | 30 | Navigator labels render in full at 30 px on every page |
| `foot_bottom` | 4 | 2 | Footer text fully visible 2 px above the page bottom |
| `delta_default_chars` | 27 | 21 | Longest change line is "▲ 100.0% vs last year" (21); period text is 19 |
| `title_chars` | 70 | per measure | Longest text each title measure can produce (the hub is Pune under every slicer state) |

## Round 2 (1 Dec 2026): kit sync and the last three items, preflight PASSED

- **Kit sync:** `_build/pbir_kit.py` replaced by toolkit v1.4.2 (`cmp` identical; `KIT_VERSION = "1.4.2"`). Identity check in a scratch clone:
  the report built with the old and the new kit differs only where the kit intends (card container padding top 4 / bottom 26, change
  line at `y + h - 26`, 22 px; tooltip cards padding 4/4; footer and navigator 32 px ending 6 px above the page; header title inside the
  page; explicit `subTitle show=false`; phone layout one card per row, so chart phone positions move down). No chart or page geometry moved.
  This fixes the card-padding item for real, and the `nav_min_h` / `foot_bottom` overrides are removed from `check_config.json`.
- **Scatter colours:** `Route Quadrant Color` star `#1565B4` (5.30:1 on the page), review `#C2441F` (4.54:1), mixed `#5B6B7F` (4.88:1): AA on both backgrounds.
- **Insights text:** item 2 trimmed to two checker lines ("45 of 179 routes earn 80%"); item 1 shortened.
- Evidence: scratch-clone run of `toolkit/preflight.py` printed `PREFLIGHT PASSED` with `kit OK (kit copy v1.4.2 = toolkit v1.4.2)`; the
  project run is recorded in `docs/HANDOFF.md` after regeneration with Desktop closed. Rendering is confirmed only by the next PDF export.
