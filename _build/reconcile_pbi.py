"""Compares the open Power BI Desktop model with Python: totals, every route, every city on both ends, and the relationships.
Run after a refresh, with Desktop open: pbi connect; python _build/reconcile_pbi.py"""
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis")); sys.path.insert(0, str(Path(__file__).parent))
from check_premium import routes
from src.metrics import headline, load_clean


def pbi(*args, stdin=None):
    out = subprocess.run(["pbi", "--json", *args], input=stdin, capture_output=True, encoding="utf-8", errors="replace")
    assert out.returncode == 0, out.stderr or out.stdout
    return json.loads(out.stdout)


def dax(q):
    d = pd.DataFrame(pbi("dax", "execute", "-", stdin=q)["rows"])
    d.columns = [c.split("[")[-1].rstrip("]") for c in d.columns]
    return d


def same(name, py, bi, tol=1e-6):
    bi = pd.to_numeric(bi).reindex(py.index)
    gap = ((py - bi).abs() / py.abs().clip(lower=1)).max()
    assert bi.notna().all() and gap <= tol, f"{name}: worst gap {gap}\n{pd.DataFrame({'python': py, 'power bi': bi})[(py - bi).abs() > tol * py.abs()].head()}"
    print(f"OK  {name}: {len(py)} values")


if __name__ == "__main__":
    f = load_clean()["flights"]
    rel = {r["name"]: r["fromColumn"] for r in pbi("relationship", "list")}
    assert rel["Flights_Origin"] == "Origin" and rel["Flights_Destination"] == "Destination", rel
    M = {"flights": "Flights", "passengers": "Passengers", "seats": "Seats", "revenue": "Revenue", "routes": "Routes Served", "ask": "ASK", "rpk": "RPK",
         "city_corrected_flights": "City-Corrected Flights", "distance_corrected_flights": "Distance-Corrected Flights", "fare_outliers": "Fare Outlier Flights"}
    t = dax("EVALUATE ROW(" + ", ".join(f'"{k}", [{v}]' for k, v in M.items()) + ")").iloc[0]
    same("totals", headline(f)[list(M)], t)
    for side, col in (("Origin", "Origin"), ("Destination", "Destination")):
        c = dax(f"EVALUATE SUMMARIZECOLUMNS('{side} Airport'[IATA], \"v\", [Revenue])").set_index("IATA").v
        same(f"revenue by {side.lower()} airport", f.groupby(col).Revenue.sum().astype(float), c)
    r, d = dax('EVALUATE SUMMARIZECOLUMNS(Flights[Route], "ask", [ASK], "rev", [Revenue], "dist", [RASK vs Same Distance %], "lf", [LF vs Network (pp)], "q", [Route Quadrant])').set_index("Route"), routes().set_index("route")
    for a, b in (("ask", "ask"), ("revenue", "rev"), ("dist_gap", "dist"), ("lf_gap", "lf")):
        same(f"route {a}", d[a].astype(float), r[b])
    assert (r.q.reindex(d.index) == d.quadrant).all(), "quadrants differ"; print(f"OK  quadrants: {len(d)} routes")
    OUT = ROOT / "analysis" / "output"          # the notebook files the model loads: a stale refresh shows here
    same("levers", pd.read_csv(OUT / "pbi_levers.csv").set_index("lever").uplift, dax("EVALUATE SELECTCOLUMNS(Levers, \"k\", Levers[Lever], \"v\", CONVERT(Levers[Uplift], DOUBLE))").set_index("k").v)
    for tab, file, keys, vals in (("Forecast", "pbi_forecast.csv", ["scenario", "metric", "month"], ["actual", "p10", "p50", "p90"]),
                                  ("Forecast 2025", "pbi_forecast_2025.csv", ["scenario", "metric"], ["p10", "p50", "p90"])):
        c, m = pd.read_csv(OUT / file), dax(f"EVALUATE SELECTCOLUMNS('{tab}', " + ", ".join([f'"{k}", ' + ('FORMAT([Month], "yyyy-mm-dd")' if k == "month" else f"[{k}]") for k in keys] + [f'"{v}", CONVERT([{v}], DOUBLE)' for v in vals]) + ")")
        c, m = c.set_index(keys), m.set_index(keys)
        for v in vals: same(f"{tab.lower()} {v}", c[v].dropna(), m[v])
    print(dax('EVALUATE ROW("t", [Title Network])').t[0])
