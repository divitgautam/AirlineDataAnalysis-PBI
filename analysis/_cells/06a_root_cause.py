# %% [markdown]
# # 06 · Deep dives
# What the data supports: (a) root cause of the revenue and RASK change (bridge: volume / route mix / like-for-like fare / new and
# dropped routes; route contributions; drivers of flight load factor), (b) network economics (stage-length pricing curve and its
# outliers; does the season repeat?), (c) recommendations framed as tests with sample sizes. Ends with the analyses considered
# and rejected. Everything is observational and labelled illustrative where rupees appear.
# %%
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm
from airline_common import *
f = flights()
NET = kpis(f)
rng = np.random.default_rng(7)
RES = json.load(open(DOCS / "ds" / "results.json"))
# %% [markdown]
# ## 6a.1 · Revenue bridge, Jan-May 2024 to Jan-May 2025
# Revenue = sum over routes of passengers x fare. For routes flown in both periods:
# **volume** = change in total passengers at the 2024 average fare of those routes; **route mix** = 2025 passengers x (fare of the 2025 route
# mix at 2024 fares - 2024 average fare); **like-for-like fare** = sum of 2025 passengers x (2025 fare - 2024 fare) per route. New and dropped
# routes enter whole. The parts add exactly to the change. Whiskers: 95% week-block bootstrap (300 draws).
# %%
J = f[f.date.dt.month <= 5].assign(y=lambda x: x.date.dt.year)
def bridge(a, b):
    """a = 2024 flights, b = 2025 flights -> dict of bridge parts (rupees)."""
    pa, pb = a.groupby("route").PaxCount.sum(), b.groupby("route").PaxCount.sum()
    ra, rb = a.groupby("route").Revenue.sum(), b.groupby("route").Revenue.sum()
    cont = pa.index.intersection(pb.index); fa, fb = ra[cont] / pa[cont], rb[cont] / pb[cont]
    avg_a = ra[cont].sum() / pa[cont].sum(); Pb = pb[cont].sum()
    vol = (Pb - pa[cont].sum()) * avg_a
    mix = Pb * ((pb[cont] * fa).sum() / Pb - avg_a)
    price = (pb[cont] * (fb - fa)).sum()
    new = rb[pb.index.difference(pa.index)].sum(); drop = -ra[pa.index.difference(pb.index)].sum()
    return dict(volume=vol, mix=mix, price=price, new=new, dropped=drop, start=ra.sum(), end=rb.sum())
a24, a25 = J[J.y == 2024], J[J.y == 2025]
BR = bridge(a24, a25)
assert abs(BR["start"] + BR["volume"] + BR["mix"] + BR["price"] + BR["new"] + BR["dropped"] - BR["end"]) < 1
wk = lambda df: df.date.dt.to_period("W")
def wres(df, seed):
    u = wk(df).unique(); pick = np.random.default_rng(seed).choice(len(u), len(u)); w = wk(df)
    return pd.concat([df[w == u[k]] for k in pick])
BB = pd.DataFrame([bridge(wres(a24, i), wres(a25, 5000 + i)) for i in range(300)])
parts = ["volume", "mix", "price", "new", "dropped"]
ci = {k: np.percentile(BB[k], [2.5, 97.5]) for k in parts}
n_new = len(a25.route.unique()) - len(set(a25.route) & set(a24.route)); n_drop = len(set(a24.route) - set(a25.route))
pd.Series(BR).map(Cr)
# %%
fig, ax = new_fig(h=4.4, left=0.04)
labels = ["Passenger\nvolume", "Route mix", "Like-for-like\nfare", f"New routes\n({n_new})", f"Dropped routes\n({n_drop})"]
waterfall(ax, labels, [BR[k] / 1e7 for k in parts], start_label="Jan-May 2024", start=BR["start"] / 1e7, end_label="Jan-May 2025",
          fmt=lambda v: f"{v:+.2f}", total_fmt=lambda v: f"₹{v:.2f} Cr", err=[tuple(ci[k] / 1e7) for k in parts])
chg_ = BR["end"] / BR["start"] - 1
headline(fig, f"Revenue {chg_:+.0%}: {n_new} new routes added {Cr(BR['new'])}, more passengers {Cr(BR['volume'])} and like-for-like fares {Cr(BR['price'])}; fares are {BR['price'] / (BR['end'] - BR['start']):.0%} of the growth",
         "Revenue bridge Jan-May 2024 to Jan-May 2025 (₹ crore): volume, route mix and fare on routes flown in both periods, plus new and dropped routes; whiskers = 95% week-block bootstrap")
footnote(fig, f"{SRC} {SCALED} Like-for-like fare is the fare change within each route, so it excludes the shift towards longer or shorter routes (mix). "
         f"Decision: 'price-led growth' overstates it: new routes and volume add more than fares. The report's insight text should say growth came from network expansion and fares together.")
save(fig, "ds/rca_revenue_bridge")
RES["bridge"] = {k: float(v) for k, v in BR.items()} | {"ci": {k: list(map(float, v)) for k, v in ci.items()}, "new_routes": n_new, "dropped_routes": n_drop}
# %% [markdown]
# ## 6a.2 · Which routes carried the like-for-like fare gain?
# Contribution of each continuing route to the like-for-like fare effect (2025 passengers x fare change). Breadth matters: a fare gain from
# a handful of routes is a pricing event; a broad one is a network-wide policy.
# %%
pa, pb = a24.groupby("route").PaxCount.sum(), a25.groupby("route").PaxCount.sum()
ra, rb = a24.groupby("route").Revenue.sum(), a25.groupby("route").Revenue.sum()
cont = pa.index.intersection(pb.index)
contrib = (pb[cont] * (rb[cont] / pb[cont] - ra[cont] / pa[cont])).sort_values(ascending=False)
top = pd.concat([contrib.head(10), pd.Series({f"Other {len(contrib) - 12} routes": contrib.iloc[10:-2].sum()}), contrib.tail(2)])
share_pos = (contrib > 0).mean(); top10_share = contrib.head(10).sum() / contrib.sum()
fig, ax = new_fig(h=4.6, left=0.16)
y = np.arange(len(top)); ax.barh(y, top.values / 1e5, color=[GOOD if v >= 0 else BAD for v in top.values], height=.68)
for yi, v in zip(y, top.values / 1e5):
    ax.text(v + (1 if v >= 0 else -1) * top.abs().max() / 1e5 * .012, yi, f"{v:+,.1f} L", va="center", ha="left" if v >= 0 else "right", fontsize=8.5)
ax.set_yticks(y, top.index); ax.invert_yaxis(); ax.axvline(0, color=GREY, lw=.8); ax.xaxis.set_visible(False)
ax.spines[["bottom", "left"]].set_visible(False); ax.tick_params(length=0)
headline(fig, f"The fare gain is broad: {share_pos:.0%} of {len(contrib)} continuing routes raised revenue per passenger, and the top 10 supply {top10_share:.0%} of the {Cr(contrib.sum())}",
         "Contribution of each route to the like-for-like fare effect, Jan-May 2025 vs 2024 (₹ lakh = 2025 passengers x change in fare); blue up, red-orange down")
footnote(fig, f"{SRC} {SCALED} Decision: treat the Nov 2024 fare step as a network-wide policy that held; the routes where fares fell are candidates for the fill-seats test.")
save(fig, "ds/rca_fare_contribution")
RES["fare_contrib"] = dict(routes=len(contrib), share_positive=float(share_pos), top10_share=float(top10_share), top=[[k, float(v)] for k, v in contrib.head(5).items()])
# %% [markdown]
# ## 6a.3 · What explains a flight's load factor?
# Flight-level OLS: load factor ~ route + month + weekday + aircraft size (seat count). Type II sums of squares give each driver's share of the
# variance; the residual is what none of them explains. Large n makes every p-value tiny, so the effect size (share of variance) is what counts.
# %%
g = f.assign(mo=f.month.dt.strftime("%Y-%m"), wd=f.date.dt.dayofweek, cap=f.Capacity.astype(str))
ols = smf.ols("load_factor ~ C(route) + C(mo) + C(wd) + C(cap)", g).fit()
av = anova_lm(ols, typ=2); tot_ss = ((g.load_factor - g.load_factor.mean()) ** 2).sum()
share = (av.sum_sq / tot_ss).rename({"C(route)": "Route", "C(mo)": "Month", "C(wd)": "Weekday", "C(cap)": "Aircraft size", "Residual": "Unexplained (flight-to-flight)"})
display(av); print(f"R² {ols.rsquared:.3f}")
fig, ax = new_fig(h=3.0, left=0.24)
order = share.sort_values(ascending=False)
bar_h(ax, list(order.index), order.values * 100, color=BRAND, highlight=[list(order.index).index("Unexplained (flight-to-flight)")], fmt=lambda v: f"{v:.1f}%")
headline(fig, f"{share['Unexplained (flight-to-flight)']:.0%} of the variation in a flight's load factor is flight-to-flight noise; route explains {share['Route']:.1%} and month {share['Month']:.1%}",
         f"Share of the variance in flight load factor attributed to each driver (type II sums of squares, OLS with all four), n = {len(g):,} flights; R² = {ols.rsquared:.2f}")
footnote(fig, f"{SRC} Shares do not add to 100% when drivers overlap (route and month are almost independent here). Decision: judge routes on months of flights, "
         "not single departures; the fill-seats and fare tests need many flights per arm (6c).")
save(fig, "ds/rca_load_factor_drivers")
RES["lf_drivers"] = {k: float(v) for k, v in share.items()} | {"r2": float(ols.rsquared)}
lf_resid_sd = float(np.sqrt(ols.mse_resid))
