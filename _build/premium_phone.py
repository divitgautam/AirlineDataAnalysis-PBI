"""Phone versions of the premium charts (Power BI phone canvas: 324 px wide, 288 px inside a visual). Same data, colours and field names as
premium_vega.py and premium_pages.py; only the layout changes. build_report.py stores them in mobile.json, so the desktop page is never touched."""
import premium_vega as pv
from premium_pages import RED, base, bridge, demand_gap, distance_scatter, fan, lever_list, market_pair, rask_plane, season_grid, txt
from premium_measures import STAGE_B
from premium_vega import AMBER, BLUE, DIN, FONT, INK, MUTED, NIGHT, REVIEW, STAR, TXT, TXT_2

PW = 288


def _texts(spec, starts):
    """Text marks whose text expression starts with one of the strings."""
    return [m for m in spec["marks"] if m["type"] == "text" and m["encode"].get("update", {}).get("text", {}).get("signal", "").startswith(starts)]


def _set(marks, **props):
    assert marks, props
    for m in marks:
        m["encode"]["update"].update({k: v if isinstance(v, dict) else {"value": v} for k, v in props.items()})


def route_map(map_h=300):
    """India fills the width; routes to the Gulf leave the map on the left. The group key moves below the map."""
    keep = pv.LON0
    pv.LON0 = 67.2
    try:
        s = pv.route_map(PW, map_h)
    finally:
        pv.LON0 = keep
    s["height"] = map_h + 118
    for m in s["marks"]:
        up = m["encode"].get("update", {})
        if m["type"] == "text":                      # airport labels: the six biggest; Mumbai's sits in the sea below it
            up["text"] = {"signal": 'datum.x1 < 0 ? "" : datum.rk <= 3 ? datum.o + "  ₹" + format(datum.dep, ".1f") + " Cr" : datum.rk <= 6 && datum.o !== "GOX" ? datum.o : ""'}
            up["fontSize"] = {"signal": "datum.rk <= 3 ? 12.5 : 10.5"}
            up["x"] = {"signal": 'datum.o === "BOM" ? 4 : datum.x1 + datum.side * (sqrt(datum.dep) * 2.4 + 7)'}
            up["y"] = {"signal": 'datum.y1 + (datum.o === "BOM" ? 24 : 1)'}
            up["align"] = {"signal": 'datum.o !== "BOM" && datum.side < 0 ? "right" : "left"'}
        elif m["type"] == "group" and "x" in m["encode"]["enter"]:
            m["encode"]["enter"].update({"y": {"value": map_h + 6}, "width": {"value": PW}, "fillOpacity": {"value": 0}})
    return s


def action_rows(h=132):
    """The action split as four bars: verb, share, routes and revenue."""
    d = pv.action_ribbon(PW, 96)["data"]
    colour = 'datum.pos === "Star" ? "#1673C8" : datum.pos === "Raise yield" ? "#7FA6CC" : datum.pos === "Fill seats" ? "#C3D3E3" : "#C2441F"'
    verb = 'datum.pos === "Star" ? "Protect" : datum.pos === "Raise yield" ? "Raise fares" : datum.pos === "Fill seats" ? "Fill seats" : "Review"'
    y = 'scale("y", datum.ord)'
    return base(PW, h, d, [{"name": "y", "type": "band", "domain": {"data": "g", "field": "ord", "sort": True}, "range": [0, h]},
                           {"name": "x", "type": "linear", "domain": {"data": "g", "field": "rev"}, "range": [0, PW], "zero": True}],
                [txt("g", 0, y + " + 9", verb, 12, INK, weight=600), txt("g", PW, y + " + 9", 'format(datum.rev / datum.tot, ".0%")', 16, INK, DIN, align="right"),
                 txt("g", PW - 44, y + " + 9", 'datum.n + " routes · ₹" + format(datum.rev, ".1f") + " Cr"', 10.5, align="right"),
                 {"type": "rect", "from": {"data": "g"}, "encode": {"update": {"x": {"value": 0}, "width": {"scale": "x", "field": "rev"}, "y": {"signal": y + " + 19"},
                                                                               "height": {"value": 8}, "cornerRadius": {"value": 3}, "fill": {"signal": colour}}}}])


def review_rows(h=264):
    """Each review route on two lines: revenue bar on top, the three gaps in words."""
    d = pv.review_ladder(508, 114)["data"]
    y = 'scale("y", datum.rk)'
    return base(PW, h, d, [{"name": "y", "type": "band", "domain": {"data": "t", "field": "rk", "sort": True}, "range": [16, h]},
                           {"name": "x", "type": "linear", "domain": {"data": "t", "field": "Revenue ₹ Cr"}, "range": [0, 130], "zero": True}],
                [txt(None, 0, 6, '"Route and revenue, ₹ Cr"', 10), txt(None, PW, 6, '"RASK at its distance"', 10, align="right"),
                 txt("t", 0, y + " + 12", 'datum["Route"]', 12, INK, weight=600),
                 {"type": "rect", "from": {"data": "t"}, "encode": {"update": {"x": {"value": 66}, "width": {"scale": "x", "field": "Revenue ₹ Cr"}, "y": {"signal": y + " + 5"},
                                                                               "height": {"value": 14}, "cornerRadius": {"value": 2}, "fill": {"value": RED}}}},
                 txt("t", '72 + scale("x", datum["Revenue ₹ Cr"])', y + " + 12", 'format(datum["Revenue ₹ Cr"], ".2f")', 11, INK),
                 txt("t", PW, y + " + 12", 'format(datum["Distance gap"], "+.0%")', 14, f'datum["Distance gap"] < 0 ? "{RED}" : "{BLUE}"', DIN, align="right"),
                 txt("t", 0, y + " + 29", '"Against the network: load " + format(datum["Load gap"], "+.1f") + " pp, RASK " + format(datum["RASK gap"], "+.0%")', 10.5)])


def demand(h=250):
    s = demand_gap(PW + 40, h)                       # the desktop version keeps 118 px for its labels; 78 are enough here
    s["width"] = PW
    s["scales"][0]["range"][0] = 8
    _set(_texts(s, "isValid(datum.a)"), x=0, y=8, align="left", fontSize=11,
         text={"signal": 'isValid(datum.a) && isValid(datum.b) ? "Fare ₹" + format(datum.b, ",.0f") + " before Nov 2024, ₹" + format(datum.a, ",.0f") + " since (" + format(datum.a / datum.b - 1, "+.0%") + ")" : ""'})
    _set(_texts(s, 'datum["Order"] % 100'), text={"signal": 'indexof([202401, 202405, 202409, 202501, 202505], datum["Order"]) >= 0 ? datum["Month"] : ""'}, fontSize=10,
         align={"signal": 'datum["Order"] === 202401 ? "left" : "center"'}, x={"signal": 'datum["Order"] === 202401 ? 0 : scale("x", datum["Order"])'})
    _set(_texts(s, '"2024 average'), x=PW - 68, y={"signal": 'scale("y", 100) + 8'}, text={"signal": '"100 = 2024"'})
    return s


def bridge_rows(h=196):
    """The revenue bridge turned on its side: one row per step."""
    d = bridge(570, 114)["data"]
    y, x0, x1 = 'scale("y", datum.i) + bandwidth("y") / 2', 100, PW - 58
    return base(PW, h, d, [{"name": "y", "type": "band", "domain": {"data": "s", "field": "i", "sort": True}, "range": [0, h], "paddingInner": 0.3},
                           {"name": "x", "type": "linear", "domain": {"data": "s", "fields": ["a", "b"]}, "range": [x0, x1], "zero": True}],
                [{"type": "rect", "from": {"data": "s"}, "encode": {"update": {
                    "x": {"scale": "x", "field": "a"}, "x2": {"scale": "x", "field": "b"}, "y": {"scale": "y", "field": "i"}, "height": {"scale": "y", "band": 1}, "cornerRadius": {"value": 2},
                    "fill": {"signal": f'datum.tot ? "{INK}" : datum.v < 0 ? "{RED}" : "{BLUE}"'}}}},
                 txt("s", 0, y, "datum.k", 11, INK),
                 txt("s", PW, y, 'datum.tot ? "₹" + format(datum.v, ".1f") + " Cr" : format(datum.v, "+.1f")', 12, INK, DIN, align="right")])


def season(h=150):
    s = season_grid(PW, h)
    s["scales"][0]["range"] = [26, PW]
    _set(_texts(s, "datum.Order % 100"), align={"signal": 'datum.Order === 202505 ? "right" : "left"'},
         x={"signal": 'scale("x", datum.Order) + (datum.Order === 202505 ? bandwidth("x") : 0)'},
         text={"signal": 'indexof([202401, 202405, 202409, 202501, 202505], datum.Order) >= 0 ? datum.Month : ""'})
    return s


def rask(h=280):
    s = rask_plane(PW, h)
    s["axes"][0]["tickCount"] = 4
    tag = next(d for d in s["data"] if d["name"] == "tag")
    tag["transform"][0]["expr"] = "datum.rask === datum.lo || datum.rask === datum.hi || datum.Order === datum.o1"      # the first month is left out: it collides here
    for m in _texts(s, 'datum["Month"]'):
        up = m["encode"]["update"]
        up.update({"fontSize": {"value": 10.5}, "x": {"signal": f'min({PW - 74}, {up["x"]["signal"]})'}})     # the peak stays inside the chart
    return s


def distance(h=190):
    s = distance_scatter(PW, h, STAGE_B)
    s["axes"][0]["tickCount"] = 4
    s["scales"][1]["range"][1] = 40
    _set(_texts(s, '"●  Domestic'), x=0, align="left")
    _set(_texts(s, '"●  International'), x=70, align="left")
    _set(_texts(s, '"Line'), x=0, y=24, align="left")
    return s


def markets(h=164):
    """One block per market with its four figures side by side."""
    cols = [("Load factor", 'format(datum.lf, ".1%")'), ("Avg length", 'format(datum.akm, ",.0f") + " km"'), ("RASK", '"₹" + format(datum.rask, ".3f")'), ("Yield per pax-km", '"₹" + format(datum.yi, ".3f")')]
    d, xs, y = market_pair(508, 114)["data"], (12, 76, 146, 206), 'scale("y", datum.Market)'
    return base(PW, h, d, [{"name": "y", "type": "band", "domain": {"data": "g", "field": "Market", "sort": True}, "range": [0, h], "padding": 0.06}],
                [{"type": "rect", "from": {"data": "g"}, "encode": {"update": {"x": {"value": 0}, "x2": {"value": PW}, "y": {"scale": "y", "field": "Market"}, "height": {"scale": "y", "band": 1}, "fill": {"value": "#F3F6FA"}, "cornerRadius": {"value": 5}}}},
                 {"type": "rect", "from": {"data": "g"}, "encode": {"update": {"x": {"value": 0}, "width": {"value": 4}, "y": {"scale": "y", "field": "Market"}, "height": {"scale": "y", "band": 1}, "cornerRadius": {"value": 2},
                                                                               "fill": {"signal": f'datum.Market === "International" ? "{RED}" : "{BLUE}"'}}}},
                 txt("g", 12, y + " + 15", "datum.Market", 12.5, INK, weight=600),
                 *[txt("g", x, y + " + 39", s, 15.5, INK, DIN) for x, (_, s) in zip(xs, cols)], *[txt("g", x, y + " + 57", f'"{lab}"', 10) for x, (lab, _) in zip(xs, cols)]])


def evidence(rows, rh=88):
    """Five stacked blocks: question, answer, 95% range on its own scale, what to do."""
    h, vals = rh * len(rows), []
    for i, r in enumerate(rows):
        m = max(abs(r["lo"]), abs(r["hi"])) * 1.08
        sx = lambda v: 6 + (v + m) / (2 * m) * (PW - 12)
        vals.append({**r, "y": rh * i, "a": sx(r["lo"]), "b": sx(r["hi"]), "c": sx(r["est"]), "t": None if r.get("ref") is None else sx(r["ref"])})
    tone = f'datum.tone === "act" ? "{STAR}" : datum.tone === "risk" ? "{REVIEW}" : "#8FA9C6"'
    rule = lambda x, x2, y, y2, stroke, **more: {"type": "rule", "from": {"data": "e"}, "encode": {"enter": {"x": x, "x2": x2, "y": {"signal": y}, "y2": {"signal": y2}, "stroke": stroke, **more}}}
    mid = {"value": PW / 2}
    return base(PW, h, [{"name": "dataset"}, {"name": "e", "values": vals}], [], [
        rule({"value": 0}, {"value": PW}, f"datum.y + {rh - 4}", f"datum.y + {rh - 4}", {"value": "#1B3A5C"}),
        rule(mid, mid, "datum.y + 42", "datum.y + 62", {"value": "#6E8FB3"}, strokeDash={"value": [3, 3]}),
        txt("e", 0, "datum.y + 9", "datum.q", 12.5, TXT),
        txt("e", 0, "datum.y + 30", "datum.big", 16, tone, DIN), txt("e", PW, "datum.y + 30", "datum.verdict", 12, tone, weight=600, align="right"),
        rule({"field": "a"}, {"field": "b"}, "datum.y + 52", "datum.y + 52", {"signal": tone}, strokeWidth={"value": 7}, strokeOpacity={"value": 0.45}, strokeCap={"value": "round"}),
        {"type": "symbol", "from": {"data": "e"}, "encode": {"enter": {"x": {"field": "c"}, "y": {"signal": "datum.y + 52"}, "size": {"value": 130}, "fill": {"signal": tone}, "stroke": {"value": NIGHT}, "strokeWidth": {"value": 1.5}}}},
        rule({"signal": "isValid(datum.t) ? datum.t : -20"}, {"signal": "isValid(datum.t) ? datum.t : -20"}, "datum.y + 43", "datum.y + 61", {"value": AMBER}, strokeWidth={"value": 2}),
        txt("e", "isValid(datum.t) ? datum.t : -200", "datum.y + 72", '"target"', 10, AMBER, align="center"),
        txt("e", 0, "datum.y + 72", "datum.range", 10.5, TXT_2), txt("e", PW, "datum.y + 72", "datum.act", 10.5, TXT_2, align="right")])


def city_check(rows, rh=58):
    h = 20 + rh * len(rows)
    vals = [{**r, "y": 20 + rh * i} for i, r in enumerate(rows)]
    x = lambda f: f"10 + datum.{f} * {PW - 34}"
    dot = lambda f, c: {"type": "symbol", "from": {"data": "e"}, "encode": {"enter": {"x": {"signal": x(f)}, "y": {"signal": "datum.y + 42"}, "size": {"value": 120}, "fill": {"value": c}}}}
    return base(PW, h, [{"name": "dataset"}, {"name": "e", "values": vals}], [], [
        txt(None, 0, 7, '"●  as recorded"', 10.5, MUTED), txt(None, 96, 7, '"●  corrected"', 10.5, BLUE),
        {"type": "rule", "from": {"data": "e"}, "encode": {"enter": {"x": {"signal": x("a")}, "x2": {"signal": x("b")}, "y": {"signal": "datum.y + 42"}, "stroke": {"value": "#BFD3E8"}, "strokeWidth": {"value": 5}}}},
        txt("e", 0, "datum.y + 12", "datum.label", 11.5, INK), dot("a", MUTED), dot("b", BLUE),
        txt("e", x("a"), "datum.y + 27", 'format(datum.a, ".0%")', 11, MUTED, align="center"), txt("e", x("b"), "datum.y + 27", 'format(datum.b, ".1%")', 12, BLUE, DIN, align="center")])


def limits(rows, rh=60):
    h, vals = rh * len(rows), [{**r, "y": rh * i} for i, r in enumerate(rows)]
    return base(PW, h, [{"name": "dataset"}, {"name": "e", "values": vals}], [], [
        {"type": "rect", "from": {"data": "e"}, "encode": {"enter": {"x": {"value": 0}, "y": {"signal": "datum.y + 2"}, "width": {"value": 3}, "height": {"value": rh - 12}, "fill": {"value": AMBER}, "cornerRadius": {"value": 2}}}},
        txt("e", 12, f"datum.y + {rh / 2 - 4}", "datum.big", 20, INK, DIN),
        {"type": "text", "from": {"data": "e"}, "encode": {"enter": {"x": {"value": 122}, "y": {"signal": "datum.y + 12"}, "text": {"field": "lines"}, "font": {"value": FONT}, "fontSize": {"value": 11},
                                                                     "lineHeight": {"value": 15}, "fill": {"value": MUTED}}}}])


def forecast(h=250):
    s = fan(PW, h)
    s["axes"][0]["tickCount"] = 4
    s["axes"][0]["labelOverlap"] = True
    s["scales"][0]["range"] = [34, PW - 52]
    _set(_texts(s, '"Forecast'), text={"signal": '"Forecast"'})
    ends = _texts(s, 'format(datum["')
    _set(ends, x=PW - 42)
    return s


def levers(names, h=312):
    s = lever_list(PW, h, names)
    conf = _texts(s, "lower(")
    _set(conf, x=0, align="left", y={"signal": 'scale("y", datum.i) + 62'})
    _set(_texts(s, '"+₹"'), fontSize=16)
    return s


def outlook(h=146):
    """The year's four figures as two by two."""
    cells = [("2025 revenue", "Revenue", "Revenue note", BLUE), ("80% range", "Range", None, None), ("2025 passengers", "Passengers", "Passengers note", BLUE), ("Backtest error, Mar–May", "Error", "Error note", MUTED)]
    m = []
    for i, (lab, big, note, c) in enumerate(cells):
        x, y = (0, 158)[i % 2], (i // 2) * 76
        m += [txt(None, x, y + 7, f'"{lab}"', 10.5), txt("dataset", x, y + 30, f'datum["{big}"]', 20 if big != "Range" else 16, INK, DIN)]
        if note: m.append(txt("dataset", x, y + 51, f'datum["{note}"]', 10, c))
    return base(PW, h, [{"name": "dataset"}], [], m)


def tests(rows, rh=40):
    h, vals = rh * len(rows) + 30, [{**r, "y": rh * i} for i, r in enumerate(rows)]
    k = (PW - 70) / 17
    return base(PW, h, [{"name": "dataset"}, {"name": "e", "values": vals}], [], [
        txt("e", 0, "datum.y + 9", "datum.t", 11.5, INK, weight=600), txt("e", PW, "datum.y + 9", "datum.goal", 10.5, align="right"),
        {"type": "rect", "from": {"data": "e"}, "encode": {"enter": {"x": {"value": 0}, "width": {"signal": f"datum.weeks * {k}"}, "y": {"signal": "datum.y + 18"}, "height": {"value": 11}, "fill": {"value": BLUE}, "cornerRadius": {"value": 3}}}},
        txt("e", f"datum.weeks * {k} + 7", "datum.y + 24", 'datum.weeks + " weeks"', 11.5, INK, DIN),
        txt(None, 0, h - 21, '"Departures alternate between test and control;"', 10), txt(None, 0, h - 7, '"the capacity pilot pairs whole routes."', 10)])
