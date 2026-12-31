"""Vega specs for the Deneb visuals of the premium build. Each function returns a dict whose data source is Deneb's "dataset".
Field names equal the display names bound in build_report.py. Night Operations palette: one dark focal panel per page."""

import csv
import json
from pathlib import Path

LAND, COAST = "#0F2A47", "#24507D"
NIGHT, NIGHT_2, GRID = "#07182B", "#0C2744", "#1B3A5C"
STAR, REVIEW, OTHER, AMBER = "#5BC0EB", "#FF7A59", "#5F7C9B", "#F5A623"
TXT, TXT_2 = "#FFFFFF", "#A9C7E8"
FONT, DIN = "Segoe UI", "Bahnschrift, Segoe UI Semibold, Segoe UI"


def _airport_label(halo):
    """Label twice: a dark halo first, so lines never run through the text."""
    return {"type": "text", "from": {"data": "airports"}, "interactive": False, "encode": {"update": {
        "x": {"signal": "datum.x1 + datum.side * (sqrt(datum.dep) * 2.4 + 7)"}, "y": {"signal": "datum.y1 + 1"},
        "text": {"signal": 'datum.rk <= 3 ? datum.o + "  ₹" + format(datum.dep, ".1f") + " Cr" : '
                           'datum.rk <= 9 || datum.x1 < 330 || datum.o === "BOM" ? datum.o : ""'},
        "align": {"signal": 'datum.side < 0 ? "right" : "left"'}, "baseline": {"value": "middle"}, "font": {"value": DIN},
        "fontSize": {"signal": "datum.rk <= 3 ? 14 : 10.5"},
        "fill": {"signal": f'"{NIGHT}"' if halo else f'datum.rk <= 3 ? "{TXT}" : "{TXT_2}"'},
        "stroke": {"value": NIGHT if halo else "transparent"}, "strokeWidth": {"value": 7 if halo else 0},
        "strokeJoin": {"value": "round"}}}}


def airport_xy():
    """Airport coordinates from reference/airports.csv, embedded in the spec (fixed reference data, so the model needs no change)."""
    path = Path(__file__).resolve().parents[1] / "reference" / "airports.csv"
    return [{"id": r["IATA"], "city": r["City"], "lat": float(r["Latitude"]), "lon": float(r["Longitude"])}
            for r in csv.DictReader(open(path, encoding="utf-8-sig"))]


# map window: one scale for both axes (a degree of longitude is cos(21 N) as long as one of latitude), so India keeps its shape
LON0, LAT0, TOP = 33.4, 35.4, 8


def _k(h):
    return (h - 16) * 0.934 / 28.2           # pixels per degree of longitude; 28.2 degrees of latitude fill the height


def land_path(h):
    """Coastline as one SVG path in map pixels (reference/land_window.json, see make_land.py)."""
    k = _k(h)
    ring = lambda r: "M" + "L".join(f"{(x - LON0) * k:.0f},{TOP + (LAT0 - y) * k / 0.934:.0f}" for x, y in r) + "Z"
    return "".join(ring(r) for r in json.loads((Path(__file__).resolve().parents[1] / "reference" / "land_window.json").read_text(encoding="utf-8")))


def route_map(w=744, h=372):
    """Every directed route as an arc (width = revenue, colour = position against the network); airports sized by departing revenue.
    One dataset row per route: Route (IATA-IATA), Flights, Revenue ₹ Cr, Load factor, RASK, Position, Distance gap."""
    num = lambda f: f"datum['{f}']".replace("'", '"')      # double quotes only: single quotes break the PBIR literal
    proj = lambda lon, lat: (f'scale("x", {lon})', f'scale("y", {lat})')
    colour = f'datum.pos === "Star" ? "{STAR}" : datum.pos === "Review route" ? "{REVIEW}" : "{OTHER}"'
    on = '(!focus || focus === datum.grp) && (!hub || datum.o === hub || datum.d === hub)'
    legend_text = lambda dy, sig, size, weight, fill: {"type": "text", "from": {"data": "legend"}, "interactive": False, "encode": {"update": {
        "x": {"value": 22}, "y": {"signal": f"datum.i * 34 + 9 + {dy}"}, "text": {"signal": sig}, "font": {"value": FONT}, "fontSize": {"value": size},
        "fontWeight": {"value": weight}, "baseline": {"value": "middle"}, "fill": {"value": fill},
        "fillOpacity": {"signal": "!focus || focus === datum.key ? 1 : 0.4"}}}}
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
                {"type": "formula", "as": "city", "expr": "datum.oo ? datum.oo.city : null"},
                {"type": "formula", "as": "rare", "expr": 'datum["Flights"] <= 2'},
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
                {"type": "aggregate", "groupby": ["o", "city", "x1", "y1"], "fields": ["rev", "Flights"], "ops": ["sum", "sum"], "as": ["dep", "nf"]},
                {"type": "window", "sort": {"field": "dep", "order": "descending"}, "ops": ["rank"], "as": ["rk"]},
                # hubs that would collide keep a hand-set label side
                {"type": "formula", "as": "side", "expr": 'indexof(["BLR", "AMD", "GOX", "BOM"], datum.o) >= 0 ? -1 : 1'}]},
            {"name": "groups", "source": "routes", "transform": [
                {"type": "aggregate", "groupby": ["grp"], "fields": ["rev", "rev"], "ops": ["sum", "count"], "as": ["rev", "n"]},
                {"type": "joinaggregate", "fields": ["rev"], "ops": ["sum"], "as": ["tot"]}]},
            {"name": "legend", "values": [
                {"key": "Star", "label": "Star", "note": "beats the network on load and RASK", "c": STAR, "i": 0},
                {"key": "Other", "label": "Ahead on one", "note": "strong on load or RASK, not both", "c": OTHER, "i": 1},
                {"key": "Review route", "label": "Review", "note": "trails the network on both", "c": REVIEW, "i": 2}],
             "transform": [
                {"type": "lookup", "from": "groups", "key": "grp", "fields": ["key"], "as": ["g"]},
                {"type": "filter", "expr": "datum.g"},
                {"type": "formula", "as": "share", "expr": 'datum.g.n + " routes · " + format(datum.g.rev / datum.g.tot, ".0%") + " of revenue"'}]},
        ],
        "scales": [
            {"name": "x", "type": "linear", "domain": [LON0, LON0 + w / _k(h)], "range": [0, w], "zero": False},
            {"name": "y", "type": "linear", "domain": [LAT0 - 28.2, LAT0], "range": [h - 16 + TOP, TOP], "zero": False},
            {"name": "sw", "type": "sqrt", "domain": [0, 3.3], "range": [0.35, 6.5], "clamp": True},
            {"name": "sz", "type": "linear", "domain": [0, 20], "range": [14, 520], "clamp": True}],
        "marks": [
            {"type": "group", "encode": {"enter": {"width": {"value": w}, "height": {"value": h}, "cornerRadius": {"value": 8}, "clip": {"value": True}}}, "marks": [
                {"type": "path", "interactive": False, "encode": {"enter": {"path": {"value": land_path(h)}, "fill": {"value": LAND},
                                                                          "stroke": {"value": COAST}, "strokeWidth": {"value": 0.8}}}}]},
            {"type": "path", "from": {"data": "routes"}, "name": "route", "encode": {
                "enter": {"path": {"field": "arc"}, "fill": {"value": "transparent"}, "strokeCap": {"value": "round"}},
                "update": {"stroke": {"signal": colour}, "strokeWidth": {"scale": "sw", "field": "rev"},
                           "strokeOpacity": {"signal": f'{on} ? (datum.rare ? 0.12 : datum.grp === "Other" ? 0.42 : 0.8) : 0.05'},
                           "tooltip": {"signal": '{"Route": datum.oo.city + " to " + datum.dd.city, "Flights": format(datum["Flights"], ","), "Revenue": "₹" + format(datum.rev, ".2f") + " Cr", '
                                                 '"Load factor": format(datum["Load factor"], ".1%"), "RASK": "₹" + format(datum["RASK"], ".3f"), '
                                                 '"RASK vs its distance": format(datum["Distance gap"], "+.0%"), "Group": datum.pos}'}},
                "hover": {"stroke": {"value": TXT}, "strokeOpacity": {"value": 1}}}},
            {"type": "symbol", "from": {"data": "airports"}, "interactive": False, "encode": {"update": {
                "x": {"field": "x1"}, "y": {"field": "y1"}, "size": {"signal": 'scale("sz", datum.dep) * 3.2'},
                "fill": {"value": AMBER}, "fillOpacity": {"signal": "datum.rk <= 3 ? 0.16 : 0"}}}},
            {"type": "symbol", "from": {"data": "airports"}, "name": "airport", "encode": {"update": {
                "x": {"field": "x1"}, "y": {"field": "y1"}, "size": {"scale": "sz", "field": "dep"},
                "fill": {"signal": f'datum.rk <= 3 ? "{AMBER}" : "{TXT}"'}, "stroke": {"value": NIGHT}, "strokeWidth": {"value": 1.2},
                "tooltip": {"signal": '{"Airport": datum.city + " (" + datum.o + ")", "Departing flights": format(datum.nf, ","), "Departing revenue": "₹" + format(datum.dep, ".2f") + " Cr"}'}}}},
            _airport_label(halo=True), _airport_label(halo=False),
            {"type": "group", "encode": {"enter": {"x": {"value": 0}, "y": {"value": h - 112}, "width": {"value": 262}, "height": {"value": 110},
                "fill": {"value": NIGHT}, "fillOpacity": {"value": 0.88}, "cornerRadius": {"value": 8}}}, "marks": [
                {"type": "rect", "from": {"data": "legend"}, "encode": {"update": {
                    "x": {"value": 10}, "y": {"signal": "datum.i * 34 + 9"}, "width": {"value": 4}, "height": {"value": 25}, "cornerRadius": {"value": 2},
                    "fill": {"field": "c"}, "fillOpacity": {"signal": "!focus || focus === datum.key ? 1 : 0.3"}}}},
                legend_text(8, 'datum.label + "  ·  " + datum.share', 12, 600, TXT), legend_text(23, "datum.note", 10.5, 400, TXT_2),
                {"type": "rect", "from": {"data": "legend"}, "name": "legend_hit", "encode": {"update": {
                    "x": {"value": 0}, "y": {"signal": "datum.i * 34 + 4"}, "width": {"value": 262}, "height": {"value": 34},
                    "fill": {"value": "transparent"}, "cursor": {"value": "pointer"}}}}]},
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
            head(26, "Headline", 29, DIN, INK), head(66, "Change", 11, FONT, BLUE),
            {"type": "line", "from": {"data": "m"}, "encode": {"update": {
                "x": {"scale": "x", "field": "Order"}, "y": {"scale": "y", "field": "v"}, "stroke": {"value": BLUE},
                "strokeWidth": {"value": 2.2}, "interpolate": {"value": "monotone"}, "strokeCap": {"value": "round"}}}},
            {"type": "symbol", "from": {"data": "ends"}, "encode": {"update": {
                "x": {"scale": "x", "field": "Order"}, "y": {"scale": "y", "field": "v"}, "size": {"value": 42},
                "fill": {"value": "#FFFFFF"}, "strokeWidth": {"value": 2},
                "stroke": {"signal": f'datum.v === datum.hi ? "{BLUE}" : "#C2441F"'}}}},
            {"type": "text", "from": {"data": "ends"}, "encode": {"update": {
                "x": {"signal": 'scale("x", datum.Order) + (scale("x", datum.Order) > ' + str(w - 60) + " ? 20 : 0)"}, "y": {"scale": "y", "field": "v"},
                "align": {"signal": 'scale("x", datum.Order) > ' + str(w - 60) + ' ? "right" : "center"'},   # a peak in the last month stays inside the tile
                "dy": {"signal": "datum.v === datum.hi ? -9 : 17"}, "text": {"signal": f'datum["Month"] + "  " + {f}'},
                "font": {"value": FONT}, "fontSize": {"value": 10}, "fontWeight": {"value": 600},
                "fill": {"signal": f'datum.v === datum.hi ? "{BLUE}" : "#C2441F"'}}}}]}


def action_ribbon(w, h):
    """Revenue split by what each route group needs. One row per route: Position, Revenue ₹ Cr."""
    colour = 'datum.pos === "Star" ? "#1673C8" : datum.pos === "Raise yield" ? "#7FA6CC" : datum.pos === "Fill seats" ? "#C3D3E3" : "#C2441F"'
    dark = 'datum.pos === "Star" || datum.pos === "Review route"'
    verb = ('datum.pos === "Star" ? "Protect" : datum.pos === "Raise yield" ? "Raise fares" : '
            'datum.pos === "Fill seats" ? "Fill seats" : "Review"')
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
    """The biggest routes that trail the network on both measures: revenue bar plus the gaps.
    One row per route: Route, Revenue ₹ Cr, Position, Load gap, RASK gap, Distance gap (RASK against routes of the same length)."""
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
            {"name": "x", "type": "linear", "domain": {"data": "t", "field": "Revenue ₹ Cr"}, "range": [0, w - 370], "zero": True}],
        "marks": [
            hd(0, "Route", "left"), hd(70, "Revenue, ₹ Cr", "left"), hd(w - 160, "Load gap"), hd(w - 84, "RASK gap"), hd(w, "At its distance"),
            {"type": "rect", "from": {"data": "t"}, "encode": {"update": {
                "x": {"value": 70}, "width": {"scale": "x", "field": "Revenue ₹ Cr"}, "y": {"scale": "y", "field": "Route"},
                "height": {"scale": "y", "band": 1}, "fill": {"value": "#C2441F"}, "cornerRadius": {"value": 2}}}},
            {"type": "text", "from": {"data": "t"}, "encode": {"update": {
                "x": {"signal": '76 + scale("x", datum["Revenue ₹ Cr"])'}, "y": {"scale": "y", "field": "Route", "band": 0.5},
                "text": {"signal": 'format(datum["Revenue ₹ Cr"], ".2f")'}, "baseline": {"value": "middle"}, "font": {"value": FONT},
                "fontSize": {"value": 11}, "fill": {"value": INK}}}},
            col(0, 'datum["Route"]', INK, "left", 600),
            col(w - 160, 'format(datum["Load gap"], "+.1f") + " pp"', MUTED), col(w - 84, 'format(datum["RASK gap"], "+.0%")', MUTED),
            {"type": "text", "from": {"data": "t"}, "encode": {"update": {
                "x": {"value": w}, "y": {"scale": "y", "field": "Route", "band": 0.5}, "text": {"signal": 'format(datum["Distance gap"], "+.0%")'},
                "align": {"value": "right"}, "baseline": {"value": "middle"}, "font": {"value": FONT}, "fontSize": {"value": 12}, "fontWeight": {"value": 700},
                "fill": {"signal": 'datum["Distance gap"] < 0 ? "#C2441F" : "#1673C8"'}}}}]}
