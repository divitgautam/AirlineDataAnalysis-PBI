# %% [markdown]
# # 00 · Load, clean and reconcile
#
# Applies the cleaning rules in `src/metrics.py` (the same rules as the Power BI model's Power Query), saves
# `data/flights.parquet`, **asserts the totals match the Power BI report** and writes `docs/reconciliation.md`.
# The source has no personal fields (flight-level operations data); the assert below keeps it that way.
# %%
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from airline_common import *
d = load_clean(); f = d["flights"]
h = totals(f); h
# %%
# Privacy: only operational columns may be present (no passenger names, bookings or contact fields).
EXPECTED = {"FlightID", "DepartureDate", "Origin", "Destination", "FlightNumber", "Distance", "DomesticFlag", "Capacity", "PaxCount", "Revenue"}
assert set(d["raw"].columns) == EXPECTED, set(d["raw"].columns) ^ EXPECTED
# %%
# Totals read from the Power BI model after refresh (DAX query). Python must reproduce them exactly.
PBI = {"flights": 40175, "passengers": 2214543, "seats": 3767214, "revenue": 648972690,
       "routes": 196, "city_corrected_flights": 11974, "distance_corrected_flights": 3, "fare_outliers": 67,
       "ask": 4450097847, "rpk": 2609707811}
rec = pd.DataFrame({"python": h[list(PBI)], "power_bi": pd.Series(PBI)}); rec["match"] = rec.python.round(0) == rec.power_bi
assert rec["match"].all(), rec
rec
# %%
f.to_parquet(DATA_DIR / "flights.parquet", index=False)
f.shape
# %% [markdown]
# ## Reconciliation record
# Headline numbers and the KPIs derived from them, written to `docs/reconciliation.md` so the README, report titles and
# notebooks quote one source. The ratios are recomputed from the asserted sums.
# %%
y = f[f.date.dt.month <= 5].groupby(f.date.dt.year).apply(kpis, include_groups=False)
derived = [("Load factor (passengers / seats)", f"{h.load_factor:.2%}"), ("RASK (revenue / ASK)", f"₹{h.rask:.4f}"),
           ("Yield (revenue / RPK)", f"₹{h.yield_per_rpk:.4f}"), ("Average fare (revenue / passengers)", f"₹{h.revenue / h.passengers:,.2f}"),
           ("Jan-May 2024 RASK", f"₹{y.loc[2024].rask:.4f}"), ("Jan-May 2025 RASK", f"₹{y.loc[2025].rask:.4f}"),
           ("Jan-May 2025 vs 2024 revenue", f"{y.loc[2025].revenue / y.loc[2024].revenue - 1:+.1%}"),
           ("Jan-May 2025 vs 2024 passengers", f"{y.loc[2025].pax / y.loc[2024].pax - 1:+.1%}")]
lines = ["# Reconciliation (R1)", "",
         "Written by `analysis/00_load_clean.ipynb` (cells in `analysis/_cells/00_load_clean.py`); do not edit by hand.",
         "Python (`src/metrics.py`) and the Power BI model (DAX query after refresh) must agree exactly; the notebook asserts every row.", "",
         "| Measure | Python | Power BI | Match |", "|---|---:|---:|---|"]
lines += [f"| {k} | {v:,.0f} | {PBI[k]:,.0f} | {'yes' if m else 'NO'} |" for k, v, m in zip(rec.index, rec.python, rec.match)]
lines += ["", "## Derived KPIs (from the asserted sums)", "", "| KPI | Value |", "|---|---:|"] + [f"| {a} | {b} |" for a, b in derived]
lines += ["", "Cleaning rules behind these totals: `docs/audit.md`. No rows are removed; "
          f"{h.city_corrected_flights:,.0f} flights get a corrected city code, {h.distance_corrected_flights:,.0f} a rebuilt distance, and {h.fare_outliers:,.0f} fare outliers are flagged."]
(DOCS / "reconciliation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines[-14:]))
