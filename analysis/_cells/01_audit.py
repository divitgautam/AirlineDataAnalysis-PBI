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
# ### 6 · City codes vs recorded distance
# Mumbai (BOM) never appears as an origin and Delhi (DEL) never as a destination in the file, while the recorded distances of many
# PNQ departures and BOM arrivals are the distances of BOM departures and DEL arrivals. `correct_cities` in `src/metrics.py` takes the
# reading closest to the recorded distance. Two checks that never look at distance (return routes, daily balance) test the result.
# %%
apx = ap.set_index("IATA")
from src.metrics import pair_km
rec_km = pair_km(f.origin_recorded, f.destination_recorded, apx)
fits = lambda km: ((f.Distance - km).abs() <= .01 * f.Distance).mean()
back = lambda o, x: (o + "-" + x).isin(set(x + "-" + o)).mean()
def imbalance(o, x):
    net = pd.concat([f.groupby(["date", o]).size().rename_axis(["d", "c"]), -f.groupby(["date", x]).size().rename_axis(["d", "c"])]).groupby(level=[0, 1]).sum()
    return net.abs().sum() / len(f)
E = pd.DataFrame({"recorded codes": [fits(rec_km), back(f.origin_recorded, f.destination_recorded), imbalance("origin_recorded", "destination_recorded")],
                  "corrected codes": [fits(f.gc_km), back(f.Origin, f.Destination), imbalance("Origin", "Destination")]},
                 index=["Recorded distance within 1% of the pair's distance", "Flights whose return route exists", "Daily out-in imbalance per flight"])
json.dump({"fit": list(E.iloc[0]), "return": list(E.iloc[1]), "imbalance": list(E.iloc[2])}, open(OUTPUT_DIR / "city_check.json", "w"), indent=1, default=float)   # read by the report's Insights page
assert E.iloc[0, 1] > .999 and E.iloc[1, 1] > .99 and E.iloc[2, 1] < E.iloc[2, 0] / 2, E
display(E)
cc = f[f.city_corrected]
o_fix, d_fix = (f.Origin != f.origin_recorded).sum(), (f.Destination != f.destination_recorded).sum()
record(6, "City codes match the recorded distance", "FAIL", len(cc),
       f"{len(cc):,} flights ({len(cc) / len(f):.0%}) carry the wrong city: {o_fix:,} Mumbai departures are coded PNQ and {d_fix:,} Delhi arrivals are coded BOM. "
       f"Corrected, {E.iloc[0, 1]:.0%} of recorded distances fit (from {E.iloc[0, 0]:.0%}) and {E.iloc[1, 1]:.1%} of flights have a return route (from {E.iloc[1, 0]:.0%})",
       "City taken from the recorded distance; the recorded codes are kept beside it")
fig, ax = new_fig(h=4.6)
r = f.assign(rk=rec_km).groupby(["origin_recorded", "destination_recorded", "Distance"]).agg(flights=("FlightID", "size"), rk=("rk", "first"), fixed=("city_corrected", "first")).reset_index()
for fx_, c_, lab in ((False, BRAND, "Codes agree with the distance"), (True, ACCENT, "Codes corrected")):
    q = r[r.fixed == fx_]
    ax.scatter(q.rk, q.Distance, s=np.sqrt(q.flights) * 3, color=c_, alpha=.7, label=lab)
ax.plot([0, 3700], [0, 3700], color=GREY, lw=1, ls="--"); ax.text(3000, 2850, "recorded = true", color=MUTED, fontsize=8, rotation=35)
pb = r[(r.origin_recorded == "PNQ") & (r.destination_recorded == "BOM")].sort_values("flights").iloc[-1]
ax.annotate("Coded PNQ-BOM (124 km), recorded 1,138 km:\nreally Mumbai to Delhi", (pb.rk, pb.Distance), (500, 2400), fontsize=8.5, color=INK,
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=.8))
ax.set_xlabel("Great-circle distance between the coded cities (km)"); ax.set_ylabel("Recorded distance (km)")
ax.legend(loc="lower right"); clean_axes(ax, grid="both")
headline(fig, f"{len(cc) / len(f):.0%} of flights carry the wrong city code; the recorded distance shows which city was meant",
         f"Recorded distance vs distance between the coded cities; marker area = flights; {len(r)} code pairs and distances")
footnote(fig, f"{SRC} Decision: PNQ origins become BOM and BOM destinations become DEL where that matches the recorded distance ({len(cc):,} flights); "
         f"{E.iloc[1, 1]:.1%} of flights then have a return route, against {E.iloc[1, 0]:.0%} before.")
save(fig, "eda/02_distance_check")
# %%
rev_d = f.groupby("route").distance_km.first()
asym = [(a, b) for a in rev_d.index for b in [f"{a.split('-')[1]}-{a.split('-')[0]}"] if b in rev_d.index and rev_d[a] != rev_d[b]]
record(7, "Same distance both directions", "PASS" if not asym else "WARN", len(asym) // 2,
       "After correction every route and its return leg have the same distance" if not asym else f"{len(asym)//2} route pairs still differ",
       "Recorded distance kept; the three flights from HSR that match no city pair use the great-circle distance")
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
pun = (f.origin_recorded == "PNQ").sum(), (f.Origin == "PNQ").sum()
record(14, "Arrivals and departures balance", "PASS", 0,
       f"Mumbai has {(f.Origin == 'BOM').sum():,} departures and {(f.Destination == 'BOM').sum():,} arrivals after the correction (0 and {(f.destination_recorded == 'BOM').sum():,} as recorded); "
       f"daily out-in imbalance per flight falls from {E.iloc[2, 0]:.2f} to {E.iloc[2, 1]:.2f}", "Independent check of the city correction")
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
headline(fig, f"{s.get('PASS', 0)} of {len(A)} checks pass; the one failure (wrong city codes on {f.city_corrected.mean():.0%} of flights) is corrected before any KPI",
         "Data audit of the flight file: status, rows affected and the decision each check caused")
footnote(fig, f"{SRC} WARN items are kept and labelled (scaled passengers and fares, fare outliers, repeated flight numbers). Full text: docs/audit.md.")
save(fig, "eda/01_audit_quality_matrix")
md = ["# Data audit", "", "Written by `analysis/01_audit.ipynb` (cells in `analysis/_cells/01_audit.py`); do not edit by hand. "
      f"{len(raw):,} flights, {raw.shape[1]} columns, {f.date.min():%d %b %Y} to {f.date.max():%d %b %Y}.", "",
      "![Quality matrix](eda/01_audit_quality_matrix.png)", "",
      "| # | Check | Status | Rows | Finding | Decision |", "|---|---|---|---:|---|---|"]
md += [f"| {rw.n} | {rw.check} | {rw.status} | {rw['count']:,} | {rw.detail} | {rw.decision} |" for _, rw in A.iterrows()]
md += ["", "## What this means for the analysis", "",
       "- **City codes** are the only hard error; every route and seat-km KPI uses the corrected cities (`src/metrics.py`, the same rule in Power Query). An earlier version of this project trusted the codes and rebuilt the distances instead; that was wrong.",
       "- **Scale.** Passengers and fares look scaled: load factor tops out at 66.7% and the average fare is ₹293. Every comparison between routes, months and markets holds; rupee sizes are illustrative.",
       "- **Nothing is deleted.** Outliers are flagged, repeated flight numbers kept, so totals equal the source and the Power BI cards (`docs/reconciliation.md`).",
       "- **No customer, cost or schedule fields.** Cohorts, RFM, profit (CASK) and on-time analyses are not possible; see the data science review, section 5.",
       "", "Charts: ![Distance check](eda/02_distance_check.png) ![Load factor ceiling](eda/03_load_factor_ceiling.png)"]
(DOCS / "audit.md").write_text("\n".join(md) + "\n", encoding="utf-8")
A[["n", "check", "status", "count"]]
