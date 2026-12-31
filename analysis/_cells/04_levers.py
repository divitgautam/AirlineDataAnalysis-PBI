# %% [markdown]
# # 04 · Profit levers (sized on the last 12 months, Jun 2024–May 2025)
#
# Each lever is sized transparently from actual flights, holding everything else equal. **Illustrative**: a size of prize, not a forecast;
# notebook 06 turns each lever into a test.
# 1. **Fill seats** on "Fill seats" routes (good RASK, low load factor) up to the network load factor, at each route's own fare.
# 2. **Lift yield** on "Raise yield" routes (full planes, low RASK) by 5% in fares, assuming the Nov 2024 evidence holds (demand did not fall).
# 3. **Re-deploy capacity** from the weakest "Review" routes (bottom quartile RASK), valued at the network-average RASK.
# 4. **International load factor** from its current level to halfway towards the domestic level.
# %%
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from airline_common import *
f = flights()
NET = kpis(f)
# %%
L12 = f[f.date > DATA_END - pd.DateOffset(months=12)]
NET12 = kpis(L12)
R = L12.groupby("route").apply(kpis, include_groups=False)
R["quadrant"] = quadrant(R, NET12)
fs = R[R.quadrant == "Fill seats"]
lever1 = ((NET12.lf - fs.lf).clip(lower=0) * fs.seats * fs.fare).sum()
ry = R[R.quadrant == "Raise yield"]; lever2 = 0.05 * ry.revenue.sum()
rv = R[R.quadrant == "Review route"]; weak = rv[rv.rask <= rv.rask.quantile(.25)]
# Value re-deployed seat-km at the NETWORK average RASK (conservative: Star routes earn more)
lever3 = (weak.ask.sum() * NET12.rask) - weak.revenue.sum()
I = kpis(L12[L12.market == "International"]); D = kpis(L12[L12.market == "Domestic"])
lever4 = ((D.lf - I.lf) / 2) * I.seats * I.fare
LV = pd.DataFrame([
    dict(lever="Fill seats on high-RASK routes", uplift=lever1, basis=f"{len(fs)} routes lifted to network LF {NET12.lf:.1%}", confidence="Medium"),
    dict(lever="5% fare rise on full, low-RASK routes", uplift=lever2, basis=f"{len(ry)} 'Raise yield' routes; Nov 2024 fare rise did not cut demand", confidence="Medium"),
    dict(lever="Re-deploy weakest route capacity", uplift=lever3, basis=f"{len(weak)} bottom-quartile review routes ({weak.flights.sum():,.0f} flights) flown at network-average RASK", confidence="Low-medium"),
    dict(lever="International load factor halfway to domestic", uplift=lever4, basis=f"LF {I.lf:.0%} to {(I.lf + D.lf) / 2:.0%}", confidence="Medium"),
])
LV["uplift_pct_of_revenue"] = LV.uplift / NET12.revenue
LV.to_csv(OUTPUT_DIR / "pbi_levers.csv", index=False); display(LV)
finding("Levers", "Sized on Jun 2024-May 2025", " | ".join(f"{r.lever}: +{Cr(r.uplift)} ({r.uplift_pct_of_revenue:.1%})" for _, r in LV.iterrows()) +
     f". Base revenue {Cr(NET12.revenue)}.")
F = pd.DataFrame(findings); F.to_csv(OUTPUT_DIR / "lever_findings.csv", index=False); F
# %%
# ---- facts for the Power BI report text (read by _build/build_report.py) ----
E = json.load(open(OUTPUT_DIR / "eda_numbers.json"))
Y24, Y25 = {k: v["2024"] for k, v in E["Y"].items()}, {k: v["2025"] for k, v in E["Y"].items()}
FA = pd.read_csv(OUTPUT_DIR / "pbi_forecast_2025.csv")
fa = FA[(FA.metric == "Revenue 2025 full year") & FA.scenario.str.startswith("A")].iloc[0]
fb = FA[(FA.metric == "Revenue 2025 full year") & FA.scenario.str.startswith("B")].iloc[0]
Q = pd.DataFrame(E["quadrants"]); Mk = pd.DataFrame(E["market"])
BT = pd.read_csv(OUTPUT_DIR / "forecast_backtest.csv")
chg = lambda a, b: f"{a / b - 1:+.0%}"
J = f[f.date.dt.month <= 5]
BR = bridge(J[J.date.dt.year == 2024], J[J.date.dt.year == 2025]); dR = BR["end"] - BR["start"]
facts = {
    "pax_yoy": chg(Y25["pax"], Y24["pax"]), "rev_yoy": chg(Y25["revenue"], Y24["revenue"]),
    "fare_step": f"{E['post']['fare'] / E['pre']['fare'] - 1:.0%}", "lf_yoy_pp": f"{(Y25['lf'] - Y24['lf']) * 100:+.1f}",
    "lf_2025": f"{Y25['lf']:.1%}", "rask_2025": f"Rs {Y25['rask']:.3f}", "rask_yoy": chg(Y25["rask"], Y24["rask"]),
    "rask_status": "on target" if Y25["rask"] >= Y24["rask"] * 1.05 else "below target",
    "f25_a": f"Rs {fa.p50 / 1e7:.1f} Cr", "f25_b": f"Rs {fb.p50 / 1e7:.1f} Cr",
    "growth_new": f"{BR['new'] / dR:.0%}", "growth_pax": f"{BR['volume'] / dR:.0%}", "growth_fare": f"{BR['price'] / dR:.0%}",
    "bt_err": f"{BT.model.sum() / BT.actual.sum() - 1:+.1%}", "bt_naive": f"{BT.naive_last3.sum() / BT.actual.sum() - 1:+.1%}",
    "findings": [
        ["1. Growth came from routes, volume and fares. ", f"Revenue {chg(Y25['revenue'], Y24['revenue'])} on passengers {chg(Y25['pax'], Y24['pax'])}: "
         f"new routes {BR['new'] / dR:.0%} of the gain, passengers {BR['volume'] / dR:.0%}, fares {BR['price'] / dR:.0%}."],
        [f"2. {E['hub_city']} is the hub. ", f"{E['hub_share']:.0%} of revenue departs {E['hub3'][0]}; {E['touch3']:.0%} of flights touch {E['hub3'][0]}, {E['hub3'][1]} or {E['hub3'][2]}. {E['n80']} of {E['n_routes']} routes earn 80%."],
        [f"3. {Q.routes['Star']:.0f} star routes carry {Q.revenue_share['Star']:.0%} of revenue. ", f"{Q.routes['Review route']:.0f} routes sit below the network on both load factor and RASK ({Q.revenue_share['Review route']:.0%} of revenue), led by {E['review_top'][0]} and {E['review_top'][1]}."],
        ["4. RASK is on target. ", f"Rs {Y25['rask']:.3f} per seat-km in 2025, {chg(Y25['rask'], Y24['rask'])} vs last year; yield explains {E['yield_share']:.0%} of the gain."],
        ["5. International flies emptier. ", f"Load factor {Mk['lf']['International']:.0%} vs {Mk['lf']['Domestic']:.0%} domestic; its lower RASK is mostly longer stages."],
        ["6. Summer is the soft spot. ", f"Jul to Oct 2024 ran at {E['soft_lf']:.1%} load factor and the lowest RASK; there is no weekday pattern worth scheduling around."],
        ["7. 2025 outlook: ", f"about Rs {fa.p50 / 1e7:.1f} Cr revenue if fares hold, Rs {fb.p50 / 1e7:.1f} Cr if they settle, vs Rs {E['rev_2024'] / 1e7:.1f} Cr in 2024."],
        ["8. Biggest lever: ", f"move capacity off the weakest routes (+Rs {LV.uplift.iloc[2] / 1e7:.2f} Cr a year), then a 5% fare rise on full, low-RASK routes (+Rs {LV.uplift.iloc[1] / 1e7:.2f} Cr)."],
    ],
    "data_notes": [
        ["City codes corrected. ", f"{f.city_corrected.sum():,} flights ({f.city_corrected.mean():.0%}) carried the wrong city: Mumbai departures were coded PNQ (Pune) and Delhi arrivals BOM (Mumbai). The recorded distance shows the right one."],
        ["How we know. ", f"As recorded, no flight ever leaves Mumbai or lands in Delhi. Corrected, {(f.Origin + '-' + f.Destination).isin(set(f.Destination + '-' + f.Origin)).mean():.1%} of flights have a return route (from {(f.origin_recorded + '-' + f.destination_recorded).isin(set(f.destination_recorded + '-' + f.origin_recorded)).mean():.0%}). The recorded codes stay in the model."],
        ["Scaled figures. ", "No flight exceeds 66.7% load and fares average Rs 293 per passenger: passengers and revenue look scaled. Comparisons hold; absolute values are illustrative."],
        ["Fare outliers flagged. ", f"{f.fare_outlier.sum()} flights priced above 3x their route's median fare ({f.Revenue[f.fare_outlier].sum() / f.Revenue.sum():.1%} of revenue) are flagged, not removed."],
        ["Repeated flight numbers. ", f"{f.duplicated(['date', 'FlightNumber', 'Origin', 'Destination']).sum()} flights share a number, date and route with another flight but differ in seats, passengers and revenue: kept as separate flights."],
        ["Definitions. ", "ASK = seats x km, RPK = passengers x km, RASK = revenue / ASK. Dates run 1 Jan 2024 to 31 May 2025; year-on-year compares Jan to May."],
    ],
}
json.dump(facts, open(OUTPUT_DIR / "report_facts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
facts["findings"][:3]
# %% [markdown]
# ## Levers chart (illustrative sizing)
# %%
L = LV.sort_values("uplift", ascending=False)
fig, ax = new_fig(h=3.0, left=0.3)
bar_h(ax, [f"{r.lever}\n({r.confidence.lower()} confidence)" for _, r in L.iterrows()], L.uplift.values / 1e7, color=BRAND, highlight=[0],
      fmt=lambda v: f"+₹{v:.2f} Cr ({v * 1e7 / NET12.revenue:.1%})")
headline(fig, f"Moving capacity off the {len(weak)} weakest routes is the largest lever: +{Cr(lever3)} a year, illustrative, before any test",
         f"Annual revenue uplift of four levers sized on Jun 2024 to May 2025 (base {Cr(NET12.revenue)}), each holding everything else equal")
footnote(fig, f"{SRC} Illustrative size of prize, not a forecast; levers overlap and do not add. {SCALED} "
         "Each lever becomes a controlled test in notebook 06 (unit, metric, MDE, sample size, decision rule).")
save(fig, "ds/levers_sized")
