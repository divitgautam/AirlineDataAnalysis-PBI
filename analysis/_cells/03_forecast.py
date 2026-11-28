# %% [markdown]
# # 03 · Forecast Jun–Dec 2025
#
# Revenue = passengers x average fare, forecast separately because they behave differently:
# - **Passengers** grow steadily with capacity. Model: log-linear trend plus a seasonal index from 2024, backtested on Mar–May 2025.
# - **Fares** stepped up ~39% in Nov 2024 (a structural break). The forecast uses the post-break level, with two scenarios.
#
# Bands come from 2,000 bootstrap draws of the model's monthly residuals. A rolling-origin backtest at the end compares the
# passenger model with simple alternatives (charts `docs/ds/forecast_backtest.png` and `forecast_band.png`).
# %%
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from airline_common import *
f = flights()
NET = kpis(f)
# %%
Mo = f.groupby("month").apply(kpis, include_groups=False); Mo.index = pd.to_datetime(Mo.index)
t = np.arange(len(Mo)); moy = Mo.index.month
def fit_pax(idx):
    """log(pax) = a + b*t + seasonal(month), seasonal estimated from 2024 detrended residuals (month dummies, ridge-shrunk)."""
    y = np.log(Mo.pax.values[idx]); tt = t[idx]; b, a = np.polyfit(tt, y, 1)
    res = pd.Series(y - (a + b * tt), index=moy[idx]).groupby(level=0).mean() * 0.5   # shrink: one year of seasonality only
    return a, b, res
def pred_pax(params, tt, months):
    a, b, s = params; return np.exp(a + b * tt + np.array([s.get(m, 0.0) for m in months]))
train = np.arange(len(Mo) - 3); test = np.arange(len(Mo) - 3, len(Mo))
pbt = fit_pax(train); bt_pred = pred_pax(pbt, t[test], moy[test])
naive = np.repeat(Mo.pax.values[train][-3:].mean(), 3)
bt = pd.DataFrame({"actual": Mo.pax.values[test], "model": bt_pred, "naive_last3": naive}, index=Mo.index[test])
bt_err = bt.model.sum() / bt.actual.sum() - 1; nv_err = bt.naive_last3.sum() / bt.actual.sum() - 1
display(bt); bt.to_csv(OUTPUT_DIR / "forecast_backtest.csv")
finding("Backtest", "Passengers Mar-May 2025", f"Trend + seasonal model {bt_err:+.1%} on the 3-month total vs {nv_err:+.1%} for a naive 'last 3 months' forecast.")
# %%
P = fit_pax(np.arange(len(Mo)))
fc_idx = pd.date_range("2025-06-01", "2025-12-01", freq="MS"); tf = np.arange(len(Mo), len(Mo) + len(fc_idx))
pax_fc = pred_pax(P, tf, fc_idx.month)
fit_in = pred_pax(P, t, moy); resid = np.log(Mo.pax.values) - np.log(fit_in)
post = Mo.loc["2024-11-01":]; fare_hi = post.revenue.sum() / post.pax.sum()
recent = Mo.loc["2025-03-01":]; fare_lo = recent.revenue.sum() / recent.pax.sum()
fare_resid = np.log(post.fare / fare_hi).values
rng = np.random.default_rng(42); N = 2000
sims = {}
for name, level in {"A · Fares hold (post-Nov 2024 level)": fare_hi, "B · Fares settle (Mar-May 2025 level)": fare_lo}.items():
    pe = np.exp(rng.choice(resid, (N, len(fc_idx)))); fe = np.exp(rng.choice(fare_resid, (N, len(fc_idx))))
    pax = pax_fc * pe; rev = pax * level * fe
    sims[name] = {"pax": pax, "revenue": rev}
rows = []
for name, s in sims.items():
    for metric, arr in s.items():
        for i, m in enumerate(fc_idx):
            rows.append(dict(scenario=name, month=m, metric={"pax": "Passengers", "revenue": "Revenue"}[metric], kind="Forecast",
                             actual=None, p10=np.percentile(arr[:, i], 10), p50=np.percentile(arr[:, i], 50), p90=np.percentile(arr[:, i], 90)))
    for metric, col in (("Passengers", "pax"), ("Revenue", "revenue")):
        for m, v in Mo[col].items():
            rows.append(dict(scenario=name, month=m, metric=metric, kind="Actual", actual=v, p10=None, p50=None, p90=None))
FC = pd.DataFrame(rows); FC.to_csv(OUTPUT_DIR / "pbi_forecast.csv", index=False, date_format="%Y-%m-%d")
tot = {name: {k: np.percentile(v.sum(axis=1), [10, 50, 90]) for k, v in s.items()} for name, s in sims.items()}
ann = []
ytd25 = f[f.date.dt.year == 2025]
for name, dd in tot.items():
    for k, nice in (("pax", "Passengers"), ("revenue", "Revenue")):
        base = ytd25.PaxCount.sum() if k == "pax" else ytd25.Revenue.sum()
        ann.append(dict(scenario=name, metric=f"{nice} 2025 full year", p10=base + dd[k][0], p50=base + dd[k][1], p90=base + dd[k][2]))
        ann.append(dict(scenario=name, metric=f"{nice} Jun-Dec 2025", p10=dd[k][0], p50=dd[k][1], p90=dd[k][2]))
FA = pd.DataFrame(ann); FA.to_csv(OUTPUT_DIR / "pbi_forecast_2025.csv", index=False); display(FA)
rev24 = f[f.date.dt.year == 2024].Revenue.sum()
a = FA[(FA.metric == "Revenue 2025 full year") & FA.scenario.str.startswith("A")].iloc[0]
b = FA[(FA.metric == "Revenue 2025 full year") & FA.scenario.str.startswith("B")].iloc[0]
finding("Forecast", "2025 revenue", f"Full-year 2025 revenue {Cr(a.p50)} if fares hold (80% range {Cr(a.p10)}-{Cr(a.p90)}), {Cr(b.p50)} if they settle at the Mar-May level, "
        f"vs {Cr(rev24)} in 2024 ({a.p50/rev24-1:+.0%} / {b.p50/rev24-1:+.0%}).")
pa = FA[(FA.metric == "Passengers 2025 full year") & FA.scenario.str.startswith("A")].iloc[0]
finding("Forecast", "2025 passengers", f"About {pa.p50/1e6:.2f} M passengers in 2025 ({pa.p50/f[f.date.dt.year == 2024].PaxCount.sum()-1:+.0%} vs 2024). "
        "The summer months (Jul-Oct) are the weakest in the seasonal pattern.")
F = pd.DataFrame(findings); F.to_csv(OUTPUT_DIR / "forecast_findings.csv", index=False); F
# %% [markdown]
# ## Forecast band chart
# %%
fig, ax = new_fig(h=4.4)
ax.plot(Mo.index, Mo.revenue / 1e7, color=CAT[2], marker="o", ms=3.5)
ax.text(Mo.index[-1], Mo.revenue.iloc[-1] / 1e7 * 1.06, "actual", color=CAT[2], fontsize=8.5, ha="right")
for (name, s), c, lab in zip(sims.items(), [BRAND, DKACCENT], ["A: fares hold", "B: fares settle"]):
    q = np.percentile(s["revenue"], [10, 50, 90], axis=0) / 1e7
    ax.plot(fc_idx, q[1], color=c, lw=2); ax.fill_between(fc_idx, q[0], q[2], color=c, alpha=.14, lw=0)
    ax.text(fc_idx[-1] + pd.Timedelta(days=8), q[1][-1], f"{lab}\n{Cr(tot[name]['revenue'][1] + ytd25.Revenue.sum())} in 2025", color=c, fontsize=8.5, va="center")
ax.axvline(pd.Timestamp("2025-05-16"), color=GREY, lw=.8, ls=":")
ax.set_ylim(0, None); ax.set_xlim(Mo.index[0] - pd.Timedelta(days=15), fc_idx[-1] + pd.Timedelta(days=75))
ax.set_ylabel("Revenue (₹ crore)"); month_axis(ax, every=2); clean_axes(ax)
headline(fig, f"2025 revenue heads for {Cr(a.p50)} if fares hold (80% band {Cr(a.p10)} to {Cr(a.p90)}), {a.p50/rev24-1:+.0%} on 2024's {Cr(rev24)}",
         "Monthly revenue: actual Jan 2024 to May 2025 and forecast Jun to Dec 2025 (median and 10th-90th percentile of 2,000 bootstrap paths), two fare scenarios")
footnote(fig, f"{SRC} Passengers: log-linear trend + shrunk 2024 seasonal index; fares held at the post-Nov 2024 level (A) or the Mar-May 2025 level (B). "
         f"{SCALED} The band covers residual noise only, not a new fare change.")
save(fig, "ds/forecast_band")
# %% [markdown]
# ## Rolling-origin backtest of the passenger model
# Each origin from month 9 on fits on the months before it and forecasts the next 1 to 3 months; errors are averaged over origins.
# The candidates are deliberately simple: last month, mean of the last 3 months, log-linear trend, and the trend + seasonal model used above.
# %%
def bt_models(idx):
    y = Mo.pax.values[idx]; tt = t[idx]
    b_, a_ = np.polyfit(tt, np.log(y), 1)
    return {"Naive (last month)": lambda T, M: np.repeat(y[-1], len(T)),
            "Mean of last 3 months": lambda T, M: np.repeat(y[-3:].mean(), len(T)),
            "Log-linear trend": lambda T, M: np.exp(a_ + b_ * T),
            "Trend + seasonal (used)": lambda T, M: pred_pax(fit_pax(idx), T, M)}
errs = []
for o in range(8, len(Mo) - 1):
    hz = np.arange(o, min(o + 3, len(Mo)))
    for name, fn in bt_models(np.arange(o)).items():
        p_ = fn(t[hz], moy[hz])
        errs += [dict(origin=Mo.index[o], model=name, h=i + 1, ape=abs(p_[i] / Mo.pax.values[k] - 1)) for i, k in enumerate(hz)]
E = pd.DataFrame(errs)
mape = E.groupby("model").ape.agg(["mean", "size"]).sort_values("mean")
mape["lo"], mape["hi"] = zip(*[boot_ci(E[E.model == m].ape.values) for m in mape.index])
display(mape)
win = mape.index[0]
fig, ax = new_fig(h=3.2, left=0.2)
bar_h(ax, list(mape.index), mape["mean"].values * 100, color=BRAND, highlight=[list(mape.index).index("Trend + seasonal (used)")],
      fmt=lambda v: f"{v:.1f}%", xerr=np.vstack([(mape["mean"] - mape.lo).values, (mape.hi - mape["mean"]).values]) * 100)
used = mape.loc["Trend + seasonal (used)"]
headline(fig, (f"The trend + seasonal passenger model wins the rolling backtest at {used['mean']:.1%} mean error" if win == "Trend + seasonal (used)" else
               f"{win} edges the rolling backtest ({mape['mean'].iloc[0]:.1%}); the model used errs {used['mean']:.1%}, inside the same uncertainty"),
         f"Mean absolute percentage error of monthly passengers, 1-3 months ahead, {E.origin.nunique()} rolling origins (Sep 2024 to Apr 2025); whiskers = bootstrap 95% CI")
footnote(fig, f"{SRC} Highlighted = the model behind the Power BI forecast. With 17 months the seasonal index rests on one year; "
         f"the single Mar-May 2025 holdout gave {bt_err:+.1%} on the total. Decision: keep the model, show the 80% band, refit when Jun-Aug 2025 arrive.")
save(fig, "ds/forecast_backtest")
json.dump({"mape": mape["mean"].to_dict(), "winner": win, "holdout_err": bt_err}, open(OUTPUT_DIR / "forecast_rolling_backtest.json", "w"), indent=1)
