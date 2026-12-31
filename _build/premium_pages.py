"""Vega specs for premium pages 2 to 5. Same rules as premium_vega.py: field names equal the display names bound in build_report.py."""
from premium_vega import AMBER, BLUE, DIN, FONT, INK, LINE, MUTED, NIGHT, OTHER, REVIEW, STAR, TXT, TXT_2

RED = "#C2441F"
GRID_D = "#1B3A5C"


def txt(data, x, y, text, size=11, fill=MUTED, font=FONT, weight=400, align="left", base="middle", **more):
    """Text mark. x, y, text and fill are Vega expressions; a plain colour or number works too."""
    sig = lambda v: {"value": v} if isinstance(v, (int, float)) or (isinstance(v, str) and v.startswith("#")) else {"signal": v}
    m = {"type": "text", "interactive": False, "encode": {"update": {
        "x": sig(x), "y": sig(y), "text": {"signal": text}, "font": {"value": font}, "fontSize": {"value": size}, "fontWeight": {"value": weight},
        "fill": sig(fill), "align": {"signal": align} if "?" in align else {"value": align}, "baseline": {"value": base}, **more}}}
    return {**m, "from": {"data": data}} if data else m


def halo(mark, colour=NIGHT, width=5):
    """The same text drawn first as a thick outline, so lines never run through it."""
    up = {**mark["encode"]["update"], "stroke": {"value": colour}, "strokeWidth": {"value": width}, "strokeJoin": {"value": "round"}, "fill": {"value": colour}}
    return [{**mark, "encode": {"update": up}}, mark]


def base(w, h, data, scales, marks, **more):
    return {"width": w, "height": h, "padding": 0, "background": "transparent", "autosize": "none", "data": data, "scales": scales, "marks": marks, **more}


def f_(name, expr):
    return {"type": "formula", "as": name, "expr": expr}


# --------------------------------------------------------------------------------------------------------------- page 2
def demand_gap(w, h):
    """Revenue and passengers as an index (2024 average = 100) with the gap between them filled. One row per month: Month, Order, Revenue, Passengers."""
    L, R, T, B = 34, w - 118, 26, h - 26
    line = lambda field, colour, width: {"type": "line", "from": {"data": "m"}, "encode": {"update": {
        "x": {"scale": "x", "field": "Order"}, "y": {"scale": "y", "field": field}, "stroke": {"value": colour}, "strokeWidth": {"value": width},
        "strokeCap": {"value": "round"}, "strokeJoin": {"value": "round"}}}}
    at = lambda field: f'(scale("y", datum.ri) + scale("y", datum.pi)) / 2 + (datum.{field} >= datum.{"pi" if field == "ri" else "ri"} {"" if field == "ri" else "&& datum.ri !== datum.pi "}? -1 : 1) * max(19, abs(scale("y", datum.ri) - scale("y", datum.pi)) / 2)'
    end = lambda field, label, colour: [                 # the two labels keep 38 px between them when the lines end close together
        txt("last", R + 10, f'{at(field)} - 8', f'"{label}"', 11.5, colour, weight=600),
        txt("last", R + 10, f'{at(field)} + 9', f'format(datum.{field}, ".0f")', 18, TXT, DIN)]
    return base(w, h, [
        {"name": "dataset"},
        {"name": "m", "source": "dataset", "transform": [
            {"type": "filter", "expr": 'datum["Passengers"] > 0'}, f_("y24", 'floor(datum["Order"] / 100) === 2024 ? 1 : 0'),
            f_("r24", 'datum.y24 ? datum["Revenue"] : null'), f_("p24", 'datum.y24 ? datum["Passengers"] : null'), f_("late", 'datum["Order"] >= 202411 ? 1 : 0'),
            {"type": "collect", "sort": {"field": "Order"}},
            {"type": "joinaggregate", "fields": ["r24", "p24", "Order"], "ops": ["average", "average", "max"], "as": ["ra", "pa", "end"]},
            f_("ri", 'datum["Revenue"] / datum.ra * 100'), f_("pi", 'datum["Passengers"] / datum.pa * 100'), f_("fare", 'datum["Revenue"] / datum["Passengers"]')]},
        {"name": "last", "source": "m", "transform": [{"type": "filter", "expr": 'datum["Order"] === datum.end'}]},
        {"name": "nov", "source": "m", "transform": [{"type": "filter", "expr": 'datum["Order"] === 202411'}]},
        {"name": "step", "source": "m", "transform": [
            {"type": "aggregate", "groupby": ["late"], "fields": ["Revenue", "Passengers"], "ops": ["sum", "sum"], "as": ["r", "p"]},
            f_("before", "datum.late ? null : datum.r / datum.p"), f_("after", "datum.late ? datum.r / datum.p : null"),
            {"type": "aggregate", "fields": ["before", "after"], "ops": ["max", "max"], "as": ["b", "a"]}]}],
        [{"name": "x", "type": "point", "domain": {"data": "m", "field": "Order", "sort": True}, "range": [L + 10, R]},
         {"name": "y", "type": "linear", "domain": {"data": "m", "fields": ["ri", "pi"]}, "range": [B - 8, T + 34], "zero": False, "nice": True}],
        [{"type": "rule", "encode": {"enter": {"x": {"value": L}, "x2": {"value": R}, "y": {"scale": "y", "value": 100}, "stroke": {"value": "#4A6A8E"}, "strokeDash": {"value": [3, 4]}}}},
         txt(None, L, 'scale("y", 100) - 8', '"2024 average = 100"', 10, TXT_2),
         {"type": "area", "from": {"data": "m"}, "encode": {"update": {
             "x": {"scale": "x", "field": "Order"}, "y": {"scale": "y", "field": "ri"}, "y2": {"scale": "y", "field": "pi"}, "fill": {"value": STAR}, "fillOpacity": {"value": 0.2}}}},
         line("pi", "#8FA9C6", 2.4), line("ri", STAR, 3.4),
         {"type": "rule", "from": {"data": "nov"}, "encode": {"update": {"x": {"scale": "x", "field": "Order"}, "y": {"value": T + 6}, "y2": {"value": B}, "stroke": {"value": AMBER}, "strokeWidth": {"value": 1.2}}}},
         txt("step", 'scale("x", 202411) - 8', T + 10, 'isValid(datum.a) && isValid(datum.b) ? "Average fare ₹" + format(datum.b, ",.0f") + " before Nov 2024, ₹" + format(datum.a, ",.0f") + " since (" + format(datum.a / datum.b - 1, "+.0%") + ")" : ""',
             12, AMBER, weight=600, align="right"),
         *end("ri", "Revenue", STAR), *end("pi", "Passengers", "#8FA9C6"),
         {"type": "symbol", "from": {"data": "m"}, "encode": {
             "update": {"x": {"scale": "x", "field": "Order"}, "y": {"scale": "y", "field": "ri"}, "size": {"value": 160}, "fill": {"value": STAR}, "fillOpacity": {"value": 0},
                        "tooltip": {"signal": '{"Month": datum["Month"], "Revenue": "₹" + format(datum["Revenue"] / 1e7, ".2f") + " Cr", "Passengers": format(datum["Passengers"], ","), "Average fare": "₹" + format(datum.fare, ",.0f")}'}},
             "hover": {"fillOpacity": {"value": 1}}}},
         txt("m", 'scale("x", datum["Order"])', h - 8, 'datum["Order"] % 100 % 2 === 1 ? datum["Month"] : ""', 10.5, TXT_2, align="center")])


def bridge(w, h):
    """Revenue bridge Jan-May 2024 to Jan-May 2025, the same split as notebook 06: volume, mix and fare on routes flown in both years, new and dropped routes.
    One row per route: Route, R0, P0, R1, P1 (revenue and passengers of both periods)."""
    num = lambda c: f'(datum["{c}"] || 0)'
    return base(w, h, [
        {"name": "dataset"},
        {"name": "r", "source": "dataset", "transform": [
            f_("r0", num("R0")), f_("p0", num("P0")), f_("r1", num("R1")), f_("p1", num("P1")), f_("both", "datum.p0 > 0 && datum.p1 > 0"),
            f_("cr0", "datum.both ? datum.r0 : 0"), f_("cp0", "datum.both ? datum.p0 : 0"), f_("cp1", "datum.both ? datum.p1 : 0"), f_("cr1", "datum.both ? datum.r1 : 0"),
            f_("at", "datum.both ? datum.p1 * datum.r0 / datum.p0 : 0"), f_("new", "datum.both ? 0 : datum.r1"), f_("gone", "datum.both ? 0 : -datum.r0")]},
        {"name": "s", "source": "r", "transform": [
            {"type": "aggregate", "fields": ["r0", "r1", "cr0", "cp0", "cp1", "cr1", "at", "new", "gone"], "ops": ["sum"] * 9, "as": ["r0", "r1", "cr0", "cp0", "cp1", "cr1", "at", "new", "gone"]},
            f_("f0", "datum.cp0 > 0 ? datum.cr0 / datum.cp0 : 0"), f_("vol", "(datum.cp1 - datum.cp0) * datum.f0"), f_("mix", "datum.at - datum.cp1 * datum.f0"), f_("price", "datum.cr1 - datum.at"),
            f_("steps", '[{k: "Jan–May 2024", v: datum.r0, t: 1}, {k: "New routes", v: datum.new}, {k: "More passengers", v: datum.vol}, {k: "Higher fares", v: datum.price}, '
                        '{k: "Route mix", v: datum.mix}, {k: "Dropped routes", v: datum.gone}, {k: "Jan–May 2025", v: datum.r1, t: 2}]'),
            {"type": "flatten", "fields": ["steps"], "as": ["st"]}, f_("k", "datum.st.k"), f_("v", "datum.st.v / 1e7"), f_("tot", "datum.st.t || 0"),
            f_("d", "datum.tot === 2 ? 0 : datum.v"), {"type": "window", "ops": ["sum", "row_number"], "fields": ["d"], "as": ["run", "i"]},
            f_("a", "datum.tot ? 0 : datum.run - datum.d"), f_("b", "datum.tot ? datum.v : datum.run")]}],
        [{"name": "x", "type": "band", "domain": {"data": "s", "field": "k", "sort": {"field": "i", "op": "min"}}, "range": [0, w], "paddingInner": 0.22},
         {"name": "y", "type": "linear", "domain": {"data": "s", "fields": ["a", "b"]}, "range": [h - 20, 18], "zero": True}],
        [{"type": "rect", "from": {"data": "s"}, "encode": {"update": {
            "x": {"scale": "x", "field": "k"}, "width": {"scale": "x", "band": 1}, "y": {"scale": "y", "field": "a"}, "y2": {"scale": "y", "field": "b"}, "cornerRadius": {"value": 2},
            "fill": {"signal": f'datum.tot ? "{INK}" : datum.v < 0 ? "{RED}" : "{BLUE}"'}}}},
         txt("s", 'scale("x", datum.k) + bandwidth("x") / 2', 'min(scale("y", datum.a), scale("y", datum.b)) - 8',
             'datum.tot ? "₹" + format(datum.v, ".1f") + " Cr" : format(datum.v, "+.1f")', 12, INK, DIN, align="center"),
         txt("s", 'scale("x", datum.k) + bandwidth("x") / 2', h - 7, "datum.k", 10, MUTED, align="center")])


def season_grid(w, h):
    """Load factor by month (columns) and weekday (rows). One row per month and weekday: Month, Order, Weekday, Day, Load factor."""
    return base(w, h, [
        {"name": "dataset"}, {"name": "c", "source": "dataset", "transform": [{"type": "filter", "expr": 'isValid(datum["Load factor"])'}]},
        {"name": "mon", "source": "c", "transform": [{"type": "aggregate", "groupby": ["Month", "Order"]}]},
        {"name": "day", "source": "c", "transform": [{"type": "aggregate", "groupby": ["Weekday", "Day"]}]}],
        [{"name": "x", "type": "band", "domain": {"data": "c", "field": "Order", "sort": True}, "range": [32, w], "padding": 0.06},
         {"name": "y", "type": "band", "domain": {"data": "c", "field": "Day", "sort": True}, "range": [0, h - 16], "padding": 0.08},
         {"name": "c", "type": "linear", "domain": {"data": "c", "field": "Load factor"}, "range": ["#E3ECF5", "#8DB4DC", "#1673C8", "#0B3C6D"], "zero": False}],
        [{"type": "rect", "from": {"data": "c"}, "encode": {
            "update": {"x": {"scale": "x", "field": "Order"}, "width": {"scale": "x", "band": 1}, "y": {"scale": "y", "field": "Day"}, "height": {"scale": "y", "band": 1}, "cornerRadius": {"value": 2},
                       "fill": {"scale": "c", "field": "Load factor"}, "stroke": {"value": None},
                       "tooltip": {"signal": '{"Month": datum["Month"], "Weekday": datum["Weekday"], "Load factor": format(datum["Load factor"], ".1%")}'}},
            "hover": {"stroke": {"value": INK}}}},
         txt("day", 0, 'scale("y", datum.Day) + bandwidth("y") / 2', "slice(datum.Weekday, 0, 3)", 9.5),
         txt("mon", 'scale("x", datum.Order) + bandwidth("x") / 2', h - 5, 'datum.Order % 100 === 1 ? datum.Month : slice(datum.Month, 0, 3)', 9.5, align="center")])


# --------------------------------------------------------------------------------------------------------------- page 3
def rask_plane(w, h):
    """Every month at its seat-km load factor (x) and yield (y). RASK is their product, so equal-RASK lines are curves.
    One row per month: Month, Order, Load factor, Yield, RASK, Target (the 2025 target, the same on every row)."""
    L, R, T, B = 46, w - 48, 12, h - 34
    curve = lambda data, colour, width, dash: {"type": "group", "from": {"facet": {"name": "one", "data": data, "groupby": "r"}}, "marks": [
        {"type": "line", "from": {"data": "one"}, "encode": {"update": {"x": {"scale": "x", "field": "x"}, "y": {"scale": "y", "field": "yy"},
            "defined": {"signal": 'datum.yy >= domain("y")[0] && datum.yy <= domain("y")[1]'}, "stroke": {"value": colour}, "strokeWidth": {"value": width}, "strokeDash": {"value": dash}}}}]}
    name = txt("tag", 'scale("x", datum.lf) + (datum.side ? 10 : -10)', 'scale("y", datum.yi) + (datum.Order === datum.o1 && datum.rask < datum.hi ? 15 : -11)', 'datum["Month"] + "  ₹" + format(datum.rask, ".3f")', 11.5, TXT, weight=600,
               align='datum.side ? "left" : "right"')
    return base(w, h, [
        {"name": "dataset"},
        {"name": "m", "source": "dataset", "transform": [
            {"type": "filter", "expr": 'datum["RASK"] > 0'}, f_("lf", 'datum["Load factor"]'), f_("yi", 'datum["Yield"]'), f_("rask", 'datum["RASK"]'),
            {"type": "collect", "sort": {"field": "Order"}},
            {"type": "joinaggregate", "fields": ["rask", "rask", "Order", "Order", "lf", "lf", "Target"], "ops": ["min", "max", "min", "max", "min", "max", "max"], "as": ["lo", "hi", "o0", "o1", "l0", "l1", "tg"]},
            f_("mid", "(datum.l0 + datum.l1) / 2"), f_("y25", 'datum["Order"] >= 202500')]},
        {"name": "tag", "source": "m", "transform": [{"type": "filter", "expr": "datum.rask === datum.lo || datum.rask === datum.hi || datum.Order === datum.o0 || datum.Order === datum.o1"},
            f_("side", f'datum.lf > datum.mid || scale("x", datum.lf) < {L + 110}')]},
        {"name": "iso", "transform": [{"type": "sequence", "start": 0.04, "stop": 0.4, "step": 0.02, "as": "r"}, f_("k", "sequence(0, 61)"), {"type": "flatten", "fields": ["k"], "as": ["data"]},
                                      f_("x", 'domain("x")[0] + datum.data / 60 * (domain("x")[1] - domain("x")[0])'), f_("yy", "datum.r / datum.x")]},
        {"name": "isolab", "source": "iso", "transform": [{"type": "filter", "expr": 'datum.data === 60 && datum.yy > domain("y")[0] && datum.yy < domain("y")[1]'}]},
        {"name": "goal", "source": "m", "transform": [{"type": "aggregate", "fields": ["tg"], "ops": ["max"], "as": ["r"]}, {"type": "filter", "expr": "datum.r > 0"},
                                                      f_("k", "sequence(0, 61)"), {"type": "flatten", "fields": ["k"], "as": ["data"]},
                                                      f_("x", 'domain("x")[0] + datum.data / 60 * (domain("x")[1] - domain("x")[0])'), f_("yy", "datum.r / datum.x")]},
        {"name": "goallab", "source": "goal", "transform": [{"type": "filter", "expr": 'datum.data === 3 && datum.yy > domain("y")[0] && datum.yy < domain("y")[1]'}]}],
        [{"name": "x", "type": "linear", "domain": {"signal": 'data("m").length ? [data("m")[0].l0 - 0.012, data("m")[0].l1 + 0.012] : [0.5, 0.6]'}, "range": [L, R], "zero": False},
         {"name": "y", "type": "linear", "domain": {"signal": 'data("m").length ? [extent(pluck(data("m"), "yi"))[0] * 0.93, extent(pluck(data("m"), "yi"))[1] * 1.07] : [0.1, 0.4]'}, "range": [B, T], "zero": False}],
        [curve("iso", "#2A5078", 1.2, [1, 0]), txt("isolab", R + 6, 'scale("y", datum.yy)', '"₹" + format(datum.r, ".2f")', 10, TXT_2),
         curve("goal", AMBER, 1.8, [6, 4]),
         {"type": "line", "from": {"data": "m"}, "encode": {"update": {"x": {"scale": "x", "field": "lf"}, "y": {"scale": "y", "field": "yi"}, "stroke": {"value": "#6E8FB3"},
                                                                       "strokeWidth": {"value": 1.2}, "strokeOpacity": {"value": 0.45}}}},
         {"type": "symbol", "from": {"data": "m"}, "encode": {
             "update": {"x": {"scale": "x", "field": "lf"}, "y": {"scale": "y", "field": "yi"}, "size": {"value": 130}, "fill": {"signal": f'datum.y25 ? "{STAR}" : "#6E8FB3"'}, "stroke": {"value": NIGHT}, "strokeWidth": {"value": 1.5},
                        "tooltip": {"signal": '{"Month": datum["Month"], "RASK": "₹" + format(datum.rask, ".3f"), "Seat-km load factor": format(datum.lf, ".1%"), "Yield per passenger-km": "₹" + format(datum.yi, ".3f")}'}},
             "hover": {"fill": {"value": TXT}}}},
         *halo(name), *halo(txt("goallab", 'scale("x", datum.x)', 'scale("y", datum.yy) - 10', '"2025 target ₹" + format(datum.r, ".3f")', 11, AMBER, weight=600)),
         txt(None, (L + R) / 2, h - 6, '"Seat-km load factor: how full the flown distance is"', 10.5, TXT_2, align="center"),
         {"type": "text", "encode": {"enter": {"x": {"value": 10}, "y": {"value": (T + B) / 2}, "angle": {"value": -90}, "text": {"value": "Yield, ₹ per passenger-km"}, "font": {"value": FONT},
                                               "fontSize": {"value": 10.5}, "fill": {"value": TXT_2}, "align": {"value": "center"}, "baseline": {"value": "middle"}}}}],
        axes=[{"orient": "bottom", "scale": "x", "offset": -(h - B), "format": ".0%", "tickCount": 6, "domain": False, "ticks": False, "labelColor": TXT_2, "labelFont": FONT, "labelFontSize": 10},
              {"orient": "left", "scale": "y", "offset": -L, "format": ".2f", "tickCount": 5, "domain": False, "ticks": False, "labelColor": TXT_2, "labelFont": FONT, "labelFontSize": 10}])


def distance_scatter(w, h, slope):
    """RASK against route length, with what the network earns at each length. One row per route: Route, Market, Km, RASK, Revenue, ASK, Flights."""
    L, B = 30, h - 18
    return base(w, h, [
        {"name": "dataset"},
        {"name": "all", "source": "dataset", "transform": [{"type": "filter", "expr": 'datum["ASK"] > 0'}, f_("e", f'datum["ASK"] * pow(datum["Km"], {slope})'),
                                                          {"type": "joinaggregate", "fields": ["Revenue", "e"], "ops": ["sum", "sum"], "as": ["tr", "te"]}, f_("lvl", "datum.tr / datum.te")]},
        {"name": "r", "source": "all", "transform": [{"type": "filter", "expr": 'datum["Flights"] >= 30'}, f_("gap", f'datum["RASK"] / (datum.lvl * pow(datum["Km"], {slope})) - 1'),
                                                    {"type": "collect", "sort": {"field": "Revenue", "order": "descending"}}]},
        {"name": "fit", "source": "all", "transform": [{"type": "aggregate", "fields": ["lvl", "Km", "Km"], "ops": ["max", "min", "max"], "as": ["lvl", "k0", "k1"]}, f_("k", "sequence(0, 41)"),
                                                      {"type": "flatten", "fields": ["k"], "as": ["j"]}, f_("km", "datum.k0 + datum.j / 40 * (datum.k1 - datum.k0)"), f_("y", f"datum.lvl * pow(datum.km, {slope})"),
                                                      {"type": "filter", "expr": 'datum.y <= domain("y")[1]'}]}],
        [{"name": "x", "type": "linear", "domain": {"data": "all", "field": "Km"}, "range": [L + 6, w - 18], "zero": True, "nice": True},
         {"name": "y", "type": "linear", "domain": {"data": "r", "field": "RASK"}, "range": [B, 22], "zero": True, "nice": True},
         {"name": "s", "type": "sqrt", "domain": {"data": "r", "field": "Revenue"}, "range": [0, 230], "zero": True}],
        [{"type": "symbol", "from": {"data": "r"}, "encode": {
            "update": {"x": {"scale": "x", "field": "Km"}, "y": {"scale": "y", "field": "RASK"}, "size": {"scale": "s", "field": "Revenue"}, "fillOpacity": {"value": 0.55}, "stroke": {"value": "#FFFFFF"}, "strokeWidth": {"value": 0.8},
                       "fill": {"signal": f'datum["Market"] === "International" ? "{RED}" : "{BLUE}"'},
                       "tooltip": {"signal": '{"Route": datum["Route"], "Length": format(datum["Km"], ",.0f") + " km", "RASK": "₹" + format(datum["RASK"], ".3f"), "Against its length": format(datum.gap, "+.0%"), "Flights": format(datum["Flights"], ",")}'}},
            "hover": {"fillOpacity": {"value": 1}}}},
         {"type": "line", "from": {"data": "fit"}, "encode": {"update": {"x": {"scale": "x", "field": "km"}, "y": {"scale": "y", "field": "y"}, "stroke": {"value": INK}, "strokeWidth": {"value": 1.8}}}},
         txt(None, w - 8, 8, '"●  International"', 10, RED, align="right"), txt(None, w - 92, 8, '"●  Domestic"', 10, BLUE, align="right"),
         txt(None, w - 162, 8, '"Line: average RASK at that length"', 10, INK, align="right")],
        axes=[{"orient": "bottom", "scale": "x", "offset": -(h - B), "format": ",d", "tickCount": 6, "domainColor": LINE, "ticks": False, "labelColor": MUTED, "labelFont": FONT, "labelFontSize": 9.5},
              {"orient": "left", "scale": "y", "offset": -L, "format": ".2f", "tickCount": 3, "domain": False, "ticks": False, "grid": True, "gridColor": "#EDF1F6", "gridWidth": 1, "labelColor": MUTED, "labelFont": FONT, "labelFontSize": 9.5, "tickBand": "center", "zindex": 0}])


def market_pair(w, h):
    """Domestic and international side by side. One row per market: Market, Load factor, Km, RASK, Yield."""
    cols = [("load", "Load factor", 'format(datum.lf, ".1%")'), ("km", "Average length", 'format(datum.akm, ",.0f") + " km"'), ("rask", "RASK", '"₹" + format(datum.rask, ".3f")'),
            ("yield", "Yield per passenger-km", '"₹" + format(datum.yi, ".3f")')]
    xs = [w * f for f in (0.40, 0.58, 0.72, 1.0)]
    row = 'scale("y", datum.Market) + bandwidth("y") / 2'
    return base(w, h, [
        {"name": "dataset"},
        {"name": "g", "source": "dataset", "transform": [
            {"type": "filter", "expr": 'datum["RASK"] > 0'}, f_("lf", 'datum["Load factor"]'), f_("akm", 'datum["Km"]'), f_("rask", 'datum["RASK"]'), f_("yi", 'datum["Yield"]')]}],
        [{"name": "y", "type": "band", "domain": {"data": "g", "field": "Market", "sort": True}, "range": [20, h], "padding": 0.12}],
        [{"type": "rect", "from": {"data": "g"}, "encode": {"update": {"x": {"value": 0}, "x2": {"value": w}, "y": {"scale": "y", "field": "Market"}, "height": {"scale": "y", "band": 1}, "fill": {"value": "#F3F6FA"}, "cornerRadius": {"value": 5}}}},
         {"type": "rect", "from": {"data": "g"}, "encode": {"update": {"x": {"value": 0}, "width": {"value": 4}, "y": {"scale": "y", "field": "Market"}, "height": {"scale": "y", "band": 1}, "cornerRadius": {"value": 2},
                                                                       "fill": {"signal": f'datum.Market === "International" ? "{RED}" : "{BLUE}"'}}}},
         txt("g", 14, row, "datum.Market", 13, INK, weight=600),
         *[txt(None, x - 10, 8, f'"{lab}"', 10, align="right") for (_, lab, _s), x in zip(cols, xs)],
         *[txt("g", x - 10, row, s, 17, INK, DIN, align="right") for (_, _l, s), x in zip(cols, xs)]])


# --------------------------------------------------------------------------------------------------------------- page 4
def evidence(w, h, rows):
    """Each question with its estimate and 95% interval on its own scale. rows (from docs/ds/results.json): q, est, lo, hi, unit, verdict, tone, act."""
    n, top = len(rows), 26
    rh = (h - top) / n
    x0, x1 = w * 0.385, w * 0.665
    vals = []
    for i, r in enumerate(rows):
        m = max(abs(r["lo"]), abs(r["hi"])) * 1.08
        sx = lambda v: x0 + (v + m) / (2 * m) * (x1 - x0)
        vals.append({**r, "y": top + rh * (i + 0.5), "a": sx(r["lo"]), "b": sx(r["hi"]), "c": sx(r["est"]), "t": None if r.get("ref") is None else sx(r["ref"])})
    tone = f'datum.tone === "act" ? "{STAR}" : datum.tone === "risk" ? "{REVIEW}" : "#8FA9C6"'
    zero = (x0 + x1) / 2
    return base(w, h, [{"name": "dataset"}, {"name": "e", "values": vals}], [], [
        {"type": "rule", "from": {"data": "e"}, "encode": {"enter": {"x": {"value": 0}, "x2": {"value": w}, "y": {"signal": f"datum.y + {rh / 2}"}, "stroke": {"value": GRID_D}}}},
        {"type": "rule", "encode": {"enter": {"x": {"value": zero}, "y": {"value": top - 4}, "y2": {"value": h}, "stroke": {"value": "#4A6A8E"}, "strokeDash": {"value": [3, 4]}}}},
        *[txt(None, x, 8, f'"{s}"', 10.5, TXT_2, align=a) for x, s, a in ((0, "Question", "left"), (zero, "no effect", "center"), (w * 0.695, "Estimate (95% range)", "left"), (w * 0.86, "So what", "left"))],
        txt("e", 0, "datum.y", "datum.q", 13.5, TXT),
        {"type": "rule", "from": {"data": "e"}, "encode": {"enter": {"x": {"field": "a"}, "x2": {"field": "b"}, "y": {"field": "y"}, "stroke": {"signal": tone}, "strokeWidth": {"value": 7}, "strokeOpacity": {"value": 0.45}, "strokeCap": {"value": "round"}}}},
        {"type": "symbol", "from": {"data": "e"}, "encode": {"enter": {"x": {"field": "c"}, "y": {"field": "y"}, "size": {"value": 170}, "fill": {"signal": tone}, "stroke": {"value": NIGHT}, "strokeWidth": {"value": 1.5}}}},
        {"type": "rule", "from": {"data": "e"}, "encode": {"enter": {"x": {"signal": "isValid(datum.t) ? datum.t : -10"}, "y": {"signal": "datum.y - 11"}, "y2": {"signal": "datum.y + 11"}, "stroke": {"value": AMBER}, "strokeWidth": {"value": 2}}}},
        txt("e", "isValid(datum.t) ? datum.t : -200", "datum.y - 18", '"target"', 9.5, AMBER, align="center"),
        txt("e", w * 0.695, "datum.y - 8", "datum.big", 17, tone, DIN), txt("e", w * 0.695, "datum.y + 10", "datum.range", 10, TXT_2),
        txt("e", w * 0.86, "datum.y - 8", "datum.verdict", 12.5, tone, weight=600), txt("e", w * 0.86, "datum.y + 10", "datum.act", 10.5, TXT_2)])


def before_after(w, h, rows):
    """How the city-code correction was checked. rows: label, a, b (shares 0-1), as recorded and corrected."""
    x0, x1 = 215, w - 30
    vals = [{**r, "i": i} for i, r in enumerate(rows)]
    y = lambda: f"30 + datum.i * {(h - 30) / len(rows)} + {(h - 30) / len(rows) / 2 - 6}"
    x = lambda f: f"{x0} + datum.{f} * {x1 - x0}"
    dot = lambda f, c: {"type": "symbol", "from": {"data": "e"}, "encode": {"enter": {"x": {"signal": x(f)}, "y": {"signal": y()}, "size": {"value": 130}, "fill": {"value": c}}}}
    return base(w, h, [{"name": "dataset"}, {"name": "e", "values": vals}], [], [
        txt(None, x0, 8, '"●  as recorded"', 10.5, "#8494A7"), txt(None, x0 + 96, 8, '"●  corrected"', 10.5, BLUE),
        {"type": "rule", "from": {"data": "e"}, "encode": {"enter": {"x": {"signal": x("a")}, "x2": {"signal": x("b")}, "y": {"signal": y()}, "stroke": {"value": "#BFD3E8"}, "strokeWidth": {"value": 5}}}},
        txt("e", 0, y(), "datum.label", 11.5, INK), dot("a", "#8494A7"), dot("b", BLUE),
        txt("e", x("a"), y() + " - 14", 'format(datum.a, ".0%")', 11, MUTED, align="center"),
        txt("e", x("b"), y() + " - 14", 'format(datum.b, ".1%")', 12, BLUE, DIN, align="center")])


def limits(w, h, rows):
    """Three plain limits of the data: big figure and what it means."""
    vals = [{**r, "x": i * w / len(rows)} for i, r in enumerate(rows)]
    return base(w, h, [{"name": "dataset"}, {"name": "e", "values": vals}], [], [
        {"type": "rect", "from": {"data": "e"}, "encode": {"enter": {"x": {"field": "x"}, "y": {"value": 2}, "width": {"value": 3}, "height": {"value": h - 8}, "fill": {"value": AMBER}, "cornerRadius": {"value": 2}}}},
        txt("e", "datum.x + 14", 18, "datum.big", 23, INK, DIN),
        {"type": "text", "from": {"data": "e"}, "encode": {"enter": {"x": {"signal": "datum.x + 14"}, "y": {"value": 46}, "text": {"field": "lines"}, "font": {"value": FONT}, "fontSize": {"value": 11}, "lineHeight": {"value": 15}, "fill": {"value": MUTED}}}}])


# --------------------------------------------------------------------------------------------------------------- page 5
def fan(w, h):
    """Monthly actuals, then the forecast with its 80% range. One row per month: Month, Date, Actual, Median, Low, High."""
    L, R, T, B = 34, w - 16, 24, h - 26
    return base(w, h, [
        {"name": "dataset"},
        {"name": "m", "source": "dataset", "transform": [f_("t", 'time(datum["Date"])'), {"type": "collect", "sort": {"field": "t"}}, f_("a", 'datum["Actual"]'), f_("ta", "isValid(datum.a) ? datum.t : null"),
            {"type": "joinaggregate", "fields": ["ta"], "ops": ["max"], "as": ["now"]}, f_("p", 'isValid(datum.a) ? (datum.t === datum.now ? datum.a : null) : datum["Median"]'),
            f_("lo", 'isValid(datum.a) ? datum.p : datum["Low"]'), f_("hi", 'isValid(datum.a) ? datum.p : datum["High"]')]},
        {"name": "act", "source": "m", "transform": [{"type": "filter", "expr": "isValid(datum.a)"}, {"type": "joinaggregate", "fields": ["t"], "ops": ["max"], "as": ["end"]}]},
        {"name": "fc", "source": "m", "transform": [{"type": "filter", "expr": "isValid(datum.p)"}, {"type": "joinaggregate", "fields": ["t", "t"], "ops": ["min", "max"], "as": ["t0", "t1"]}]},
        {"name": "join", "source": "act", "transform": [{"type": "filter", "expr": "datum.t === datum.end"}]},
        {"name": "ends", "source": "fc", "transform": [{"type": "filter", "expr": "datum.t === datum.t1"}]}],
        [{"name": "x", "type": "time", "domain": {"data": "m", "field": "t"}, "range": [L + 10, R - 52]},
         {"name": "y", "type": "linear", "domain": {"data": "m", "fields": ["a", "High"]}, "range": [B - 4, T], "zero": True, "nice": True}],
        [{"type": "area", "from": {"data": "fc"}, "encode": {"update": {"x": {"scale": "x", "field": "t"}, "y": {"scale": "y", "field": "lo"}, "y2": {"scale": "y", "field": "hi"}, "fill": {"value": STAR}, "fillOpacity": {"value": 0.24}}}},
         {"type": "line", "from": {"data": "act"}, "encode": {"update": {"x": {"scale": "x", "field": "t"}, "y": {"scale": "y", "field": "a"}, "stroke": {"value": TXT}, "strokeWidth": {"value": 3}, "strokeJoin": {"value": "round"}}}},
         {"type": "line", "from": {"data": "fc"}, "encode": {"update": {"x": {"scale": "x", "field": "t"}, "y": {"scale": "y", "field": "p"}, "stroke": {"value": STAR}, "strokeWidth": {"value": 3}, "strokeDash": {"value": [7, 4]}}}},
         {"type": "rule", "from": {"data": "join"}, "encode": {"update": {"x": {"scale": "x", "field": "t"}, "y": {"value": T - 6}, "y2": {"value": B}, "stroke": {"value": AMBER}, "strokeWidth": {"value": 1.2}}}},
         txt("join", 'scale("x", datum.t) - 8', T - 2, '"Flown"', 11.5, TXT, weight=600, align="right"), txt("join", 'scale("x", datum.t) + 8', T - 2, '"Forecast, with its 80% range"', 11.5, STAR, weight=600),
         *[txt("ends", R - 44, f'scale("y", datum["{f}"]) + {dy}', f'format(datum["{f}"], datum["{f}"] > 50 ? ",.0f" : ".1f")', s, c, DIN) for f, s, c, dy in (("High", 11, TXT_2, -6), ("Median", 16, STAR, 0), ("Low", 11, TXT_2, 7))],
         {"type": "symbol", "from": {"data": "m"}, "encode": {
             "update": {"x": {"scale": "x", "field": "t"}, "y": {"signal": 'scale("y", isValid(datum.a) ? datum.a : datum.p)'}, "size": {"value": 170}, "fill": {"value": AMBER}, "fillOpacity": {"value": 0},
                        "tooltip": {"signal": 'isValid(datum.a) ? {"Month": datum["Month"], "Flown": format(datum.a, ",.2f")} : {"Month": datum["Month"], "Median": format(datum.p, ",.2f"), "80% range": format(datum["Low"], ",.2f") + " to " + format(datum["High"], ",.2f")}'}},
             "hover": {"fillOpacity": {"value": 1}}}}],
        axes=[{"orient": "bottom", "scale": "x", "offset": -(h - B), "format": "%b %y", "tickCount": 8, "domain": False, "ticks": False, "labelColor": TXT_2, "labelFont": FONT, "labelFontSize": 10.5},
              {"orient": "left", "scale": "y", "offset": -L, "tickCount": 4, "domain": False, "ticks": False, "grid": True, "gridColor": GRID_D, "labelBaseline": "bottom", "labelOffset": -2, "labelColor": TXT_2, "labelFont": FONT, "labelFontSize": 10.5}])


def lever_list(w, h, names):
    """Revenue levers, largest first. One row per lever: Lever, Uplift (₹ Cr a year), Confidence. names: first word of the lever -> (title, what it does)."""
    row = lambda dy: f'scale("y", datum.i) + {dy}'
    return base(w, h, [
        {"name": "dataset"}, {"name": "n", "values": [{"k": k, "t": a, "d": b} for k, (a, b) in names.items()]},
        {"name": "l", "source": "dataset", "transform": [f_("k", 'split(datum["Lever"], " ")[0]'), {"type": "lookup", "from": "n", "key": "k", "fields": ["k"], "as": ["m"]},
            {"type": "window", "sort": {"field": "Uplift", "order": "descending"}, "ops": ["row_number"], "as": ["i"]}]}],
        [{"name": "y", "type": "band", "domain": {"data": "l", "field": "i", "sort": True}, "range": [0, h]},
         {"name": "x", "type": "linear", "domain": {"data": "l", "field": "Uplift"}, "range": [0, w - 4], "zero": True}],
        [txt("l", 0, row(12), 'datum.m ? datum.m.t : datum["Lever"]', 13, INK, weight=600),
         txt("l", w, row(12), '"+₹" + format(datum["Uplift"], ".2f") + " Cr"', 17, BLUE, DIN, align="right"),
         {"type": "rect", "from": {"data": "l"}, "encode": {"update": {"x": {"value": 0}, "x2": {"value": w}, "y": {"signal": row(26)}, "height": {"value": 9}, "fill": {"value": "#EAF0F6"}, "cornerRadius": {"value": 4}}}},
         {"type": "rect", "from": {"data": "l"}, "encode": {"update": {"x": {"value": 0}, "width": {"scale": "x", "field": "Uplift"}, "y": {"signal": row(26)}, "height": {"value": 9}, "cornerRadius": {"value": 4},
                                                                       "fill": {"signal": f'datum["Confidence"] === "Medium" ? "{BLUE}" : "#8DB4DC"'}}}},
         txt("l", 0, row(47), 'datum.m ? datum.m.d : ""', 11), txt("l", w, row(47), 'lower(datum["Confidence"]) + " confidence"', 11, align="right")])


def outlook(w, h):
    """The year in four figures. One row of text measures: Revenue, Revenue note, Range, Passengers, Passengers note, Error, Error note."""
    cols = [("2025 revenue", "Revenue", "Revenue note"), ("80% range", "Range", None), ("2025 passengers", "Passengers", "Passengers note"), ("Backtest error, Mar–May", "Error", "Error note")]
    xs = [0, w * 0.27, w * 0.56, w * 0.77]
    m = []
    for x, (lab, big, note) in zip(xs, cols):
        m += [txt(None, x, 8, f'"{lab}"', 11), txt("dataset", x, 38, f'datum["{big}"]', 22 if big != "Range" else 16, INK, DIN)]
        if note: m.append(txt("dataset", x, 64, f'datum["{note}"]', 10.5, BLUE if big != "Error" else MUTED))
    return base(w, h, [{"name": "dataset"}], [], m)


def test_plan(w, h, rows):
    """Weeks each test needs. rows (from recommendation_tests.csv): t, weeks, goal."""
    x0, rh = 176, (h - 14) / len(rows)
    vals = [{**r, "i": i} for i, r in enumerate(rows)]
    k = (w - x0 - 190) / 17
    y = f"datum.i * {rh} + {rh / 2}"
    return base(w, h, [{"name": "dataset"}, {"name": "e", "values": vals}], [], [
        txt("e", 0, y, "datum.t", 11.5, INK),
        {"type": "rect", "from": {"data": "e"}, "encode": {"enter": {"x": {"value": x0}, "width": {"signal": f"datum.weeks * {k}"}, "y": {"signal": f"{y} - 7"}, "height": {"value": 14}, "fill": {"value": BLUE}, "cornerRadius": {"value": 4}}}},
        txt("e", f"{x0} + datum.weeks * {k} + 8", y, 'datum.weeks + " weeks"', 11.5, INK, DIN), txt("e", w, y, "datum.goal", 10.5, align="right"),
        txt(None, 0, h - 7, '"Departures alternate between test and control; the capacity pilot pairs whole routes."', 9.5)])


# --------------------------------------------------------------------------------------------------------------- fixed rows from the notebooks
def notebook_rows():
    """Rows for the visuals that show notebook results (all flights, no slicer): evidence, before_after, limits, lever names, test plan."""
    import csv
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    d = json.loads((root / "docs/ds/results.json").read_text(encoding="utf-8"))
    p = lambda v, n=0: f"{v * 100:+.{n}f}%"
    s = lambda v, n=1: f"{v:+.{n}f} pp"
    q2, q3, q4, q6 = d["q2"], d["q3"], d["q4"], d["q6"]
    rng = lambda a, b, f: f"{f(a)} to {f(b)}"
    ev = [
        {"q": "Did revenue per seat-km really rise in 2025?", "est": q6["change"], "lo": q6["change_ci"][0], "hi": q6["change_ci"][1], "ref": 0.05, "big": p(q6["change"], 1),
         "range": rng(*q6["change_ci"], lambda v: p(v, 1)), "verdict": "Yes, above target", "act": "protect the yield", "tone": "act"},
        {"q": "Do higher fares empty the seats?", "est": q3["pp_per_10pct"], "lo": q3["pp_per_10pct_ci"][0], "hi": q3["pp_per_10pct_ci"][1], "big": s(q3["pp_per_10pct"], 2) + " per +10% fare",
         "range": rng(*q3["pp_per_10pct_ci"], lambda v: s(v, 2)), "verdict": "Not measurably", "act": "test +5% on full routes", "tone": "act"},
        {"q": "Are international flights emptier?", "est": q4["lf_gap_pp"], "lo": q4["lf_gap_ci"][0], "hi": q4["lf_gap_ci"][1], "big": s(q4["lf_gap_pp"]),
         "range": rng(*q4["lf_gap_ci"], s), "verdict": "Yes, clearly", "act": "fill seats before price", "tone": "risk"},
        {"q": "Do they earn less than equally long routes?", "est": q4["rask_gap_adj"], "lo": q4["rask_gap_ci"][0], "hi": q4["rask_gap_ci"][1], "big": p(q4["rask_gap_adj"]),
         "range": rng(*q4["rask_gap_ci"], p), "verdict": "Unknown", "act": f"only {q4['intl_routes']} routes", "tone": "open"},
        {"q": "Do route labels hold for the next half-year?", "est": q2["kappa"], "lo": q2["kappa_ci"][0], "hi": q2["kappa_ci"][1], "big": f"kappa {q2['kappa']:.2f}",
         "range": f"{q2['kappa_ci'][0]:.2f} to {q2['kappa_ci'][1]:.2f}, 1 = always", "verdict": "Only partly", "act": "pilot, then cut", "tone": "open"}]
    ba = json.loads((root / "analysis/output/city_check.json").read_text(encoding="utf-8"))
    checks = [{"label": "Distance fits the city pair", "a": ba["fit"][0], "b": ba["fit"][1]}, {"label": "Route also flies back", "a": ba["return"][0], "b": ba["return"][1]}]
    lim = [{"big": f"{d['diagnostics']['max_load_factor']:.1%}", "lines": ["is the fullest flight:", "passengers look scaled,", "so compare, don't quote"]},
           {"big": f"₹{d['diagnostics']['avg_fare']:.0f}", "lines": ["average fare: rupee sizes", "are illustrative too"]},
           {"big": "17 months", "lines": ["one summer only: the", "Jul–Oct dip needs a", "second year to confirm"]}]
    lev = {r["lever"].split(" ")[0]: r for r in csv.DictReader(open(root / "analysis/output/pbi_levers.csv", encoding="utf-8"))}
    n = {k: r["basis"].split(" ")[0] for k, r in lev.items()}
    names = {"Re-deploy": ("Move capacity off weak routes", f"{n['Re-deploy']} weakest routes, valued at network RASK"), "5%": ("Raise fares 5%", f"{n['5%']} full routes with low RASK"),
             "International": ("Fill international seats", "halfway to the domestic load factor"), "Fill": ("Fill seats on strong routes", f"{n['Fill']} routes up to the network load factor")}
    t = {r["rec"].split(" ")[0]: r for r in csv.DictReader(open(root / "analysis/output/recommendation_tests.csv", encoding="utf-8"))}
    goal = lambda k, what: f"{t[k]['mde'].split(' (')[0]} {what}"
    plan = [{"t": "Raise fares 5%", "weeks": int(t["T1"]["weeks"]), "goal": goal("T1", "revenue a seat")}, {"t": "Promotion −10%", "weeks": int(t["T2"]["weeks"]), "goal": goal("T2", "load factor")},
            {"t": "International push", "weeks": int(t["T4"]["weeks"]), "goal": goal("T4", "load factor")}, {"t": "Capacity pilot", "weeks": int(t["T3"]["weeks"]), "goal": goal("T3", "RASK")}]
    return {"evidence": ev, "checks": checks, "limits": lim, "names": names, "plan": plan}
