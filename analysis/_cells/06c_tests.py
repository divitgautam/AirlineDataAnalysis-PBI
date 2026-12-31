# %% [markdown]
# ## 6c · Recommendations as tests
# Each lever from notebook 04 becomes a controlled test: unit of randomisation, primary metric and baseline, guardrail, minimum detectable
# effect (MDE), per-arm sample size (two-sided alpha 0.05, power 0.8, observed variance) and the run time at the observed traffic
# (last 12 months). A concurrent control removes network-wide week shocks (the Nov 2024 fare step, the season), so every variance is
# taken after removing route and week means (two-way fixed effects, as the analysis would do). Two designs are compared:
# - **Route-week design**: whole routes randomised; outcome per route-week, inflated for week-to-week autocorrelation (AR(1)).
# - **Departure design**: departures randomised within each route-week (alternate days carry the test fare); route-week shocks cancel,
#   so only the within-route-week variance counts: SD x sqrt(1 - ICC). Risk: passengers can switch to a control departure (spillover),
#   so a positive result is confirmed on whole routes before rollout.
# %%
from scipy.stats import norm
Z = norm.ppf(.975) + norm.ppf(.8)
L12 = f[f.date > DATA_END - pd.DateOffset(months=12)]
N12 = kpis(L12)
R12 = L12.groupby("route").apply(kpis, include_groups=False); R12["q"] = quadrant(R12, N12)
L12 = L12.join(R12.q, on="route").assign(wk=lambda x: x.date.dt.to_period("W"), lrps=lambda x: np.log(x.Revenue / x.Capacity))
RW = L12.groupby(["route", "wk"]).agg(rev=("Revenue", "sum"), seats=("Capacity", "sum"), pax=("PaxCount", "sum"), ask=("ask", "sum"), n=("FlightID", "size")).reset_index()
RW = RW[RW.n >= 3].join(R12.q, on="route")                          # route-weeks with at least 3 flights
RW["lrps"], RW["load_factor"], RW["lrask"] = np.log(RW.rev / RW.seats), RW.pax / RW.seats, np.log(RW.rev / RW.ask)
def twoway(df, col):
    e = df[col] - df[col].mean()
    for _ in range(20):                                                # alternating projections: route and week means removed
        e = e - e.groupby(df.route).transform("mean"); e = e - e.groupby(df.wk).transform("mean")
    return e
def route_week(df, col):
    e = twoway(df, col); rho = max(float(pd.concat([e, e.groupby(df.route).shift(1)], axis=1).corr().iloc[0, 1]), 0.0)
    return float(e.std()), (1 + rho) / (1 - rho), df.groupby("wk").size().mean() / 2
def departure(df, col):
    e = twoway(df, col); m = df.groupby(["route", "wk"]).size().mean()
    icc = max((e.groupby([df.route, df.wk]).transform("mean").var() - e.var() / m) / e.var(), 0.0)
    return float(e.std() * np.sqrt(1 - icc)), icc, df.groupby("wk").size().mean() / 2
def mde_at(sd, infl, per_week, weeks):
    return Z * sd * np.sqrt(2 * infl / (per_week * weeks))
T = []
for key, name, q, col, mde, fmt in (("T1", "T1 Fare +5% on 'Raise yield' routes", "Raise yield", "lrps", np.log(1.03), "pct"),
                                     ("T2", "T2 Fare -10% promotion on 'Fill seats' routes", "Fill seats", "load_factor", 0.02, "pp"),
                                     ("T4", "T4 International load-factor push", None, "load_factor", 0.03, "pp")):
    fl = L12[L12.q == q] if q else L12[L12.international]
    rw = RW[RW.route.isin(fl.route.unique())]
    sd_r, vif, pw_r = route_week(rw, col); sd_d, icc, pw_d = departure(fl, col)
    n_d = int(np.ceil(n_mean(sd_d, mde)))
    T.append(dict(key=key, test=name, fmt=fmt, mde=mde, routes=fl.route.nunique(), sd_dep=sd_d, icc=icc, dep_per_week_per_arm=pw_d, n_dep_per_arm=n_d,
                  weeks_dep=n_d / pw_d, sd_rw=sd_r, vif_rw=vif, rw_per_week_per_arm=pw_r, mde_rw_13w=mde_at(sd_r, vif, pw_r, 13),
                  weeks_rw=n_mean(sd_r, mde) * vif / pw_r))
TT = pd.DataFrame(T).set_index("key")
rv = R12[R12.q == "Review route"]; weak = rv[rv.rask <= rv.rask.quantile(.25)].index
sd3, vif3, _ = route_week(RW[RW.route.isin(weak)], "lrask"); n3 = len(weak) // 2 * 12      # 12-week pilot, half the weakest routes per arm
mde3 = Z * sd3 * np.sqrt(2 * vif3 / n3)
display(TT.T)
print(f"T3 capacity pilot: {len(weak)} weakest review routes, {len(weak)//2} per arm for 12 weeks -> MDE {np.exp(mde3)-1:.1%} in RASK")
# %%
fm = lambda t, v: f"{np.exp(v) - 1:+.0%}" if t.fmt == "pct" else f"{v * 100:+.1f} pp"
base = {"T1": (np.exp(L12[L12.q == "Raise yield"].lrps.mean()), "revenue per seat", "₹{:.0f}"),
        "T2": (L12[L12.q == "Fill seats"].PaxCount.sum() / L12[L12.q == "Fill seats"].Capacity.sum(), "load factor", "{:.1%}"),
        "T4": (L12[L12.international].PaxCount.sum() / L12[L12.international].Capacity.sum(), "load factor", "{:.1%}")}
rec = [dict(rank=0, rec="Fix the city codes at source", unit="-", metric="Flights with a corrected city code",
            baseline=f"{f.city_corrected.sum():,} flights ({f.city_corrected.mean():.0%})", guardrail="-", mde="-", n_per_arm="-", weeks="-",
            rule="Done when the recorded distance fits the coded city pair on every flight; route decisions rest on it",
            evidence="Audit check 6 (FAIL) and 14")]
DS = json.load(open(DOCS / "ds" / "results.json"))                      # estimates from notebook 05
q2_, q3_, q4_ = DS["q2"], DS["q3"], DS["q4"]
stable = f"quadrant labels are only fairly stable (kappa {q2_['kappa']:.2f})"
info = {"T1": ("Load factor (stop if it falls more than 2 pp)", "Roll out to all 'Raise yield' routes if the CI for revenue per seat excludes 0 and the guardrail holds; "
               "confirm on whole routes for one quarter (spillover); if the CI includes 0 and its upper bound is under +3%, keep fares",
               f"Q3: +10% fare ~ {q3_['pp_per_10pct']:+.2f} pp load factor (95% CI {q3_['pp_per_10pct_ci'][0]:+.2f} to {q3_['pp_per_10pct_ci'][1]:+.2f}); 6a.2: the Nov 2024 fare gain was broad"),
        "T2": ("Revenue per seat (stop if it falls more than 5%)", "Keep the promotion only where load factor rises 2 pp or more and revenue per seat does not fall; else revert",
               f"Q2: {stable}, so test before acting"),
        "T4": ("Fare per passenger (no discount deeper than 10%)", "Scale the push if load factor rises 3 pp or more with the CI above 0; if the CI includes 0 and its upper bound is below 3 pp, stop",
               f"Q4: international load factor {q4_['lf_gap_pp']:+.1f} pp at equal stage (95% CI {q4_['lf_gap_ci'][0]:+.1f} to {q4_['lf_gap_ci'][1]:+.1f})")}
for k, t in TT.iterrows():
    b, lab, f_ = base[k]
    rec.append(dict(rank=len(rec), rec=t.test, unit=f"Departure, alternate days within each route-week ({t.routes} routes)", metric=lab, baseline=f_.format(b),
                    guardrail=info[k][0], mde=fm(t, t.mde), n_per_arm=f"{t.n_dep_per_arm:,} departures", weeks=f"{np.ceil(t.weeks_dep):.0f}",
                    rule=info[k][1], evidence=info[k][2]))
rec.append(dict(rank=len(rec), rec=f"T3 Capacity pilot: cut frequency on half of the {len(weak)} weakest review routes", unit="Route, matched pairs",
                metric="RASK of the route-week", baseline=f"{len(weak)} routes", guardrail="Load factor on the routes that receive the capacity",
                mde=f"+{np.exp(mde3)-1:.0%} (achievable, not chosen)", n_per_arm=f"{n3} route-weeks", weeks="12",
                rule="Go if treated routes' RASK rises and receiving routes hold load factor; the pilot can only see a large effect, so it is a go/no-go check",
                evidence=f"Sized in notebook 04 (illustrative); {stable}"))
REC = pd.DataFrame(rec); REC.to_csv(OUTPUT_DIR / "recommendation_tests.csv", index=False)
REC[["rank", "rec", "metric", "baseline", "mde", "n_per_arm", "weeks"]]
# %%
fig, (a1, a2) = new_fig(h=3.8, ncols=2, gridspec_kw={"wspace": .22})
wks = np.arange(2, 27)
for ax, keys in ((a1, ["T1"]), (a2, ["T2", "T4"])):
    for k, c in zip(keys, [BRAND, DKACCENT]):
        t = TT.loc[k]; conv = (lambda v: (np.exp(v) - 1) * 100) if t.fmt == "pct" else (lambda v: v * 100)
        ax.plot(wks, conv(mde_at(t.sd_dep, 1, t.dep_per_week_per_arm, wks)), color=c, lw=2)
        ax.plot(wks, conv(mde_at(t.sd_rw, t.vif_rw, t.rw_per_week_per_arm, wks)), color=c, lw=1.2, ls="--")
        tgt = conv(t.mde); ax.axhline(tgt, color=LTGREY, lw=1)
        ax.plot([t.weeks_dep], [tgt], "o", color=c)
        ax.annotate(f"{k}: {tgt:.0f}{'%' if t.fmt == 'pct' else ' pp'} in {np.ceil(t.weeks_dep):.0f} weeks by departure", (t.weeks_dep, tgt), (6, -14), textcoords="offset points", fontsize=8.5, color=c)
        ax.text(wks[-1], conv(mde_at(t.sd_rw, t.vif_rw, t.rw_per_week_per_arm, wks[-1])), f" {k} whole routes", color=c, fontsize=8, va="center")
    ax.set_xlabel("Weeks of test"); ax.set_ylim(0, None); ax.set_xlim(0, 31); clean_axes(ax)
a1.set_title("T1 fare +5%: MDE in revenue per seat (%)"); a2.set_title("T2 promotion, T4 international: MDE in load factor (pp)")
headline(fig, f"Randomised by departure, each test needs {np.ceil(TT.weeks_dep.min()):.0f} to {np.ceil(TT.weeks_dep.max()):.0f} weeks (T1 {np.ceil(TT.weeks_dep['T1']):.0f}, T2 {np.ceil(TT.weeks_dep['T2']):.0f}, T4 {np.ceil(TT.weeks_dep['T4']):.0f} weeks); "
              f"randomising whole routes would need years",
         "Minimum detectable effect by test length: departures randomised within route-weeks (solid) vs whole routes (dashed); alpha 0.05, power 0.8, last-12-month variance after route and week effects")
footnote(fig, f"{SRC} Whole-route designs see only a {fm(TT.loc['T1'], TT.mde_rw_13w['T1'])} effect on T1 in 13 weeks because weekly route revenue is noisy. Departure designs risk "
         f"spillover (passengers switching departures), so confirm a win on whole routes. T3 ({len(weak)} routes, 12 weeks) only detects +{np.exp(mde3)-1:.0%} RASK: a go/no-go pilot.")
save(fig, "ds/tests_sample_size")
RES["tests"] = TT.reset_index().to_dict(orient="records"); RES["t3"] = dict(routes=len(weak), n_per_arm=n3, mde=float(np.exp(mde3) - 1))
# %% [markdown]
# ## 6d · Considered and rejected
# | Analysis | Why not here |
# |---|---|
# | Cohort retention, RFM, Kaplan-Meier time to repeat | No passenger or booking ID: the data are flight totals |
# | Marketing funnel, ROAS | No spend, channel or campaign fields |
# | Profitability, CASK, break-even load factor | No cost data; RASK is revenue only |
# | On-time performance, delay root cause | No scheduled or actual times |
# | Causal price elasticity | Fares were never randomised; Q3 gives an association and T1 the test |
# | STL seasonal decomposition | 17 months: the Jul-Oct dip is observed once (6b.2) |
# | Machine-learning forecast | 17 monthly points; the rolling backtest already shows simple models within 4-6% |
# | Hub connectivity / O&D flows | Flights are point-to-point legs with no itinerary link |
# | Fleet assignment by aircraft size | Seat counts vary only from 87 to 99; aircraft size explains almost none of load factor (6a.3) |
# %%
json.dump(RES, open(DOCS / "ds" / "results.json", "w"), indent=1, default=float)
print(json.dumps({k: RES[k] for k in ("bridge", "fare_contrib", "lf_drivers", "stage_curve", "season_repeat_r", "t3")}, indent=1, default=float))
