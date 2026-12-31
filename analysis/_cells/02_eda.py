# %% [markdown]
# # 02 · EDA: network, demand trends and the RASK KPI
# Brief questions Q1 (network and routes), Q2 (demand trends) and Q3 (the RASK KPI). Findings go to `output/eda_findings.csv`,
# numbers the report reads to `output/eda_numbers.json`, charts to `docs/eda/` (04-09). The data start on 1 Jan 2024 and end on
# 31 May 2025, both full months, so no month is partial.
# %%
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from airline_common import *
f = flights()
NET = kpis(f)
# %% [markdown]
# ## Distributions and the calendar
# %%
fig, axs = new_fig(h=3.6, ncols=4)
panels = [("Passengers per flight", f.PaxCount, np.arange(0, 68, 2), None),
          ("Fare per passenger (₹, log scale)", f.fare, np.geomspace(20, 4000, 50), "log"),
          ("Flight distance (km, corrected)", f.distance_km, np.arange(0, 3700, 100), None),
          ("Seats per flight", f.Capacity, np.arange(85.5, 100.5, 1), None)]
for ax, (t, x, bins, sc) in zip(axs, panels):
    ax.hist(x, bins=bins, color=BRAND)
    if sc: ax.set_xscale("log")
    ax.set_title(t); clean_axes(ax); ax.set_yticks([])
    ax.axvline(x.median(), color=DKACCENT, lw=1.2, ls="--"); ax.text(x.median(), ax.get_ylim()[1] * .95, f" median {x.median():,.0f}", color=DKACCENT, fontsize=8, va="top")
headline(fig, f"Flights are similar in size (median {f.PaxCount.median():.0f} passengers on {f.Capacity.median():.0f} seats); fares and distances spread widely",
         f"Distribution of four flight-level fields, n = {len(f):,} flights; dashed line = median")
footnote(fig, f"{SRC} Passengers are left-skewed with a hard ceiling at 66 (see the audit); fares span two orders of magnitude, so routes are compared "
         "on RASK and yield, not on fare per passenger.")
save(fig, "eda/04_distributions")
# %%
cal = f.assign(m=f.month.dt.strftime("%b %y"), wd=f.date.dt.day_name().str[:3])
H = cal.groupby(["month", "wd"]).apply(lambda g: g.PaxCount.sum() / g.Capacity.sum(), include_groups=False).unstack()
H = H[["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]]; H.index = H.index.strftime("%b %y")
fig, ax = new_fig(h=5.4, left=0.08)
heat(ax, H * 100, fmt="{:.1f}", cmap=SEQ_LIGHT, cbar_label="Load factor (%)")
ax.set_xlabel(""); ax.set_ylabel(""); ax.tick_params(length=0)
wd_rng = (H.max(axis=1) - H.min(axis=1)).mean() * 100; mo_rng = (H.mean(axis=1).max() - H.mean(axis=1).min()) * 100
headline(fig, f"Load factor moves with the month (range {mo_rng:.1f} pp) far more than with the weekday (average spread {wd_rng:.1f} pp within a month)",
         "Load factor (passengers / seats, %) by departure month and weekday, all 40,175 flights; ColorBrewer Blues, darker = fuller")
footnote(fig, f"{SRC} Jul-Oct 2024 is the soft stretch; the weekday test is in notebook 05 (Q5). Decision: plan capacity by month, not by weekday.")
save(fig, "eda/05_month_weekday_heatmap")
# %% [markdown]
# ## Q1 · Network and route performance
# %%
R = f.groupby("route").apply(kpis, include_groups=False)
R["share"] = R.revenue / R.revenue.sum(); R = R.sort_values("revenue", ascending=False)
R["quadrant"] = quadrant(R, NET)
Q = R.groupby("quadrant").agg(routes=("share", "size"), revenue_share=("share", "sum"), lf=("lf", "mean"), rask=("rask", "median"))
display(R.head(10)[["flights", "revenue", "share", "lf", "fare", "rask", "stage_km", "quadrant"]]); display(Q)
R.to_csv(OUTPUT_DIR / "route_scorecard.csv")
n80 = int((R.share.cumsum() < .8).sum() + 1)
A = f.groupby("Origin").apply(kpis, include_groups=False).sort_values("revenue", ascending=False); A["share"] = A.revenue / A.revenue.sum()
CITY = pd.read_csv(DATA_DIR.parents[1] / "reference" / "airports.csv").set_index("IATA").City
top3 = list(A.index[:3]); hub = (f.Origin.isin(top3) | f.Destination.isin(top3)).mean()
finding("Q1", "Concentration", f"Top 10 routes earn {R.share.head(10).sum():.0%} of revenue; {n80} of {len(R)} routes make 80%. "
        f"{(R.flights < 100).sum()} thin routes (<100 flights) add only {R.share[R.flights < 100].sum():.1%}.")
finding("Q1", "Hubs", f"{CITY[top3[0]]} is the main hub: {A.share[top3[0]]:.0%} of revenue departs {top3[0]}, then {CITY[top3[1]]} {A.share[top3[1]]:.0%} and {CITY[top3[2]]} {A.share[top3[2]]:.0%}. "
        f"{hub:.0%} of flights touch {top3[0]}, {top3[1]} or {top3[2]}.")
finding("Q1", "Route quadrants", " | ".join(f"{q}: {int(r.routes)} routes, {r.revenue_share:.0%} of revenue" for q, r in Q.iterrows()))
rv = R[R.quadrant == "Review route"].head(4)
finding("Q1", "Routes to review", "Largest routes below the network on both load factor and RASK: " +
        ", ".join(f"{i} ({r.share:.1%} of revenue, LF {r.lf:.0%}, RASK ₹{r.rask:.3f})" for i, r in rv.iterrows()))
# %%
qcol = dict(zip(QUAD_ORDER, [BRAND, CAT[4], CAT[2], ACCENT]))
fig, ax = new_fig(h=5.0)
for q in QUAD_ORDER:
    s = R[R.quadrant == q]
    ax.scatter(s.lf, s.rask.clip(upper=.6), s=s.revenue / 2e5, color=qcol[q], alpha=.75, edgecolor="white", lw=.5)
    cx, cy = {"Star": (.655, .55), "Fill seats": (.45, .55), "Raise yield": (.655, .03), "Review route": (.45, .03)}[q]
    ax.text(cx, cy, f"{q}: {len(s)} routes, {s.share.sum():.0%} of revenue", color=qcol[q] if q != "Review route" else DKACCENT,
            fontsize=9, fontweight="bold", ha="right" if cx > .6 else "left")
ax.axvline(NET.lf, color=GREY, ls="--", lw=1); ax.axhline(NET.rask, color=GREY, ls="--", lw=1)
ax.text(NET.lf + .002, .58, f"network LF {NET.lf:.1%}", color=MUTED, fontsize=8); ax.text(.452, NET.rask + .01, f"network RASK ₹{NET.rask:.3f}", color=MUTED, fontsize=8)
for rt in list(R.index[:2]) + list(rv.index[:2]):
    ax.annotate(rt, (R.lf[rt], min(R.rask[rt], .6)), (5, 5), textcoords="offset points", fontsize=8, color=INK)
pct_axis(ax, "x"); ax.set_xlim(.44, .665); ax.set_ylim(0, .62)
ax.set_xlabel("Load factor"); ax.set_ylabel("RASK (₹ per seat-km, capped at 0.6)"); clean_axes(ax, grid="both")
headline(fig, f"{Q.routes['Star']:.0f} star routes earn {Q.revenue_share['Star']:.0%} of revenue; {Q.routes['Review route']:.0f} routes trail the network on both load factor and RASK",
         f"Each route's load factor and RASK against the network average, all flights Jan 2024 to May 2025; marker area = revenue; {len(R)} routes")
c = np.corrcoef(np.log(R.stage_km), np.log(R.rask))[0, 1]
footnote(fig, f"{SRC} Longer routes earn less per seat-km (log correlation {c:.2f}), so a low RASK on a long route is partly geometry: "
         "notebook 05 (Q4) compares at equal stage length. RASK above 0.6 is drawn at 0.6. Whether the labels are stable is tested in 05 (Q2).")
save(fig, "eda/06_route_quadrants")
finding("Q1", "Stage length", f"Longer routes earn less per seat-km (log correlation {c:.2f}). Compare RASK between routes of similar length.")
# %% [markdown]
# ## Q2 · Demand trends
# %%
Mo = f.groupby("month").apply(kpis, include_groups=False)
Y = f[f.date.dt.month <= 5].groupby(f.date.dt.year).apply(kpis, include_groups=False)
yoy = Y.loc[2025] / Y.loc[2024] - 1
display(Y.T)
pre, post = f[f.date < "2024-11-01"], f[f.date >= "2024-11-01"]
kp, kq = kpis(pre), kpis(post)
rp = f.assign(per=np.where(f.date >= "2024-11-01", "post", "pre")).groupby(["route", "per"]).apply(
    lambda g: g.Revenue.sum() / g.PaxCount.sum(), include_groups=False).unstack().dropna()
finding("Q2", "Growth Jan-May 2025 vs 2024", f"Flights {yoy.flights:+.0%}, passengers {yoy.pax:+.0%}, revenue {yoy.revenue:+.0%}, "
        f"average fare {yoy.fare:+.0%}, load factor {(Y.loc[2025].lf - Y.loc[2024].lf) * 100:+.1f} pp, RASK {yoy.rask:+.0%}.")
finding("Q2", "Fare step Nov 2024", f"Average fare rose from ₹{kp.fare:,.0f} (Jan-Oct 2024) to ₹{kq.fare:,.0f} from Nov 2024 ({kq.fare/kp.fare-1:+.0%}) "
        f"while load factor also rose ({kp.lf:.1%} to {kq.lf:.1%}). {(rp.post / rp.pre > 1.2).mean():.0%} of routes raised fares 20%+. Demand did not fall.")
lo = Mo.loc["2024-07-01":"2024-10-01"]
finding("Q2", "Seasonality", f"Weakest stretch Jul-Oct 2024: load factor {lo.pax.sum()/lo.seats.sum():.1%} and RASK ₹{lo.revenue.sum()/lo.ask.sum():.3f} "
        f"vs network {NET.lf:.1%} / ₹{NET.rask:.3f}. Strongest month: {Mo.rask.idxmax():%b %Y} (RASK ₹{Mo.rask.max():.3f}).")
wd = f.groupby(f.date.dt.dayofweek).PaxCount.mean(); chi = stats.kruskal(*[g.PaxCount.values for _, g in f.groupby(f.date.dt.dayofweek)])
finding("Q2", "Weekday", f"Passengers per flight range only {wd.min():.1f}-{wd.max():.1f} across the week: the difference is statistically real "
        f"(Kruskal p={chi.pvalue:.3g}, 40k flights) but only {wd.max()/wd.min()-1:.0%} from lowest to highest day. Not worth scheduling around.")
# %%
fig, axs = new_fig(h=5.6, nrows=3, sharex=True)
step = pd.Timestamp("2024-11-01")
axs[0].bar(Mo.index, Mo.pax / 1e3, width=22, color=BRAND); axs[0].set_title("Passengers per month ('000)")
axs[1].plot(Mo.index, Mo.fare, color=CAT[2], marker="o", ms=3.5); axs[1].set_title("Average fare per passenger (₹)"); axs[1].set_ylim(0, Mo.fare.max() * 1.15)
axs[2].plot(Mo.index, Mo.lf, color=CAT[2], marker="o", ms=3.5); axs[2].set_title("Load factor"); pct_axis(axs[2]); axs[2].set_ylim(.5, .65)
axs[1].hlines([kp.fare, kq.fare], [Mo.index[0], step], [step - pd.Timedelta(days=20), Mo.index[-1]], color=DKACCENT, lw=1.2, ls="--")
axs[1].text(step, kq.fare * 1.2, f"  fare step Nov 2024: ₹{kp.fare:,.0f} to ₹{kq.fare:,.0f} ({kq.fare/kp.fare-1:+.0%})", color=DKACCENT, fontsize=8.5)
for ax in axs:
    ax.axvline(step, color=GREY, lw=.8, ls=":"); clean_axes(ax); ax.axvspan(pd.Timestamp("2024-06-20"), pd.Timestamp("2024-10-15"), color=LTBRAND, alpha=.45, lw=0, zorder=0)
axs[2].text(pd.Timestamp("2024-07-01"), .51, "Jul-Oct soft season", color=MUTED, fontsize=8)
month_axis(axs[2], every=2)
headline(fig, f"Fares stepped up {kq.fare/kp.fare-1:.0%} from Nov 2024 and load factor still rose ({kp.lf:.1%} to {kq.lf:.1%}): demand held at higher prices",
         "Monthly passengers, average fare and load factor, Jan 2024 to May 2025 (17 full months); load factor axis starts at 50%")
footnote(fig, f"{SRC} Passenger bars start at zero; the load-factor panel uses a narrow scale to show a 5 pp swing. A rise in fare alongside a rise in load "
         "factor is an association across time, not evidence that demand is price-insensitive (notebook 05, Q3).")
save(fig, "eda/07_monthly_trend")
# %% [markdown]
# ## Q3 · KPI: RASK and its drivers
# %%
Mk = f.groupby("market").apply(kpis, include_groups=False); display(Mk.T)
rask25, rask24 = Y.loc[2025].rask, Y.loc[2024].rask
# decomposition of RASK change: RASK = seat-km LF x yield per RPK (log split)
lf_c = np.log((Y.loc[2025].rpk / Y.loc[2025].ask) / (Y.loc[2024].rpk / Y.loc[2024].ask))
yl_c = np.log(Y.loc[2025].yield_rpk / Y.loc[2024].yield_rpk)
finding("Q3", "RASK 2025", f"Jan-May 2025 RASK ₹{rask25:.3f} vs ₹{rask24:.3f} a year earlier ({rask25/rask24-1:+.0%}); target (+5%) ₹{rask24*1.05:.3f}: on target. "
        f"Yield explains {yl_c/(yl_c+lf_c):.0%} of the gain, seat-km load factor {lf_c/(yl_c+lf_c):.0%}.")
finding("Q3", "Domestic vs international", f"International is {Mk.loc['International','flights']/NET.flights:.0%} of flights and {Mk.loc['International','revenue']/NET.revenue:.0%} of revenue, "
        f"but load factor {Mk.loc['International','lf']:.0%} vs {Mk.loc['Domestic','lf']:.0%} and RASK ₹{Mk.loc['International','rask']:.3f} vs ₹{Mk.loc['Domestic','rask']:.3f} "
        f"(stage {Mk.loc['International','stage_km']:,.0f} km vs {Mk.loc['Domestic','stage_km']:,.0f} km).")
# %%
cols = {"lf": "Load factor", "fare": "Fare", "rask": "RASK", "yield_rpk": "Yield / RPK", "stage_km": "Stage km", "flights": "Flights", "revenue": "Revenue"}
C = R[list(cols)].rename(columns=cols).corr(method="spearman")
fig, ax = new_fig(h=4.6, left=0.2)
heat(ax, C, fmt="{:.2f}", cmap=DIV, center=0, vmin=-1, vmax=1, cbar_label="Spearman correlation", mask=np.triu(np.ones_like(C, dtype=bool), 1))
ax.tick_params(length=0)
headline(fig, f"Route economics track distance: stage length vs RASK {C.loc['Stage km', 'RASK']:+.2f}, vs fare {C.loc['Stage km', 'Fare']:+.2f}; load factor is unrelated to price ({C.loc['Load factor', 'Fare']:+.2f})",
         f"Spearman rank correlation between route-level KPIs, {len(R)} routes, Jan 2024 to May 2025; RdBu diverging, white = 0")
footnote(fig, f"{SRC} Rank correlation because revenue and flights are heavily skewed. Decision: compare RASK between routes of similar stage length "
         "(notebook 05, Q4), and read the quadrant chart with that in mind.")
save(fig, "eda/08_route_kpi_correlation")
# %%
fig, axs = new_fig(h=3.4, ncols=3, left=0.12, gridspec_kw={"wspace": 0.45})
mk = Mk.loc[["Domestic", "International"]]
for ax, (c, t, fm) in zip(axs, [("lf", "Load factor", lambda v: f"{v:.1%}"), ("rask", "RASK (₹ per seat-km)", lambda v: f"₹{v:.3f}"),
                                ("stage_km", "Average stage (km)", lambda v: f"{v:,.0f}")]):
    bar_h(ax, list(mk.index), mk[c].values, color=BRAND, highlight=[1], fmt=fm); ax.set_title(t)
headline(fig, f"International flights run {(mk.lf['Domestic'] - mk.lf['International']) * 100:.0f} pp emptier and earn {1 - mk.rask['International'] / mk.rask['Domestic']:.0%} less per seat-km, on stages {mk.stage_km['International'] / mk.stage_km['Domestic']:.1f}x as long",
         f"Domestic ({Mk.loc['Domestic','flights']:,.0f} flights) vs international ({Mk.loc['International','flights']:,.0f} flights), Jan 2024 to May 2025")
footnote(fig, f"{SRC} Part of the RASK gap is stage length (longer flights earn less per km); notebook 05 (Q4) tests the gap at equal distance.")
save(fig, "eda/09_market_compare")
# %%
F = pd.DataFrame(findings); F.to_csv(OUTPUT_DIR / "eda_findings.csv", index=False)
json.dump({"net": NET.to_dict(), "yoy": yoy.to_dict(), "Y": Y.to_dict(), "quadrants": Q.to_dict(), "pre": kp.to_dict(), "post": kq.to_dict(),
           "market": Mk.to_dict(), "n_routes": len(R), "n80": n80, "hub3": top3, "hub_city": CITY[top3[0]], "hub_share": A.share[top3[0]], "touch3": hub,
           "review_top": list(rv.index[:2]), "yield_share": yl_c / (yl_c + lf_c), "soft_lf": lo.pax.sum() / lo.seats.sum(), "rev_2024": f[f.date.dt.year == 2024].Revenue.sum()}, open(OUTPUT_DIR / "eda_numbers.json", "w"), default=float, indent=1)
pd.set_option("display.max_colwidth", None); F
