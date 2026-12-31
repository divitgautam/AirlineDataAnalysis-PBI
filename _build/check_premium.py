"""Numbers behind the premium pages, recomputed in Python from the cleaned flights. Run: python _build/check_premium.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent))
from premium_measures import STAGE_B


def routes():
    """One row per route with the fields the page 1 visuals read."""
    d = pd.read_csv(ROOT / "analysis" / "output" / "route_scorecard.csv")
    x = d.ask * d.stage_km ** STAGE_B
    lf, rask = d.pax.sum() / d.seats.sum(), d.revenue.sum() / d.ask.sum()
    d["dist_gap"] = d.rask / (d.revenue.sum() / x.sum() * d.stage_km ** STAGE_B) - 1
    d["lf_gap"], d["rask_gap"] = (d.lf - lf) * 100, d.rask / rask - 1
    return d


if __name__ == "__main__":
    d = routes()
    s = d[d.flights >= 30]
    X, w = np.c_[np.ones(len(s)), np.log(s.stage_km)], np.sqrt(s.ask)
    b = np.linalg.lstsq(X * w.values[:, None], np.log(s.rask) * w, rcond=None)[0][1]
    assert abs(b - STAGE_B) < 0.005, f"refit the exponent: {b:.3f}"
    rev = d[d.quadrant == "Review route"]
    print(f"exponent {b:.3f} on {len(s)} routes; {len(d)} routes, {(d.flights <= 2).sum()} flown once or twice "
          f"({d[d.flights <= 2].revenue.sum() / d.revenue.sum():.1%} of revenue); review routes also behind at their distance: {(rev.dist_gap < 0).sum()} of {len(rev)}")
    print(rev.nlargest(6, "revenue")[["route", "revenue", "lf_gap", "rask_gap", "dist_gap"]].to_string(index=False))
