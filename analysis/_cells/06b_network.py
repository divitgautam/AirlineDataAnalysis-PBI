# %% [markdown]
# ## 6b.1 · The stage-length pricing curve and its outliers
# Route fare per passenger vs corrected distance, log-log weighted least squares (weights = passengers). Routes whose residual is more than
# 1.96 passenger-weighted residual SDs from the curve are priced unlike their distance. With 179 routes about 9 fall outside by chance, so only large, persistent misses are named.
# %%
R = f.groupby("route").apply(kpis, include_groups=False)
R["lfare"], R["ldist"] = np.log(R.fare), np.log(R.stage_km)
cm = smf.wls("lfare ~ ldist", R, weights=R.pax).fit()
pr = cm.get_prediction(R).summary_frame(alpha=.05).set_index(R.index)
R["resid"] = R.lfare - pr["mean"]
sd_r = np.sqrt(np.average(R.resid ** 2, weights=R.pax)); R["z"] = R.resid / sd_r
R["thin"] = R.flights < 100                                          # thin routes: noisy fares, shown but not named
R["out"] = (R.z.abs() > 1.96) & ~R.thin
named = R[R.out].sort_values("z", key=abs, ascending=False)
display(named[["flights", "stage_km", "fare", "rask", "z"]].head(10))
fig, ax = new_fig(h=4.6)
ok_ = ~R.out & ~R.thin
ax.scatter(R.stage_km[R.thin], R.fare[R.thin], s=8, color=GREY, alpha=.5, lw=0)
ax.scatter(R.stage_km[ok_], R.fare[ok_], s=R.flights[ok_] / 8, color=BRAND, alpha=.45, edgecolor="white", lw=.4)
ax.scatter(R.stage_km[R.out], R.fare[R.out], s=R.flights[R.out] / 8, color=ACCENT, alpha=.95, edgecolor=DKACCENT, lw=.6)
xs = np.linspace(R.ldist.min(), R.ldist.max(), 60); P_ = cm.get_prediction(pd.DataFrame({"ldist": xs})).summary_frame(alpha=.05)
ax.plot(np.exp(xs), np.exp(P_["mean"]), color=CAT[2], lw=1.6)
ax.fill_between(np.exp(xs), np.exp(P_["mean"] - 1.96 * sd_r), np.exp(P_["mean"] + 1.96 * sd_r), color=LTBRAND, alpha=.6, lw=0)
for rt, rw in named.head(7).iterrows():
    ax.annotate(rt, (rw.stage_km, rw.fare), (6, 4), textcoords="offset points", fontsize=8, color=INK)
ax.set_xscale("log"); ax.set_yscale("log"); clean_axes(ax, grid="both"); ax.minorticks_off()
ax.set_xticks([150, 300, 500, 1000, 2000, 3500], ["150", "300", "500", "1,000", "2,000", "3,500"])
ax.set_yticks([50, 100, 200, 500, 1000, 2000, 4000], ["50", "100", "200", "500", "1,000", "2,000", "4,000"])
ax.set_xlabel("Route distance (km, corrected, log scale)"); ax.set_ylabel("Fare per passenger (₹, log scale)")
pb = R.loc["PNQ-BOM"]
headline(fig, f"Fares rise with distance (elasticity {cm.params.ldist:.2f}); PNQ-BOM ({pb.flights:,.0f} flights) is the big route off the curve: ₹{pb.fare:,.0f} for 124 km, {np.exp(pb.resid):.1f}x",
         f"Route fare per passenger vs distance, log-log WLS fit (weights = passengers) with a band of +/-1.96 weighted residual SD; {len(R)} routes; amber = routes with 100+ flights outside the band ({int(R.out.sum())}); grey dots = thin routes under 100 flights ({int(R.thin.sum())})")
footnote(fig, f"{SRC} {SCALED} Of {int((~R.thin).sum())} routes with 100+ flights about {0.05 * (~R.thin).sum():.0f} would fall outside by chance; {int(R.out.sum())} do ({'more than' if R.out.sum() > 1.5 * 0.05 * (~R.thin).sum() else 'about'} chance): short routes priced low, plus PNQ-BOM. PNQ-BOM sits {pb.z:.1f} SD above. Its fare matches the wrong "
         "1,138 km recorded distance (audit check 14). Decision: review the fare basis of PNQ-BOM before any pricing test; keep it out of 'star' benchmarks.")
save(fig, "ds/network_stage_pricing")
RES["stage_curve"] = dict(elasticity=float(cm.params.ldist), outside=int(R.out.sum()), expected_by_chance=0.05 * int((~R.thin).sum()),
                          pnq_bom_ratio=float(np.exp(pb.resid)), pnq_bom_z=float(pb.z), named=list(named.index[:6]))
# %% [markdown]
# ## 6b.2 · Does the season repeat? Jan-May 2024 vs Jan-May 2025
# Only 17 months exist, so a seasonal decomposition (STL) is not possible: the Jul-Oct dip is seen once. What can be checked is whether the
# five months seen twice move the same way. Load factor per month, each year centred on its own Jan-May mean.
# %%
mo = f.groupby("month").apply(kpis, include_groups=False)
s = pd.DataFrame({y: mo.lf[mo.index.year == y].values[:5] for y in (2024, 2025)}, index=["Jan", "Feb", "Mar", "Apr", "May"])
c = s - s.mean(); r_s = np.corrcoef(c[2024], c[2025])[0, 1]
fig, ax = new_fig(h=3.6)
for y, col in ((2024, GREY), (2025, BRAND)):
    ax.plot(range(5), c[y] * 100, color=col, marker="o", lw=2); ax.text(4.08, c[y].iloc[-1] * 100, str(y), color=col, va="center", fontsize=9, fontweight="bold")
ax.axhline(0, color=LTGREY, lw=1); ax.set_xticks(range(5), s.index); ax.set_ylabel("Load factor vs own Jan-May mean (pp)"); clean_axes(ax)
headline(fig, f"The Jan-May pattern only partly repeats (r = {r_s:.2f} on 5 months): Mar-Apr fell {-c.loc[['Mar', 'Apr'], 2024].mean()*100:.1f} pp below the mean in 2024, {-c.loc[['Mar', 'Apr'], 2025].mean()*100:.1f} pp in 2025",
         "Monthly load factor in Jan-May 2024 and Jan-May 2025, each centred on its own five-month mean (pp)")
footnote(fig, f"{SRC} Five paired months give no usable confidence interval for r; read this as a caution, not a test. The 2025 months come after the Nov 2024 fare step. "
         "Decision: the forecast shrinks the 2024 seasonal index by half; refit it when Jun-Oct 2025 arrive before planning summer capacity on it.")
save(fig, "ds/network_season_repeat")
RES["season_repeat_r"] = float(r_s)
