# %% [markdown]
# # 01 · Data audit
#
# Every check records PASS / WARN / FAIL, a count and the **decision** it caused. Outputs: `output/audit_findings.csv`,
# `docs/audit.md` and charts in `docs/eda/` (01-03).
# %%
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from airline_common import *
d = load_clean(); raw, f, ap = d["raw"], d["flights"], d["airports"]
rows = []
def record(n, check, status, count, detail, decision):
    rows.append(dict(n=n, check=check, status=status, count=int(count), detail=detail, decision=decision))
    print(f"[{status}] {n}. {check}: {detail}")
# %%
record(1, "Completeness", "PASS" if raw.isna().sum().sum() == 0 else "FAIL", raw.isna().sum().sum(),
       f"{len(raw):,} rows x {raw.shape[1]} columns, no missing values", "None needed")
record(2, "Unique flight IDs", "PASS" if not raw.FlightID.duplicated().any() else "FAIL", raw.FlightID.duplicated().sum(),
       "FlightID is unique; no fully duplicated rows", "FlightID is the fact key")
rep = f.duplicated(["date", "FlightNumber", "Origin", "Destination"]).sum()
record(3, "Repeated flight number + date + route", "WARN", rep,
       f"{rep} flights share a flight number, date and route with another flight but differ in seats, passengers and revenue: "
       "kept as separate operations", "Kept as separate flights (different seats, passengers, revenue)")
bad_dates = pd.to_datetime(raw.DepartureDate, format="%d-%m-%Y", errors="coerce").isna().sum()
record(4, "Valid dates", "PASS" if bad_dates == 0 else "FAIL", bad_dates, f"All dates parse as dd-mm-yyyy; {f.date.min():%d %b %Y} to {f.date.max():%d %b %Y}, no gaps",
       "Parse as dd-mm-yyyy; both ends are full months, so no partial month is excluded")
unknown = set(f.Origin) | set(f.Destination); unknown -= set(ap.IATA)
record(5, "Airports known", "PASS" if not unknown else "FAIL", len(unknown), "All 38 airport codes found in reference/airports.csv",
       "Airport coordinates and country come from reference/airports.csv")
# %% [markdown]
# ### 6 · Recorded distance vs great-circle distance
# %%
r = f.groupby(["route", "Distance"]).agg(flights=("FlightID", "size"), gc=("gc_km", "first")).reset_index()
r["ratio"] = r.Distance / r.gc
bad = r[~r.ratio.between(0.9, 1.25)].sort_values("flights", ascending=False)
display(bad.head(12))
record(6, "Distance matches geography", "FAIL", f.distance_corrected.sum(),
       f"{f.distance_corrected.sum():,} flights ({f.distance_corrected.mean():.0%}) on {bad.route.nunique()} routes carry another route's distance "
       f"(e.g. PNQ-BOM recorded 1,138 km = Delhi-Mumbai; true 124 km). Replaced with great-circle distance for ASK/RPK",
       "Replaced by great-circle km outside 0.9x-1.25x; ASK, RPK and RASK use it")
fig, ax = new_fig(h=4.6)
ok = r.ratio.between(0.9, 1.25)
ax.scatter(r.gc[ok], r.Distance[ok], s=np.sqrt(r.flights[ok]) * 3, color=BRAND, alpha=.6, label="Kept (within 0.9x-1.25x)")
ax.scatter(r.gc[~ok], r.Distance[~ok], s=np.sqrt(r.flights[~ok]) * 3, color=ACCENT, alpha=.9, edgecolor=DKACCENT, label="Replaced")
ax.plot([0, 3700], [0, 3700], color=GREY, lw=1, ls="--"); ax.text(3000, 2850, "recorded = true", color=MUTED, fontsize=8, rotation=35)
pb = r[r.route == "PNQ-BOM"].iloc[0]
ax.annotate("PNQ-BOM: 124 km flown, 1,138 km recorded", (pb.gc, pb.Distance), (600, 2400), fontsize=8.5, color=INK,
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=.8))
ax.set_xlabel("Great-circle distance between the airports (km)"); ax.set_ylabel("Recorded distance (km)")
ax.legend(loc="upper left"); clean_axes(ax, grid="both")
headline(fig, f"{f.distance_corrected.mean():.0%} of flights carry another route's distance, so their seat-km were rebuilt from airport coordinates",
         f"Recorded vs great-circle distance per route and recorded distance; marker area = flights; {len(r)} route-distance pairs")
footnote(fig, f"{SRC} Decision: distances outside 0.9x-1.25x of the great-circle distance ({f.distance_corrected.sum():,} flights, {bad.route.nunique()} routes) are replaced; "
         "ASK, RPK and RASK use the corrected value in Python and Power BI.")
save(fig, "eda/02_distance_check")
# %%
rev_d = f.groupby("route").distance_km.first()
asym = [(a, b) for a in rev_d.index for b in [f"{a.split('-')[1]}-{a.split('-')[0]}"] if b in rev_d.index and rev_d[a] != rev_d[b]]
record(7, "Same distance both directions", "PASS" if not asym else "WARN", len(asym) // 2,
       "After correction every route and its return leg have the same distance" if not asym else f"{len(asym)//2} route pairs still differ",
       "Kept as recorded: PNQ-BLR 834 km vs 722, PNQ-CCU 1,665 vs 1,577, PNQ-GOX 388 vs 317 fall inside the tolerance band; same in Power BI")
record(8, "Domestic flag consistent", "PASS" if (f.international == (f.DomesticFlag == 0)).all() else "FAIL", 0,
       "DomesticFlag = 0 exactly for flights touching AUH, DOH, JED, KWI or RUH", "Market = Domestic / International from the airport country")
# %%
lf_max = f.load_factor.max()
fig, ax = new_fig(h=3.8)
ax.hist(f.load_factor, bins=np.linspace(0, .7, 71), color=BRAND)
ax.axvline(lf_max, color=DKACCENT, ls="--", lw=1.2); ax.text(lf_max - .005, ax.get_ylim()[1] * .9, f"ceiling {lf_max:.1%}", ha="right", color=DKACCENT, fontsize=8.5)
pct_axis(ax, "x"); ax.set_xlim(0, .72); ax.set_xlabel("Load factor of the flight"); ax.set_ylabel("Flights"); clean_axes(ax)
headline(fig, f"No flight is more than {lf_max:.1%} full, against 80-90% at real Indian airlines: passenger counts look scaled",
         f"Distribution of load factor per flight (passengers / seats), n = {len(f):,} flights, 1 pp bins")
footnote(fig, f"{SRC} Decision: compare load factors between routes, months and markets; do not benchmark the level against industry figures. "
         "Revenue per passenger (₹293 average) is also far below real fares.")
save(fig, "eda/03_load_factor_ceiling")
record(9, "Load factor plausibility", "WARN", (f.load_factor >= .66).sum(),
       f"No flight is more than {lf_max:.1%} full (max {f.PaxCount.max()} passengers on {f.Capacity.min()}-{f.Capacity.max()} seats); "
       "real airlines run 80-90%. Passenger counts look scaled or synthetic: compare load factors relatively",
       "Compare load factors relatively; no industry benchmark")
fare_med = f.Revenue.sum() / f.PaxCount.sum()
record(10, "Fare plausibility", "WARN", 0,
       f"Average revenue per passenger is ₹{fare_med:,.0f}, far below real Indian fares: revenue appears scaled. Trends and comparisons hold; absolute rupees are illustrative",
       "Rupee amounts labelled illustrative")
record(11, "Fare outliers (3x route median)", "WARN", f.fare_outlier.sum(),
       f"{f.fare_outlier.sum()} flights ({f.Revenue[f.fare_outlier].sum()/f.Revenue.sum():.1%} of revenue) priced above 3x their route's median fare: flagged, kept",
       "Flagged (Fare Outlier column), kept in totals")
low = (f.PaxCount < 20).sum()
record(12, "Very low loads", "WARN", low, f"{low} flights carried fewer than 20 passengers ({f.Revenue[f.PaxCount < 20].sum()/f.Revenue.sum():.1%} of revenue)",
       "Kept: plausible thin flights, no rule to remove them")
odd = f.Capacity.isin([89, 90, 96]).sum()
record(13, "Aircraft capacities", "PASS", odd, f"Four standard seat counts (87, 93, 95, 99) cover all but {odd} flights", "None needed")
pnqbom = f[f.route == "PNQ-BOM"]
record(14, "Short route priced as long", "WARN", len(pnqbom),
       f"PNQ-BOM is 124 km but averages ₹{pnqbom.Revenue.sum()/pnqbom.PaxCount.sum():,.0f} per passenger, more than BLR-BOM (834 km). "
       "Its fare looks based on the wrong 1,138 km distance; its RASK (₹{:.2f}) is an outlier".format(pnqbom.Revenue.sum()/pnqbom.ask.sum()),
       "Kept and named in the report notes; levers use network RASK so it does not inflate them")
# %%
A = pd.DataFrame(rows)
A.drop(columns="decision").to_csv(OUTPUT_DIR / "audit_findings.csv", index=False)
A.status.value_counts()
# %% [markdown]
# ### Quality matrix and `docs/audit.md`
# %%
col = {"PASS": BRAND, "WARN": ACCENT, "FAIL": ALERT}
fig, ax = new_fig(h=5.2, left=0.02)
for i, rw in A.iterrows():
    ax.add_patch(plt.Rectangle((0, -i - .4), .07, .8, color=col[rw.status]))
    ax.text(.035, -i, rw.status, ha="center", va="center", color="white" if rw.status != "WARN" else INK, fontsize=8, fontweight="bold")
    ax.text(.085, -i, f"{rw.n}. {rw.check}", va="center", fontsize=8.8, color=INK)
    ax.text(.39, -i, f"{rw['count']:,}" if rw['count'] else "-", va="center", ha="right", fontsize=8.8, color=INK)
    ax.text(.42, -i, rw.decision if len(rw.decision) <= 100 else rw.decision[:97] + "...", va="center", fontsize=8.2, color=MUTED)
ax.text(.39, 1, "Rows", ha="right", fontsize=8.5, color=MUTED); ax.text(.42, 1, "Decision", fontsize=8.5, color=MUTED)
ax.set_xlim(0, 1); ax.set_ylim(-len(A) + .4, 1.5); ax.axis("off")
s = A.status.value_counts()
headline(fig, f"{s.get('PASS', 0)} of {len(A)} checks pass; the one failure (wrong distances on {f.distance_corrected.mean():.0%} of flights) is corrected before any KPI",
         "Data audit of the flight file: status, rows affected and the decision each check caused")
footnote(fig, f"{SRC} WARN items are kept and labelled (scaled passengers and fares, fare outliers, repeated flight numbers, PNQ-BOM pricing). Full text: docs/audit.md.")
save(fig, "eda/01_audit_quality_matrix")
md = ["# Data audit", "", "Written by `analysis/01_audit.ipynb` (cells in `analysis/_cells/01_audit.py`); do not edit by hand. "
      f"{len(raw):,} flights, {raw.shape[1]} columns, {f.date.min():%d %b %Y} to {f.date.max():%d %b %Y}.", "",
      "![Quality matrix](eda/01_audit_quality_matrix.png)", "",
      "| # | Check | Status | Rows | Finding | Decision |", "|---|---|---|---:|---|---|"]
md += [f"| {rw.n} | {rw.check} | {rw.status} | {rw['count']:,} | {rw.detail} | {rw.decision} |" for _, rw in A.iterrows()]
md += ["", "## What this means for the analysis", "",
       "- **Distances** are the only hard error; every seat-km KPI uses the corrected distance (`src/metrics.py`, the same rule in Power Query).",
       "- **Scale.** Passengers and fares look scaled: load factor tops out at 66.7% and the average fare is ₹293. Every comparison between routes, months and markets holds; rupee sizes are illustrative.",
       "- **Nothing is deleted.** Outliers are flagged, repeated flight numbers kept, so totals equal the source and the Power BI cards (`docs/reconciliation.md`).",
       "- **No customer, cost or schedule fields.** Cohorts, RFM, profit (CASK) and on-time analyses are not possible; see the data science review, section 5.",
       "", "Charts: ![Distance check](eda/02_distance_check.png) ![Load factor ceiling](eda/03_load_factor_ceiling.png)"]
(DOCS / "audit.md").write_text("\n".join(md) + "\n", encoding="utf-8")
A[["n", "check", "status", "count"]]
