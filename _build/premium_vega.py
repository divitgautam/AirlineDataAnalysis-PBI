"""Vega specs for the Deneb visuals of the premium build. Each function returns a dict whose data source is Deneb's "dataset".
Field names equal the display names bound in build_report.py. Night Operations palette: one dark focal panel per page."""

import csv
from pathlib import Path

NIGHT, NIGHT_2, GRID = "#07182B", "#0C2744", "#1B3A5C"
STAR, REVIEW, OTHER, AMBER = "#5BC0EB", "#FF7A59", "#5F7C9B", "#F5A623"
TXT, TXT_2 = "#FFFFFF", "#A9C7E8"
FONT, DIN = "Segoe UI", "Bahnschrift, Segoe UI Semibold, Segoe UI"


def _airport_label(halo):
    """Label twice: a dark halo first, so lines never run through the text."""
    return {"type": "text", "from": {"data": "airports"}, "interactive": False, "encode": {"update": {
        "x": {"signal": "datum.x1 + datum.side * (sqrt(datum.dep) * 2.4 + 7)"}, "y": {"signal": "datum.y1 + 1"},
        "text": {"signal": 'datum.rk <= 3 ? datum.o + "  ₹" + format(datum.dep, ".1f") + " Cr" : '
                           'datum.rk <= 9 || datum.x1 < 240 ? datum.o : ""'},
        "align": {"signal": 'datum.side < 0 ? "right" : "left"'}, "baseline": {"value": "middle"}, "font": {"value": DIN},
        "fontSize": {"signal": "datum.rk <= 3 ? 14 : 10.5"},
        "fill": {"signal": f'"{NIGHT}"' if halo else f'datum.rk <= 3 ? "{TXT}" : "{TXT_2}"'},
        "stroke": {"value": NIGHT if halo else "transparent"}, "strokeWidth": {"value": 7 if halo else 0},
        "strokeJoin": {"value": "round"}}}}


def airport_xy():
    """Airport coordinates from reference/airports.csv, embedded in the spec (fixed reference data, so the model needs no change)."""
    path = Path(__file__).resolve().parents[1] / "reference" / "airports.csv"
    return [{"id": r["IATA"], "lat": float(r["Latitude"]), "lon": float(r["Longitude"])} for r in csv.DictReader(open(path, encoding="utf-8-sig"))]


def route_map(w=744, h=372):
    """Every directed route as an arc (width = revenue, colour = position against the network); airports sized by departing revenue.
    One dataset row per route: Route (IATA-IATA), Revenue ₹ Cr, Load factor, RASK, Position."""
    num = lambda f: f"datum['{f}']".replace("'", '"')      # double quotes only: single quotes break the PBIR literal
    proj = lambda lon, lat: (f'scale("x", {lon})', f'scale("y", {lat})')
    colour = f'datum.pos === "Star" ? "{STAR}" : datum.pos === "Review route" ? "{REVIEW}" : "{OTHER}"'
    on = '(!focus || focus === datum.grp) && (!hub || datum.o === hub || datum.d === hub)'
    return {
        "width": w, "height": h, "padding": 0, "background": "transparent", "autosize": "none",
        "signals": [
            {"name": "focus", "value": None, "on": [
                {"events": "@legend_hit:click", "update": "focus === datum.key ? null : datum.key"},
                {"events": "dblclick", "update": "null"}]},
            {"name": "hub", "value": None, "on": [
                {"events": "@airport:pointerover", "update": "datum.o"}, {"events": "@airport:pointerout", "update": "null"}]},
        ],
        "data": [
            {"name": "xy", "values": airport_xy()},
            {"name": "dataset"},
            {"name": "routes", "source": "dataset", "transform": [
                {"type": "formula", "as": "o", "expr": f'slice({num("Route")}, 0, 3)'}, {"type": "formula", "as": "d", "expr": f'slice({num("Route")}, 4, 7)'},
                {"type": "lookup", "from": "xy", "key": "id", "fields": ["o", "d"], "as": ["oo", "dd"]},
                {"type": "filter", "expr": "datum.oo && datum.dd"},
                {"type": "formula", "as": "rev", "expr": num("Revenue ₹ Cr")}, {"type": "formula", "as": "pos", "expr": num("Position")},
                {"type": "formula", "as": "grp", "expr": 'datum.pos === "Star" || datum.pos === "Review route" ? datum.pos : "Other"'},
                {"type": "formula", "as": "x1", "expr": proj("datum.oo.lon", 0)[0]},
                {"type": "formula", "as": "y1", "expr": proj(0, "datum.oo.lat")[1]},
                {"type": "formula", "as": "x2", "expr": proj("datum.dd.lon", 0)[0]},
                {"type": "formula", "as": "y2", "expr": proj(0, "datum.dd.lat")[1]},
                # quadratic arc bowed to one side, so A-B and B-A stay separate
                {"type": "formula", "as": "arc", "expr":
                    '"M" + datum.x1 + "," + datum.y1 + "Q" + ((datum.x1 + datum.x2) / 2 + (datum.y2 - datum.y1) * 0.16) + "," + '
                    '((datum.y1 + datum.y2) / 2 - (datum.x2 - datum.x1) * 0.16) + " " + datum.x2 + "," + datum.y2'},
                {"type": "formula", "as": "rank3", "expr": 'datum.grp === "Other" ? 0 : 1'},
                {"type": "collect", "sort": {"field": ["rank3", "rev"], "order": ["ascending", "ascending"]}}]},
            {"name": "airports", "source": "routes", "transform": [
                {"type": "aggregate", "groupby": ["o", "x1", "y1"], "fields": ["rev"], "ops": ["sum"], "as": ["dep"]},
                {"type": "window", "sort": {"field": "dep", "order": "descending"}, "ops": ["rank"], "as": ["rk"]},
                # hubs that would collide keep a hand-set label side
                {"type": "formula", "as": "side", "expr": 'indexof(["PNQ", "BLR", "AMD", "GOX"], datum.o) >= 0 ? -1 : 1'}]},
            {"name": "legend", "values": [
                {"key": "Star", "label": "Star: beats the network on load and RASK", "c": STAR},
                {"key": "Review route", "label": "Review: trails on both", "c": REVIEW},
                {"key": "Other", "label": "Ahead on one", "c": OTHER}],
             "transform": [{"type": "formula", "as": "lx", "expr": 'datum.key === "Star" ? 0 : datum.key === "Review route" ? 242 : 384'}]},
        ],
        "scales": [
            {"name": "x", "type": "linear", "domain": [37, 95.5], "range": [6, w - 22], "zero": False},
            {"name": "y", "type": "linear", "domain": [7.2, 35.4], "range": [h - 40, 10], "zero": False},
            {"name": "sw", "type": "sqrt", "domain": [0, 3.3], "range": [0.35, 6.5], "clamp": True},
            {"name": "sz", "type": "linear", "domain": [0, 20], "range": [14, 520], "clamp": True}],
        "marks": [
            {"type": "path", "from": {"data": "routes"}, "name": "route", "encode": {
                "enter": {"path": {"field": "arc"}, "fill": {"value": "transparent"}, "strokeCap": {"value": "round"}},
                "update": {"stroke": {"signal": colour}, "strokeWidth": {"scale": "sw", "field": "rev"},
                           "strokeOpacity": {"signal": f'{on} ? (datum.grp === "Other" ? 0.42 : 0.8) : 0.06'},
                           "tooltip": {"signal": '{"Route": datum["Route"], "Revenue": "₹" + format(datum.rev, ".2f") + " Cr", '
                                                 '"Load factor": format(datum["Load factor"], ".1%"), "RASK": "₹" + format(datum["RASK"], ".3f"), '
                                                 '"Group": datum.pos}'}},
                "hover": {"stroke": {"value": TXT}, "strokeOpacity": {"value": 1}}}},
            {"type": "symbol", "from": {"data": "airports"}, "interactive": False, "encode": {"update": {
                "x": {"field": "x1"}, "y": {"field": "y1"}, "size": {"signal": 'scale("sz", datum.dep) * 3.2'},
                "fill": {"value": AMBER}, "fillOpacity": {"signal": "datum.rk <= 3 ? 0.16 : 0"}}}},
            {"type": "symbol", "from": {"data": "airports"}, "name": "airport", "encode": {"update": {
                "x": {"field": "x1"}, "y": {"field": "y1"}, "size": {"scale": "sz", "field": "dep"},
                "fill": {"signal": f'datum.rk <= 3 ? "{AMBER}" : "{TXT}"'}, "stroke": {"value": NIGHT}, "strokeWidth": {"value": 1.2},
                "tooltip": {"signal": '{"Airport": datum.o, "Departing revenue": format(datum.dep, ".2f") + " Cr"}'}}}},
            _airport_label(halo=True), _airport_label(halo=False),
            {"type": "group", "encode": {"enter": {"y": {"value": h - 24}}}, "marks": [
                {"type": "rect", "from": {"data": "legend"}, "encode": {"update": {
                    "x": {"field": "lx"}, "y": {"value": 6}, "width": {"value": 18}, "height": {"value": 4}, "cornerRadius": {"value": 2},
                    "fill": {"field": "c"}}}},
                {"type": "text", "from": {"data": "legend"}, "name": "legend_hit", "encode": {"update": {
                    "x": {"signal": "datum.lx + 25"}, "y": {"value": 8}, "baseline": {"value": "middle"}, "text": {"field": "label"},
                    "font": {"value": FONT}, "fontSize": {"value": 11}, "cursor": {"value": "pointer"},
                    "fill": {"signal": f'!focus || focus === datum.key ? "{TXT}" : "{OTHER}"'}}}}]},
        ]}


INK, MUTED, LINE, BLUE = "#0B1B2E", "#5B6B7F", "#D9E2EC", "#1673C8"


def kpi_trend(label, fmt, w=350, h=112, scale=1.0, suffix=""):
    """KPI tile: label, headline, change line, and a monthly trend with its low and peak marked.
    One row per month: Month (text), Order, Value, Headline, Change."""
    f = f'format(datum.v * {scale}, "{fmt}") + "{suffix}"'
    head = lambda y, field, size, font, colour: {
        "type": "text", "from": {"data": "last"}, "encode": {"update": {
            "x": {"value": 0}, "y": {"value": y}, "text": {"signal": f'datum["{field}"]'}, "font": {"value": font},
            "fontSize": {"value": size}, "fill": {"value": colour}, "baseline": {"value": "top"}}}}
    x0 = w * 0.47
    return {
        "width": w, "height": h, "padding": 0, "background": "transparent", "autosize": "none",
        "data": [
            {"name": "dataset"},
            {"name": "m", "source": "dataset", "transform": [
                {"type": "formula", "as": "v", "expr": 'datum["Value"]'}, {"type": "filter", "expr": "isValid(datum.v)"},
                {"type": "collect", "sort": {"field": "Order"}},
                {"type": "joinaggregate", "fields": ["v", "v", "Order"], "ops": ["min", "max", "max"], "as": ["lo", "hi", "end"]}]},
            {"name": "last", "source": "m", "transform": [{"type": "filter", "expr": 'datum["Order"] === datum.end'}]},
            {"name": "ends", "source": "m", "transform": [{"type": "filter", "expr": "datum.v === datum.lo || datum.v === datum.hi"}]}],
        "scales": [
            {"name": "x", "type": "point", "domain": {"data": "m", "field": "Order", "sort": True}, "range": [x0 + 14, w - 22]},
            {"name": "y", "type": "linear", "domain": {"data": "m", "field": "v"}, "range": [h - 24, 26], "zero": False}],
        "marks": [
            {"type": "text", "encode": {"enter": {"x": {"value": 0}, "y": {"value": 6}, "text": {"value": label}, "font": {"value": FONT},
                "fontSize": {"value": 11.5}, "fill": {"value": MUTED}, "baseline": {"value": "top"}}}},
            head(26, "Headline", 29, DIN, INK), head(66, "Change", 11, FONT, MUTED),
            {"type": "line", "from": {"data": "m"}, "encode": {"update": {
                "x": {"scale": "x", "field": "Order"}, "y": {"scale": "y", "field": "v"}, "stroke": {"value": BLUE},
                "strokeWidth": {"value": 2.2}, "interpolate": {"value": "monotone"}, "strokeCap": {"value": "round"}}}},
            {"type": "symbol", "from": {"data": "ends"}, "encode": {"update": {
                "x": {"scale": "x", "field": "Order"}, "y": {"scale": "y", "field": "v"}, "size": {"value": 42},
                "fill": {"value": "#FFFFFF"}, "strokeWidth": {"value": 2},
                "stroke": {"signal": f'datum.v === datum.hi ? "{BLUE}" : "#C2441F"'}}}},
            {"type": "text", "from": {"data": "ends"}, "encode": {"update": {
                "x": {"scale": "x", "field": "Order"}, "y": {"scale": "y", "field": "v"}, "align": {"value": "center"},
                "dy": {"signal": "datum.v === datum.hi ? -9 : 17"}, "text": {"signal": f'datum["Month"] + "  " + {f}'},
                "font": {"value": FONT}, "fontSize": {"value": 10}, "fontWeight": {"value": 600},
                "fill": {"signal": f'datum.v === datum.hi ? "{BLUE}" : "#C2441F"'}}}}]}


def action_ribbon(w, h):
    """Revenue split by what each route group needs. One row per route: Position, Revenue ₹ Cr."""
    colour = 'datum.pos === "Star" ? "#1673C8" : datum.pos === "Raise yield" ? "#7FA6CC" : datum.pos === "Fill seats" ? "#C3D3E3" : "#C2441F"'
    dark = 'datum.pos === "Star" || datum.pos === "Review route"'
    verb = ('datum.pos === "Star" ? "Protect" : datum.pos === "Raise yield" ? "Raise fares" : '
            'datum.pos === "Fill seats" ? "Fill seats" : "Fix or move"')
    t = lambda y, sig, size, fill, font=FONT, weight="normal": {
        "type": "text", "from": {"data": "g"}, "encode": {"update": {
            "x": {"signal": 'scale("x", datum.a) + 10'}, "y": {"value": y}, "text": {"signal": sig}, "font": {"value": font},
            "fontSize": {"value": size}, "fontWeight": {"value": weight}, "fill": {"signal": fill}, "baseline": {"value": "middle"}}}}
    on = f'{dark} ? "#FFFFFF" : "{INK}"'
    return {
        "width": w, "height": h, "padding": 0, "background": "transparent", "autosize": "none",
        "data": [{"name": "dataset"}, {"name": "g", "source": "dataset", "transform": [
            {"type": "formula", "as": "pos", "expr": 'datum["Position"]'}, {"type": "formula", "as": "rev", "expr": 'datum["Revenue ₹ Cr"]'},
            {"type": "aggregate", "groupby": ["pos"], "fields": ["rev", "rev"], "ops": ["sum", "count"], "as": ["rev", "n"]},
            {"type": "formula", "as": "ord", "expr": 'indexof(["Star", "Raise yield", "Fill seats", "Review route"], datum.pos)'},
            {"type": "stack", "field": "rev", "sort": {"field": "ord"}, "as": ["a", "b"]},
            {"type": "joinaggregate", "fields": ["rev"], "ops": ["sum"], "as": ["tot"]}]}],
        "scales": [{"name": "x", "type": "linear", "domain": {"signal": '[0, data("g").length ? data("g")[0].tot : 1]'}, "range": [0, w]}],
        "marks": [
            {"type": "rect", "from": {"data": "g"}, "encode": {"update": {
                "x": {"signal": 'scale("x", datum.a) + 1'}, "x2": {"signal": 'scale("x", datum.b) - 1'}, "y": {"value": 0}, "height": {"value": h - 26},
                "cornerRadius": {"value": 4}, "fill": {"signal": colour}}}},
            t((h - 26) * 0.32, 'format(datum.rev / datum.tot, ".0%")', 24, on, DIN),
            t((h - 26) * 0.70, verb, 12, on, FONT, 600),
            t(h - 11, 'scale("x", datum.b - datum.a) < 130 ? datum.n + " routes" : datum.n + " routes · ₹" + format(datum.rev, ".1f") + " Cr"', 10.5, f'"{MUTED}"')]}


def review_ladder(w, h, n=6):
    """The biggest routes that trail the network on both measures: revenue bar plus the two gaps.
    One row per route: Route, Revenue ₹ Cr, Position, Load gap, RASK gap."""
    col = lambda x, sig, fill, align="right", weight="normal": {
        "type": "text", "from": {"data": "t"}, "encode": {"update": {
            "x": {"value": x}, "y": {"scale": "y", "field": "Route", "band": 0.5}, "text": {"signal": sig}, "align": {"value": align},
            "baseline": {"value": "middle"}, "font": {"value": FONT}, "fontSize": {"value": 11}, "fontWeight": {"value": weight},
            "fill": {"value": fill}}}}
    hd = lambda x, text, align="right": {"type": "text", "encode": {"enter": {
        "x": {"value": x}, "y": {"value": 6}, "text": {"value": text}, "align": {"value": align}, "font": {"value": FONT},
        "fontSize": {"value": 10}, "fill": {"value": MUTED}, "baseline": {"value": "middle"}}}}
    return {
        "width": w, "height": h, "padding": 0, "background": "transparent", "autosize": "none",
        "data": [{"name": "dataset"}, {"name": "t", "source": "dataset", "transform": [
            {"type": "filter", "expr": 'datum["Position"] === "Review route"'},
            {"type": "window", "sort": {"field": "Revenue ₹ Cr", "order": "descending"}, "ops": ["row_number"], "as": ["rk"]},
            {"type": "filter", "expr": f"datum.rk <= {n}"}, {"type": "collect", "sort": {"field": "rk"}}]}],
        "scales": [
            {"name": "y", "type": "band", "domain": {"data": "t", "field": "Route"}, "range": [16, h], "padding": 0.3},
            {"name": "x", "type": "linear", "domain": {"data": "t", "field": "Revenue ₹ Cr"}, "range": [0, w - 290], "zero": True}],
        "marks": [
            hd(0, "Route", "left"), hd(70, "Revenue, ₹ Cr", "left"), hd(w - 82, "Load gap"), hd(w, "RASK gap"),
            {"type": "rect", "from": {"data": "t"}, "encode": {"update": {
                "x": {"value": 70}, "width": {"scale": "x", "field": "Revenue ₹ Cr"}, "y": {"scale": "y", "field": "Route"},
                "height": {"scale": "y", "band": 1}, "fill": {"value": "#C2441F"}, "cornerRadius": {"value": 2}}}},
            {"type": "text", "from": {"data": "t"}, "encode": {"update": {
                "x": {"signal": '76 + scale("x", datum["Revenue ₹ Cr"])'}, "y": {"scale": "y", "field": "Route", "band": 0.5},
                "text": {"signal": 'format(datum["Revenue ₹ Cr"], ".2f")'}, "baseline": {"value": "middle"}, "font": {"value": FONT},
                "fontSize": {"value": 11}, "fill": {"value": INK}}}},
            col(0, 'datum["Route"]', INK, "left", 600),
            col(w - 82, 'format(datum["Load gap"], "+.1f") + " pp"', INK), col(w, 'format(datum["RASK gap"], "+.0%")', INK)]}
