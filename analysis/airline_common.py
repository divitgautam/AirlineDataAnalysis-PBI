"""Shared notebook setup for AirlineDataAnalysis-PBI:  from airline_common import *

Brings in the toolkit chart style (_setup: viz_style helpers configured with the Runway palette in config.json),
the cleaning rules (src/metrics.py), the KPI helper used by every notebook and a findings log.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from IPython.display import display                                   # noqa: E402,F401
from scipy import stats                                               # noqa: E402,F401
from _setup import *                                                  # noqa: E402,F401,F403
from src.metrics import load_clean, headline as totals, DATA_DIR, OUTPUT_DIR, DATA_END   # noqa: E402,F401

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 40)
pd.set_option("display.float_format", lambda v: f"{v:,.3f}")
DATA_DIR.mkdir(parents=True, exist_ok=True)
SRC = "Source: Flight Data Assessment 2025 (40,175 flights, 1 Jan 2024 to 31 May 2025)."
SCALED = "Passengers and fares look scaled (no flight above 66.7% full, average fare ₹293), so rupee amounts are illustrative; comparisons hold."


def Cr(v):
    return f"₹{v / 1e7:,.2f} Cr"


def Lk(v):
    return f"₹{v / 1e5:,.1f} L"


findings = []


def finding(q, topic, text):
    """Log a one-line finding for the notebook's findings CSV."""
    findings.append(dict(q=q, topic=topic, finding=text))
    print(f"[{q}] {topic}: {text}")


def kpis(g):
    """Airline KPIs of a group of flights (sums first, then ratios)."""
    return pd.Series({"flights": len(g), "revenue": g.Revenue.sum(), "pax": g.PaxCount.sum(), "seats": g.Capacity.sum(),
                      "ask": g.ask.sum(), "rpk": g.rpk.sum(), "lf": g.PaxCount.sum() / g.Capacity.sum(),
                      "fare": g.Revenue.sum() / g.PaxCount.sum(), "rask": g.Revenue.sum() / g.ask.sum(),
                      "yield_rpk": g.Revenue.sum() / g.rpk.sum(), "stage_km": g.ask.sum() / g.Capacity.sum()})


def quadrant(R, net):
    """Star / Fill seats / Raise yield / Review route against the network load factor and RASK."""
    return np.select([(R.lf >= net.lf) & (R.rask >= net.rask), (R.lf < net.lf) & (R.rask >= net.rask),
                      (R.lf >= net.lf) & (R.rask < net.rask)], ["Star", "Fill seats", "Raise yield"], "Review route")


QUAD_ORDER = ["Star", "Fill seats", "Raise yield", "Review route"]


def flights():
    return pd.read_parquet(DATA_DIR / "flights.parquet")


def pct_axis(ax, axis="y", d=0):
    fmt = (lambda v, _: f"{v:.{d}%}")
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)
