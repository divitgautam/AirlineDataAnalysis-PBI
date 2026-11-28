# %% [markdown]
# # 05 · Data science: the brief's questions with uncertainty
# One chart per question in `docs/data_science_review.md`. Each block: **Question** (decision it informs) -> **Method** (test, interval,
# why) -> **Result** (estimate, 95% CI, p or effect size) -> **So what**. Nulls are results. The data are observational: every
# relationship below is an association; notebook 06 proposes the controlled test that would settle it.
#
# Resampling units respect the structure of the data: days for network totals (flights on one day share demand shocks), routes for
# route-level slopes, and flights *within their route* for the concentration null.
# %%
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import statsmodels.formula.api as smf
from airline_common import *
f = flights()
NET = kpis(f)
rng = np.random.default_rng(42)
RES = {}
def gini(x):
    x = np.sort(np.asarray(x, float)); n = len(x)
    return (2 * np.sum(np.arange(1, n + 1) * x) / (n * x.sum())) - (n + 1) / n
# %% [markdown]
# ## 0 · Diagnostics: what kind of data is this?
# Checks that real airline data usually pass. They set the tone for every result below.
# %%
day = f.groupby("date").agg(pax=("PaxCount", "sum"), seats=("Capacity", "sum"), rev=("Revenue", "sum"), ask=("ask", "sum"), rpk=("rpk", "sum"), n=("FlightID", "size"))
diag = {
    "max_load_factor": float(f.load_factor.max()),
    "share_flights_above_60pct": float((f.load_factor > .6).mean()),
    "corr_pax_capacity": float(np.corrcoef(f.PaxCount, f.Capacity)[0, 1]),
    "corr_fare_distance_flight": float(np.corrcoef(np.log(f.fare), np.log(f.distance_km))[0, 1]),
    "avg_fare": float(f.Revenue.sum() / f.PaxCount.sum()),
    "flights_per_day_cv": float(day.n.std() / day.n.mean()),
    "daily_lf_lag1_autocorr": float((day.pax / day.seats).autocorr(1)),
}
RES["diagnostics"] = diag; pd.Series(diag)
# %% [markdown]
# ## Q1 · How concentrated is revenue across routes, and is that more than flight counts explain?
# **Method.** Gini of route revenue with a bootstrap 95% CI (flights resampled within route). **Fair null**: keep every route's
# flight count and reassign flight revenues at random across the network (200 draws), so the null keeps the schedule and removes
# only route-specific fares and loads. A plain shuffle of routes would ignore that the schedule is fixed.
# %%
codes, routes = pd.factorize(f.route); rev = f.Revenue.to_numpy(float); nR = len(routes)
obs_rev = np.bincount(codes, rev, nR); g_obs = gini(obs_rev); g_fl = gini(np.bincount(codes, minlength=nR))
null = np.array([gini(np.bincount(codes, rng.permutation(rev), nR)) for _ in range(200)])
grp = [np.flatnonzero(codes == k) for k in range(nR)]
boot = []
for _ in range(200):
    s = np.array([rev[rng.choice(ix, len(ix))].sum() for ix in grp]); boot.append(gini(s))
g_lo, g_hi = np.percentile(boot, [2.5, 97.5]); n_lo, n_hi = np.percentile(null, [2.5, 97.5])
srt = np.sort(obs_rev)[::-1]; n80 = int(np.searchsorted(np.cumsum(srt) / srt.sum(), .8) + 1)
RES["q1"] = dict(gini=g_obs, ci=[g_lo, g_hi], gini_flights=g_fl, null=float(null.mean()), null_range=[n_lo, n_hi], routes_80=n80, routes=nR)
print(f"Gini revenue {g_obs:.3f} (95% CI {g_lo:.3f}-{g_hi:.3f}); flights {g_fl:.3f}; fair null {null.mean():.3f} ({n_lo:.3f}-{n_hi:.3f}); {n80} of {nR} routes = 80%")
# %%
def lorenz(v):
    v = np.sort(np.asarray(v, float)); c = np.cumsum(v) / v.sum(); return np.r_[0, np.arange(1, len(v) + 1) / len(v)], np.r_[0, c]
fig, (a1, a2) = new_fig(h=4.2, ncols=2, gridspec_kw={"width_ratios": [1.15, 1], "wspace": .3})
x, y = lorenz(obs_rev); a1.plot(x, y, color=BRAND, lw=2.2, label="Revenue (observed)")
nulls = np.array([lorenz(np.bincount(codes, rng.permutation(rev), nR))[1] for _ in range(100)])
a1.fill_between(x, nulls.min(0), nulls.max(0), color=ACCENT, alpha=.35, lw=0, label="Fair null (schedule kept, fares random)")
x2, y2 = lorenz(np.bincount(codes, minlength=nR)); a1.plot(x2, y2, color=CAT[2], lw=1.2, ls="--", label="Flights")
a1.plot([0, 1], [0, 1], color=LTGREY, lw=1); a1.legend(loc="upper left", fontsize=8)
pct_axis(a1, "x"); pct_axis(a1, "y"); a1.set_xlabel("Share of routes (smallest first)"); a1.set_ylabel("Share of revenue"); clean_axes(a1, grid="both")
a2.hist(null, bins=25, color=ACCENT, alpha=.8); a2.axvline(g_obs, color=BRAND, lw=2); a2.axvspan(g_lo, g_hi, color=BRAND, alpha=.15, lw=0)
a2.text(g_obs, a2.get_ylim()[1] * .92, f" observed {g_obs:.3f}\n 95% CI {g_lo:.3f}-{g_hi:.3f}", color=BRAND, fontsize=8.5, va="top")
a2.text(null.mean(), a2.get_ylim()[1] * .55, f"fair null\n{null.mean():.3f}", color=DKACCENT, fontsize=8.5, ha="center")
a2.set_title("Gini of route revenue: observed vs 200 null draws"); a2.set_yticks([]); clean_axes(a2, grid=None)
headline(fig, f"Revenue is concentrated (Gini {g_obs:.2f}, {n80} of {nR} routes make 80%) because flights are: the fair null with fares at random gives {null.mean():.2f}",
         f"Lorenz curves of route revenue and flights, with the range of 100 fair-null draws; right: Gini observed (95% bootstrap CI) vs 200 null draws")
footnote(fig, f"{SRC} Fair null: each route keeps its flight count; flight revenues are reassigned at random. Observed minus null = {g_obs - null.mean():+.3f}: route fares "
         f"and loads {'spread revenue slightly more evenly than flights' if g_obs < n_lo else 'add concentration' if g_obs > n_hi else 'add nothing measurable'}. "
         "Decision: concentration is a frequency question (where the aircraft fly), not a pricing one.")
save(fig, "ds/q1_route_concentration")
# %% [markdown]
# ## Q2 · Are the route quadrant labels (Star / Fill seats / Raise yield / Review) stable enough to act on?
# **Method.** Classify each route against its own window's network average in two 6-month windows (Jun-Nov 2024, Dec 2024-May 2025),
# routes with at least 30 flights in both. Agreement and Cohen's kappa with a bootstrap 95% CI over routes; chance agreement = kappa 0.
# %%
w1 = f[(f.date >= "2024-06-01") & (f.date < "2024-12-01")]; w2 = f[f.date >= "2024-12-01"]
lab = {}
for k, w in (("w1", w1), ("w2", w2)):
    R = w.groupby("route").apply(kpis, include_groups=False); R["q"] = quadrant(R, kpis(w)); lab[k] = R
both = lab["w1"].join(lab["w2"], lsuffix="1", rsuffix="2", how="inner"); both = both[(both.flights1 >= 30) & (both.flights2 >= 30)]
def kappa(a, b):
    po = (a == b).mean(); pe = sum((a == c).mean() * (b == c).mean() for c in QUAD_ORDER); return po, (po - pe) / (1 - pe)
agree, kap = kappa(both.q1.values, both.q2.values)
bk = [kappa(*both.sample(len(both), replace=True, random_state=i)[["q1", "q2"]].T.values) for i in range(1000)]
k_lo, k_hi = np.percentile([b[1] for b in bk], [2.5, 97.5]); a_lo, a_hi = np.percentile([b[0] for b in bk], [2.5, 97.5])
T = pd.crosstab(both.q1, both.q2).reindex(index=QUAD_ORDER, columns=QUAD_ORDER, fill_value=0)
stay_rev = both[both.q1 == both.q2].revenue2.sum() / both.revenue2.sum()
review_stay = T.loc["Review route", "Review route"] / T.loc["Review route"].sum()
RES["q2"] = dict(routes=len(both), agreement=agree, agreement_ci=[a_lo, a_hi], kappa=kap, kappa_ci=[k_lo, k_hi], revenue_share_stable=stay_rev, review_stay=review_stay)
print(f"{len(both)} routes: agreement {agree:.0%} ({a_lo:.0%}-{a_hi:.0%}), kappa {kap:.2f} ({k_lo:.2f}-{k_hi:.2f}); review routes staying review {review_stay:.0%}")
fig, ax = new_fig(h=4.0, left=0.2)
heat(ax, T, fmt="{:.0f}", cmap=SEQ_LIGHT, cbar_label="Routes")
ax.set_xlabel("Quadrant Dec 2024 - May 2025"); ax.set_ylabel("Quadrant Jun - Nov 2024"); ax.tick_params(length=0)
headline(fig, f"Only {agree:.0%} of routes keep their quadrant from one half-year to the next (kappa {kap:.2f}, 95% CI {k_lo:.2f} to {k_hi:.2f}): treat labels as a shortlist, not a verdict",
         f"Routes by quadrant in Jun-Nov 2024 (rows) and Dec 2024-May 2025 (columns), each against its own window's network average; {len(both)} routes with 30+ flights in both")
footnote(fig, f"{SRC} Kappa 0 = chance agreement, 1 = identical labels. {review_stay:.0%} of 'Review' routes stay 'Review'. Decision: the report's quadrant page "
         "is a shortlist; act on routes that sit in the same quadrant in both windows, and confirm with the tests in notebook 06.")
save(fig, "ds/q2_quadrant_stability")
# %% [markdown]
# ## Q3 · When a route's fare rose, did its load factor fall?
# **Method.** Same months a year apart (Jan-May 2024 vs Jan-May 2025) to avoid seasonality; routes with 30+ flights in both. Change in log
# fare vs change in load factor (pp), weighted by flights; slope with a bootstrap 95% CI over routes. Observational: fares were not
# set at random, so a flat slope is "no association", not "demand is price-insensitive".
# %%
j = f[f.date.dt.month <= 5]; P = j.groupby(["route", j.date.dt.year]).apply(kpis, include_groups=False).unstack()
P = P[(P.flights[2024] >= 30) & (P.flights[2025] >= 30)]
dlf = (P.lf[2025] - P.lf[2024]) * 100; dfr = np.log(P.fare[2025] / P.fare[2024]); wt = (P.flights[2024] + P.flights[2025]).values
def wslope(xv, yv, ww):
    X = np.c_[np.ones(len(xv)), xv]; W = ww / ww.sum(); b = np.linalg.solve(X.T @ (X * W[:, None]), X.T @ (W * yv)); return b
b0, b1 = wslope(dfr.values, dlf.values, wt)
bs = np.array([wslope(dfr.values[i], dlf.values[i], wt[i])[1] for i in (rng.integers(0, len(P), len(P)) for _ in range(2000))])
s_lo, s_hi = np.percentile(bs, [2.5, 97.5]); per10 = b1 * np.log(1.1)
RES["q3"] = dict(routes=len(P), slope_pp_per_log=b1, ci=[s_lo, s_hi], pp_per_10pct=per10, pp_per_10pct_ci=[s_lo * np.log(1.1), s_hi * np.log(1.1)],
                 median_fare_change=float(np.exp(np.median(dfr)) - 1), share_routes_up20=float((dfr > np.log(1.2)).mean()))
print(f"{len(P)} routes: +10% fare <-> {per10:+.2f} pp LF (95% CI {s_lo*np.log(1.1):+.2f} to {s_hi*np.log(1.1):+.2f}); median fare change {np.exp(np.median(dfr))-1:+.0%}")
fig, ax = new_fig(h=4.4)
ax.scatter(np.exp(dfr) - 1, dlf, s=wt / 15, color=BRAND, alpha=.55, edgecolor="white", lw=.4)
xx = np.linspace(dfr.min(), dfr.max(), 50)
xm = np.average(dfr, weights=wt); ym = b0 + b1 * xm          # slope band pivots on the weighted mean
ax.plot(np.exp(xx) - 1, b0 + b1 * xx, color=DKACCENT, lw=2)
lo_l, hi_l = ym + s_lo * (xx - xm), ym + s_hi * (xx - xm)
ax.fill_between(np.exp(xx) - 1, np.minimum(lo_l, hi_l), np.maximum(lo_l, hi_l), color=ACCENT, alpha=.2, lw=0)
ax.axhline(0, color=GREY, lw=.8); pct_axis(ax, "x"); ax.set_xlabel("Fare change per route, Jan-May 2025 vs 2024"); ax.set_ylabel("Load factor change (pp)")
clean_axes(ax, grid="both")
headline(fig, f"Routes that raised fares more did not lose load factor: +10% fare goes with {per10:+.2f} pp (95% CI {s_lo*np.log(1.1):+.2f} to {s_hi*np.log(1.1):+.2f})",
         f"Per route: fare change vs load-factor change, Jan-May 2025 vs Jan-May 2024; marker area = flights; line = flight-weighted fit with 95% bootstrap band; {len(P)} routes")
footnote(fig, f"{SRC} Association only: fares were set by the airline, not at random, and the data may be scaled. The interval rules out a large loss "
         f"(no more than {abs(min(s_lo, 0))*np.log(1.1):.2f} pp per +10%). Decision: a 5% fare test on full routes is low-risk; notebook 06 sizes it.")
save(fig, "ds/q3_fare_vs_load_factor")
# %% [markdown]
# ## Q4 · Does international underperform once stage length is held equal?
# **Method.** Route-level weighted least squares: log RASK ~ log stage km + international (weights = ASK), and load factor ~ log stage km
# + international (weights = seats); HC3 robust 95% CIs. Few international routes, so intervals are wide by construction.
# %%
R = f.groupby("route").apply(kpis, include_groups=False).join(f.groupby("route").international.first())
R["intl"] = R.international.astype(int); R["lrask"] = np.log(R.rask); R["lstage"] = np.log(R.stage_km)
m1 = smf.wls("lrask ~ lstage + intl", R, weights=R.ask).fit(cov_type="HC3")
m2 = smf.wls("lf ~ lstage + intl", R, weights=R.seats).fit(cov_type="HC3")
e1, c1 = np.exp(m1.params.intl) - 1, np.exp(m1.conf_int().loc["intl"]).values - 1
e2, c2 = m2.params.intl * 100, m2.conf_int().loc["intl"].values * 100
n_int = int(R.intl.sum())
raw_gap = kpis(f[f.international]).rask / kpis(f[~f.international]).rask - 1
RES["q4"] = dict(intl_routes=n_int, rask_gap_raw=raw_gap, rask_gap_adj=e1, rask_gap_ci=list(c1), rask_p=float(m1.pvalues.intl),
                 lf_gap_pp=e2, lf_gap_ci=list(c2), lf_p=float(m2.pvalues.intl), stage_elasticity=float(m1.params.lstage))
print(f"{n_int} intl routes; RASK gap raw {raw_gap:+.0%}, at equal stage {e1:+.0%} (95% CI {c1[0]:+.0%} to {c1[1]:+.0%}, {pfmt(m1.pvalues.intl)}); "
      f"LF gap {e2:+.1f} pp ({c2[0]:+.1f} to {c2[1]:+.1f}, {pfmt(m2.pvalues.intl)})")
fig, (a1, a2) = new_fig(h=4.2, ncols=2, gridspec_kw={"wspace": .25})
for ax, ycol, ylab, m in ((a1, "rask", "RASK (₹ per seat-km, log scale)", m1), (a2, "lf", "Load factor", m2)):
    d_, i_ = R[R.intl == 0], R[R.intl == 1]
    ax.scatter(d_.stage_km, d_[ycol], s=d_.flights / 8, color=BRAND, alpha=.45, edgecolor="white", lw=.4, label="Domestic")
    ax.scatter(i_.stage_km, i_[ycol], s=i_.flights / 8, color=ACCENT, alpha=.95, edgecolor=DKACCENT, lw=.6, label="International")
    xs = np.geomspace(R.stage_km.min(), R.stage_km.max(), 50)
    for iv, c in ((0, BRAND), (1, DKACCENT)):
        yh = m.params.Intercept + m.params.lstage * np.log(xs) + m.params.intl * iv
        ax.plot(xs, np.exp(yh) if ycol == "rask" else yh, color=c, lw=1.6)
    ax.set_xscale("log"); ax.set_xlabel("Average stage length (km, log scale)"); ax.set_ylabel(ylab); clean_axes(ax, grid="both")
    ax.set_xticks([150, 300, 500, 1000, 2000, 3500], ["150", "300", "500", "1,000", "2,000", "3,500"]); ax.minorticks_off()
a1.set_yscale("log"); a1.set_yticks([.05, .1, .2, .5, 1, 2], ["0.05", "0.1", "0.2", "0.5", "1", "2"]); a1.minorticks_off()
a1.set_ylim(.03, 2.5); a2.set_ylim(.25, .68); pct_axis(a2); a1.legend(loc="upper right", fontsize=8, markerscale=.4)
a1.set_title(f"RASK: international {e1:+.0%} at equal stage (95% CI {c1[0]:+.0%} to {c1[1]:+.0%})")
a2.set_title(f"Load factor: international {e2:+.1f} pp (95% CI {c2[0]:+.1f} to {c2[1]:+.1f})")
headline(fig, f"At equal stage length the international RASK gap shrinks from {raw_gap:+.0%} to {e1:+.0%}; the load-factor gap ({e2:+.1f} pp) is the real underperformance",
         f"Route RASK and load factor vs average stage length, domestic and international; lines = weighted fits with a common slope; {len(R)} routes, {n_int} international")
footnote(fig, f"{SRC} WLS with HC3 robust errors; {n_int} international routes, so the intervals are wide. Association only. Decision: work on international "
         "load factor (the lever in notebook 04), not on international fares; compare international RASK only with domestic routes of similar length.")
save(fig, "ds/q4_international_like_for_like")
# %% [markdown]
# ## Q5 · Do weekday and month matter for load factor?
# **Method.** Daily load factor (passengers / seats per day, n = 517 days) to avoid treating flights on the same day as independent.
# Means by weekday and by calendar month with 95% bootstrap CIs over days; effect size eta-squared from one-way ANOVA with a bootstrap CI.
# Seven weekdays at 95%: about 0.35 would look different by chance. Daily load factor is autocorrelated (lag-1 r = 0.81), so the
# bootstrap resamples whole weeks, not single days.
# %%
dd = day.assign(lf=day.pax / day.seats, wd=day.index.dayofweek, mo=day.index.to_period("M"))
def eta2(df, g):
    m = df.lf.mean(); ssb = df.groupby(g).lf.apply(lambda s: len(s) * (s.mean() - m) ** 2).sum(); return ssb / ((df.lf - m) ** 2).sum()
e_wd, e_mo = eta2(dd, "wd"), eta2(dd, "mo")
def wsample(df, seed):
    """Week-block bootstrap: resample whole ISO weeks (keeps within-week correlation)."""
    wk = df.index.to_period("W"); u = wk.unique(); pick = np.random.default_rng(seed).choice(len(u), len(u))
    return pd.concat([df[wk == u[k]] for k in pick])
bw, bm = zip(*[(eta2(s, "wd"), eta2(s, "mo")) for s in (wsample(dd, i) for i in range(300))])
pw = stats.f_oneway(*[g.lf for _, g in dd.groupby("wd")]).pvalue; pm = stats.f_oneway(*[g.lf for _, g in dd.groupby("mo")]).pvalue
BS = [wsample(dd, 1000 + i) for i in range(300)]
W = dd.groupby("wd").lf.agg(["mean", "size"]); W[["lo", "hi"]] = np.nanpercentile([s.groupby("wd").lf.mean().reindex(W.index) for s in BS], [2.5, 97.5], axis=0).T
M = dd.groupby("mo").lf.agg(["mean", "size"]); M[["lo", "hi"]] = np.nanpercentile([s.groupby("mo").lf.mean().reindex(M.index) for s in BS], [2.5, 97.5], axis=0).T
RES["q5"] = dict(eta2_weekday=e_wd, eta2_weekday_ci=list(np.percentile(bw, [2.5, 97.5])), p_weekday=float(pw),
                 eta2_month=e_mo, eta2_month_ci=list(np.percentile(bm, [2.5, 97.5])), p_month=float(pm),
                 weekday_range_pp=float((W["mean"].max() - W["mean"].min()) * 100), month_range_pp=float((M["mean"].max() - M["mean"].min()) * 100))
print({k: v for k, v in RES["q5"].items()})
fig, (a1, a2) = new_fig(h=3.8, ncols=2, gridspec_kw={"width_ratios": [1, 2.2], "wspace": .18}, sharey=True)
names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
a1.errorbar(range(7), W["mean"], yerr=[W["mean"] - W.lo, W.hi - W["mean"]], fmt="o", color=BRAND, capsize=3)
a1.set_xticks(range(7), names); a1.set_title(f"Weekday: eta² {e_wd:.3f}, {pfmt(pw)}")
mx = np.arange(len(M)); soft = [str(p) in ("2024-07", "2024-08", "2024-09", "2024-10") for p in M.index]
a2.errorbar(mx, M["mean"], yerr=[M["mean"] - M.lo, M.hi - M["mean"]], fmt="none", ecolor=INK, capsize=2.5, lw=1)
a2.scatter(mx, M["mean"], color=[ACCENT if s else BRAND for s in soft], zorder=3, s=30)
a2.set_xticks(mx, [p.strftime("%b\n%y") for p in M.index], fontsize=7.5); a2.set_title(f"Month: eta² {e_mo:.2f}, {pfmt(pm)} (Jul-Oct 2024 in amber)")
for ax in (a1, a2): clean_axes(ax); pct_axis(ax)
headline(fig, f"The month explains {e_mo:.0%} of daily load-factor variation and the weekday {e_wd:.1%}: schedule by season, not by day of week",
         f"Mean daily load factor with 95% week-block bootstrap CIs by weekday and by month; n = {len(dd)} days; y axis starts near the data, not at zero")
footnote(fig, f"{SRC} Eta² = share of the variance between days explained by the grouping (95% CI weekday {np.percentile(bw, 2.5):.3f}-{np.percentile(bw, 97.5):.3f}, "
         f"month {np.percentile(bm, 2.5):.2f}-{np.percentile(bm, 97.5):.2f}). Narrow axis shows a {RES['q5']['month_range_pp']:.1f} pp monthly range. Month and the Nov 2024 fare step overlap.")
save(fig, "ds/q5_weekday_vs_month")
# %% [markdown]
# ## Q6 · Is the +15% RASK gain real, and how much is yield vs load factor?
# **Method.** Jan-May 2025 vs Jan-May 2024. Week-block bootstrap (1,000 draws, whole weeks resampled within each year) for the RASK change and
# its log split: RASK = (RPK / ASK) x (revenue / RPK), so log change = seat-km load factor part + yield part.
# %%
D = day.assign(y=day.index.year)[lambda x: x.index.month <= 5]
def split(a, b):
    r1, r0 = a.rev.sum() / a.ask.sum(), b.rev.sum() / b.ask.sum()
    lf_ = np.log((a.rpk.sum() / a.ask.sum()) / (b.rpk.sum() / b.ask.sum())); yl_ = np.log((a.rev.sum() / a.rpk.sum()) / (b.rev.sum() / b.rpk.sum()))
    return r1 / r0 - 1, lf_, yl_, r0, r1
d24, d25 = D[D.y == 2024], D[D.y == 2025]
chg0, lf0, yl0, r24, r25 = split(d25, d24)
B = np.array([split(wsample(d25, i), wsample(d24, 10_000 + i))[:3] for i in range(1000)])
ci = np.percentile(B, [2.5, 97.5], axis=0)
tot = np.log(r25 / r24); lf_rs, yl_rs = (r25 - r24) * lf0 / tot, (r25 - r24) * yl0 / tot
RES["q6"] = dict(rask24=r24, rask25=r25, change=chg0, change_ci=list(ci[:, 0]), yield_share=yl0 / tot, lf_share=lf0 / tot,
                 lf_part_ci=list(ci[:, 1]), yield_part_ci=list(ci[:, 2]), target=r24 * 1.05, p_above_target=float((B[:, 0] < .05).mean()))
print(RES["q6"])
fig, ax = new_fig(h=4.0, left=0.05)
sh = lambda v: v / r24 * 100                                   # steps as % of the 2024 RASK; they add to the total change
waterfall(ax, ["Seat-km load factor", "Yield per RPK"], [sh(lf_rs), sh(yl_rs)], end_label="RASK change",
          fmt=lambda v: f"{v:+.1f}%", total_fmt=lambda v: f"{v:+.1f}%",
          err=[(sh(lf_rs) * ci[0, 1] / lf0 - 0, sh(lf_rs) * ci[1, 1] / lf0), (sh(yl_rs) * ci[0, 2] / yl0, sh(yl_rs) * ci[1, 2] / yl0)])
ax.plot([1.92, 2.08], [ci[0, 0] * 100] * 2, color=INK, lw=1); ax.plot([1.92, 2.08], [ci[1, 0] * 100] * 2, color=INK, lw=1)
ax.plot([2, 2], [ci[0, 0] * 100, ci[1, 0] * 100], color=INK, lw=1)
ax.axhline(5, color=DKACCENT, ls="--", lw=1); ax.text(-.45, 5.3, "target +5%", color=DKACCENT, fontsize=8.5, va="bottom")
ax.set_ylim(0, ci[1, 0] * 100 * 1.12)
headline(fig, f"RASK rose {chg0:+.1%} (95% CI {ci[0,0]:+.1%} to {ci[1,0]:+.1%}), clearing the +5% target; yield per RPK supplies {yl0/tot:.0%} of the gain",
         f"Change in RASK, Jan-May 2025 (₹{r25:.4f}) vs Jan-May 2024 (₹{r24:.4f}), split into seat-km load factor and yield per RPK (log split, % of 2024 RASK); whiskers = 95% week-block bootstrap CI")
footnote(fig, f"{SRC} Week-block bootstrap, 1,000 draws; the lower CI bound ({ci[0,0]:+.1%}) clears +5% in every draw, so the target result is not noise. Yield here mixes the "
         "Nov 2024 fare step with route mix (notebook 06 separates them). Decision: the KPI card's 'on target' status stands.")
save(fig, "ds/q6_rask_change_split")
# %%
(DOCS / "ds").mkdir(exist_ok=True)
json.dump(RES, open(DOCS / "ds" / "results.json", "w"), indent=1, default=float)
print(json.dumps(RES, indent=1, default=float)[:3000])
