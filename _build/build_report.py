"""Builds the AirlineDataAnalysis-PBI report pages (PBIR JSON) in the Runway aviation theme (_build/airline_theme.py).
Run: python _build/build_report.py   (then "Apply external changes" in Power BI Desktop)

v2 (Nov 2026, after the dashboard scorecard review): action titles, ₹ Cr / M units everywhere, change lines (▲▼) on every
KPI card, no dual-axis charts (index chart instead), route tooltip + drillthrough pages, footer with source/refresh/caveat,
page navigator, alt text on every visual."""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pbir_kit as k
import airline_theme
import premium_pages as pp
import premium_phone as ph
import premium_vega as pv
from premium_measures import STAGE_B
airline_theme.apply(k)   # 'Runway' aviation theme; must run before the names below are imported
from pbir_kit import (L, C, col, mea, qref, cat_filter, series_color_by_value, series_color_by_measure, Page, NO_CHROME,
                      NAVY, TEAL, AMBER, CORAL, SLATE, GREEN, INK, MUTED, WHITE, LINE, W, H, M, G)

ROOT = Path(__file__).resolve().parents[1]
k.init(ROOT / "AirlineDataAnalysis-PBI.Report")
OUT = ROOT / "analysis" / "output"
facts = json.loads((OUT / "report_facts.json").read_text(encoding="utf-8")) if (OUT / "report_facts.json").exists() else {}
fx = lambda key, default="…": facts.get(key, default).replace("Rs ", "₹")
# sized levers from notebook 04, keyed by the first word of their name: yearly uplift and number of routes
_lev = {r["lever"].split(" ")[0]: r for r in csv.DictReader(open(OUT / "pbi_levers.csv", encoding="utf-8"))}
LV, NR = {k_: float(r["uplift"]) for k_, r in _lev.items()}, {k_: r["basis"].split(" ")[0] for k_, r in _lev.items()}

RED, GREY = airline_theme.CORAL, "#A7B4C4"
ROUTE, MARKET, REGION = col("Flights", "Route"), col("Flights", "Market"), col("Origin Airport", "Region")
YEAR, YM, MONTH, WEEKDAY = col("Date", "Year"), col("Date", "Year Month"), col("Date", "Month"), col("Date", "Weekday")
NO_AXIS_TITLES = {"categoryAxis": [{"properties": {"showAxisTitle": L(False)}}],
                  "valueAxis": [{"properties": {"showAxisTitle": L(False), "gridlineShow": L(True)}}]}
LABELS = {"labels": [{"properties": {"show": L(True), "fontSize": L(9)}}]}
LEGEND_TOP = {"legend": [{"properties": {"show": L(True), "position": L("Top")}}]}
NO_LEGEND = {"legend": [{"properties": {"show": L(False)}}]}
Y2025 = [cat_filter("year_2025", "Date", "Year", ["2025L"])]
YEAR_COLORS = [{"properties": {"fill": C(GREY)}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": YEAR,
                                                                                                   "Right": {"Literal": {"Value": "2024L"}}}}}]}},
               {"properties": {"fill": C(TEAL)}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": YEAR,
                                                                                                  "Right": {"Literal": {"Value": "2025L"}}}}}]}}]
COMPACT = {"values": [{"properties": {"fontSize": L(9)}}], "rowHeaders": [{"properties": {"fontSize": L(9)}}],
           "columnHeaders": [{"properties": {"fontSize": L(9)}}], "total": [{"properties": {"fontSize": L(9)}}]}
ALL_POINTS = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}   # conditional formatting applies to every data point
FOOTER = mea("Footer Text")
TIP = "route_tip"

# vertical grid: header 0-72 | cards 80-176 | row 2 | row 3 | footer H-26
row2_y = 178
row3_end = H - 38
row2_h = 240
row3_y = row2_y + row2_h + G
row3_h = row3_end - row3_y
D = lambda m: mea(f"Δ {m}")
DC = lambda m: mea(f"Δ {m} Color")


def top_n_filter(name, t, c, measure, n, descending=True):
    """Visual-level Top N filter on column t[c] by a _Measures measure."""
    sub = {"Version": 2, "From": [{"Name": "f", "Entity": t, "Type": 0}, {"Name": "m", "Entity": "_Measures", "Type": 0}],
           "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": c}, "Name": "field"}],
           "OrderBy": [{"Direction": 2 if descending else 1,
                        "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": measure}}}],
           "Top": n}
    return {"name": name, "field": col(t, c), "type": "TopN", "howCreated": "User",
            "filter": {"Version": 2,
                       "From": [{"Name": "subquery", "Expression": {"Subquery": {"Query": sub}}, "Type": 2},
                                {"Name": "f", "Entity": t, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": c}}],
                                                       "Table": {"SourceRef": {"Source": "subquery"}}}}}]}}


def line_styles(*fields_widths):
    return [{"properties": {"strokeWidth": L(w_), "showMarker": L(mk)}, "selector": {"metadata": qref(f)}} for f, w_, mk in fields_widths]


pages = []
# =====================================================================
# PAGE 1 - Network and route performance  (brief Q1)
# =====================================================================
RX = 92                                    # content starts right of the navigation rail
RAIL_LINKS = [(pg, label) for pg, label, _ in airline_theme.RAIL]


def premium_frame(pg, title_measure, title, subtitle, subtitle_measure=None):
    """Page frame of the premium pages: navigation rail, dynamic headline on the light page, one muted context line, source line."""
    pg.rail(f"rail_{pg.name}.svg", RAIL_LINKS, airline_theme.RAIL_Y, airline_theme.RAIL_STEP, h=56)
    text = lambda name, x, y, w_, h_, field, size, colour, face, alt: pg.add(
        name, "cardVisual", x, y, w_, h_, roles={"Data": [(field, "Text")]}, alt=alt,
        objects={**k.PLAIN_CARD, "label": [{"properties": {"show": L(False)}, "selector": {"id": "default"}}],
                 "value": [{"properties": {"fontSize": L(size), "fontColor": C(colour), "fontFamily": L(face)}, "selector": {"id": "default"}}]},
        container={**NO_CHROME, "padding": [{"properties": {"top": L(0), "bottom": L(0), "left": L(0), "right": L(0)}}]})
    text("hdr_title", RX - 15, 8, 868, 34, title_measure, 17, INK, k.FONT_BOLD, f"Page headline: {title}")
    if subtitle_measure:
        text("hdr_sub", RX - 15, 38, 868, 26, subtitle_measure, 9, MUTED, k.FONT, subtitle)
    else: pg.add("hdr_sub", "textbox", RX - 4, 38, 868, 26, alt=subtitle,
           objects={"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": subtitle, "textStyle": {"fontSize": "9pt", "color": MUTED}}]}]}}]},
           container={**NO_CHROME, "padding": [{"properties": {"top": L(2), "bottom": L(0), "left": L(4), "right": L(0)}}]})
    text("ftr_text", RX - 15, 692, 900, 22, FOOTER, 8, MUTED, k.FONT, "Report footer: data source, refresh date and caveat")


p = Page("network", "1 Network")
premium_frame(p, mea("Title Network"), "busiest departure city, its revenue share and the routes that trail the network",
              "Flights, routes, airports and period in the selection", mea("Subtitle Network"))
p.slicer("slc_market", MARKET, "Market", 976, 140)
p.slicer("slc_year", YEAR, "Year", 1124, 140)
REV_CR, POS = (mea("Revenue ₹ Cr"), "Revenue ₹ Cr"), (mea("Route Quadrant"), "Position")
p.deneb("map_routes", RX, 72, 776, 424, pv.route_map(736, 350), [(ROUTE, "Route"), (mea("Flights"), "Flights"), REV_CR, (mea("Load Factor %"), "Load factor"), (mea("RASK"), "RASK"), POS,
         (mea("RASK vs Same Distance %"), "Distance gap")],
        title="Every route, as wide as the revenue it earns", dark=pv.NIGHT,
        subtitle="Hover an airport to see only its routes · click a group to isolate it, double-click to reset",
        alt="Map of every route in the selection. Line width is revenue; blue routes beat the network on load factor and RASK, orange routes trail on both.")
for i, (nm, label, value, fmt, kw) in enumerate([
        ("Revenue", "Revenue, ₹ Cr a month", mea("Revenue ₹ Cr"), ".1f", {}),
        ("Load Factor", "Load factor", mea("Load Factor %"), ".1f", {"scale": 100, "suffix": "%"}),
        ("RASK", "RASK, ₹ per seat-km", mea("RASK"), ".3f", {})]):
    p.deneb(f"kpi_{i + 1}", 880, 72 + round(i * 143.5), 384, 137, pv.kpi_trend(label, fmt, 344, 106, **kw),
            [(YM, "Month"), (col("Date", "Year Month Key"), "Order"), (value, "Value"), (mea(f"Trend Headline {nm}"), "Headline"),
             (mea(f"Trend Change {nm}"), "Change")], alt=f"{label}: total for the selection and monthly trend with its low and peak marked")
p.deneb("mix_action", RX, 508, 610, 174, pv.action_ribbon(570, 96), [(ROUTE, "Route"), REV_CR, POS],
        title=mea("Title Action Mix"), subtitle="Share of revenue by what each route group needs",
        alt="Revenue share by route group: star, raise yield, fill seats and review routes")
p.deneb("ladder_review", 714, 508, 550, 174, pv.review_ladder(508, 114),
        [(ROUTE, "Route"), REV_CR, POS, (mea("LF vs Network (pp)"), "Load gap"), (mea("RASK vs Network %"), "RASK gap"),
         (mea("RASK vs Same Distance %"), "Distance gap")],
        title="Biggest review routes, also judged against routes of the same length", alt="Six biggest review routes with revenue, load factor gap, RASK gap and RASK gap at the same distance")
pages.append(p)

N = pp.notebook_rows()                      # rows of the visuals that show notebook results (all flights)
ORDER = (col("Date", "Year Month Key"), "Order")


def tiles(pg, rows):
    """Three KPI trend tiles right of the hero. rows: headline name, label, value, d3 format, options, change measure."""
    for i, (nm, label, value, fmt, kw, chg) in enumerate(rows):
        pg.deneb(f"kpi_{i + 1}", 880, 72 + round(i * 143.5), 384, 137, pv.kpi_trend(label, fmt, 344, 106, **kw),
                 [(YM, "Month"), ORDER, (value, "Value"), (mea(f"Trend Headline {nm}"), "Headline"), (mea(f"Trend Change {chg or nm}"), "Change")],
                 alt=f"{label}: total for the selection and monthly trend with its low and peak marked")


def default_slicer(pg, name, t, c, label, x, w, value):
    flt = {"Version": 2, "From": [{"Name": "s", "Entity": t, "Type": 0}],
           "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": c}}],
                                           "Values": [[{"Literal": {"Value": f"'{value}'"}}]]}}}]}
    pg.add(name, "slicer", x, 8, w, 56, roles={"Values": [col(t, c)]}, alt=f"{label} filter",
           objects={"data": [{"properties": {"mode": L("Dropdown")}}],
                    "selection": [{"properties": {"singleSelect": L(True), "strictSingleSelect": L(True)}}],
                    "general": [{"properties": {"filter": {"filter": flt}}}],
                    "header": [{"properties": {"show": L(True), "text": L(label), "fontColor": C(MUTED), "textSize": L(9)}}],
                    "items": [{"properties": {"fontColor": C(INK), "textSize": L(10)}}]},
           container={"background": [{"properties": {"show": L(True), "color": C(WHITE), "transparency": L(0)}}],
                      "border": [{"properties": {"show": L(True), "color": C(LINE), "radius": L(6)}}],
                      "padding": [{"properties": {"top": L(2), "bottom": L(2), "left": L(8), "right": L(8)}}]})


# =====================================================================
# PAGE 2 - Demand trends  (brief Q2)
# =====================================================================
p = Page("trends", "2 Demand")
premium_frame(p, mea("Headline Demand"), "revenue growth against passenger growth, Jan to May 2025 vs 2024",
              "Load factor = passengers / seats  ·  Fares are averages per passenger  ·  Growth compares January to May of both years")
p.slicer("slc_market", MARKET, "Market", 1124, 140)
p.deneb("hero_gap", RX, 72, 776, 424, pp.demand_gap(736, 350), [(YM, "Month"), ORDER, (mea("Revenue"), "Revenue"), (mea("Passengers"), "Passengers")],
        title="Revenue against passengers, month by month", dark=pv.NIGHT, subtitle="Both as an index, 2024 average = 100 · the shaded gap is what fares added or took away",
        alt="Revenue and passengers as an index by month with the gap shaded and the November 2024 fare step marked")
tiles(p, [("Passengers", "Passengers, thousands a month", mea("Passengers (K)"), ".0f", {}, None),
          ("Avg Fare", "Average fare, ₹", mea("Avg Fare"), ",.0f", {}, None),
          ("Flights", "Flights a month", mea("Flights"), ",.0f", {}, None)])
p.deneb("bridge", RX, 508, 610, 174, pp.bridge(570, 114), [(ROUTE, "Route"), (mea("Revenue Jan-May 2024"), "R0"), (mea("Passengers Jan-May 2024"), "P0"),
                                                           (mea("Revenue Jan-May 2025"), "R1"), (mea("Passengers Jan-May 2025"), "P1")],
        title="Where the extra revenue came from, ₹ Cr", alt="Revenue bridge from Jan to May 2024 to Jan to May 2025: new routes, passengers, fares, route mix and dropped routes")
p.deneb("season", 714, 508, 550, 174, pp.season_grid(508, 114), [(YM, "Month"), ORDER, (WEEKDAY, "Weekday"), (col("Date", "Weekday No"), "Day"), (mea("Load Factor %"), "Load factor")],
        title=mea("Title Season"), alt="Load factor by month and weekday; darker squares are fuller flights")
pages.append(p)

# =====================================================================
# PAGE 3 - KPI: RASK  (brief Q3)
# =====================================================================
p = Page("kpi_rask", "3 RASK")
premium_frame(p, mea("Headline RASK"), "RASK in 2025 against its target",
              "RASK = revenue per seat-km = seat-km load factor × yield per passenger-km  ·  Target = the same months of last year + 5%")
p.slicer("slc_market", MARKET, "Market", 1124, 140)
p.deneb("hero_plane", RX, 72, 776, 424, pp.rask_plane(736, 350),
        [(YM, "Month"), ORDER, (mea("Seat-km Load Factor %"), "Load factor"), (mea("Yield per RPK"), "Yield"), (mea("RASK"), "RASK"), (mea("RASK Target 2025"), "Target")],
        title="Two ways to earn more per seat-km: fuller planes, or a better price", dark=pv.NIGHT,
        subtitle="Each dot is a month, light blue = 2025 · every curve is one RASK level, so higher and further right earns more",
        alt="Months plotted by seat-km load factor and yield, with curves of equal RASK and the 2025 target curve")
tiles(p, [("RASK", "RASK, ₹ per seat-km", mea("RASK"), ".3f", {}, "Target"),
          ("Yield", "Yield, ₹ per passenger-km", mea("Yield per RPK"), ".3f", {}, None),
          ("Seat-km LF", "Seat-km load factor", mea("Seat-km Load Factor %"), ".1f", {"scale": 100, "suffix": "%"}, None)])
p.deneb("distance", RX, 508, 610, 174, pp.distance_scatter(570, 114, STAGE_B),
        [(ROUTE, "Route"), (MARKET, "Market"), (mea("Avg Stage Length Km"), "Km"), (mea("RASK"), "RASK"), (mea("Revenue"), "Revenue"), (mea("ASK"), "ASK"), (mea("Flights"), "Flights")],
        title="Longer routes earn less per seat-km: compare equal lengths (km)", alt="RASK against route length for routes with 30 or more flights, with the network level at each length")
p.deneb("markets", 714, 508, 550, 174, pp.market_pair(508, 114),
        [(MARKET, "Market"), (mea("Load Factor %"), "Load factor"), (mea("Avg Stage Length Km"), "Km"), (mea("RASK"), "RASK"), (mea("Yield per RPK"), "Yield")],
        title=mea("Title Market Gap"), alt="Domestic and international: load factor, average length, RASK and yield")
pages.append(p)

# =====================================================================
# PAGE 4 - What we know and how sure we are (notebook results, all flights)
# =====================================================================
FL = [(mea("Flights"), "Flights")]           # Deneb needs one bound field; these specs carry their own rows
p = Page("insights", "4 Insights")
premium_frame(p, mea("Title Insights"), "what the evidence supports", "Results from the Python notebooks for all 40,175 flights  ·  No slicer applies here")
p.deneb("hero_evidence", RX, 72, 1172, 424, pp.evidence(1132, 350, N["evidence"]), FL, title="Five questions, and how sure the answers are", dark=pv.NIGHT,
        subtitle="Dot = estimate, bar = 95% range, each on its own scale · a bar that crosses the dashed line could be no effect",
        alt="Five questions with estimate, 95 percent range and decision: " + "; ".join(f"{r['q']} {r['verdict']}, {r['big']}" for r in N["evidence"]))
p.deneb("city_check", RX, 508, 610, 174, pp.before_after(570, 114, N["checks"]), FL, title="30% of flights had the wrong city code; the distance gave it away",
        alt="Share of flights that pass two checks, as recorded and after the correction")
p.deneb("limits", 714, 508, 550, 174, pp.limits(508, 114, N["limits"]), FL, title="What this data cannot tell you",
        alt="Limits: the fullest flight is 66.7 percent full, the average fare is 293 rupees, and there is only one summer")
pages.append(p)

# =====================================================================
# PAGE 5 - Forecast Jun-Dec 2025 and revenue levers (analysis/03_forecast, 04_levers)
# =====================================================================
p = Page("forecast", "5 Forecast")
premium_frame(p, mea("Title Forecast"), "2025 revenue and the size of the levers",
              "Passengers: trend + season, tested on held-out months  ·  Fares: two scenarios after the November 2024 step  ·  Levers are illustrative")
default_slicer(p, "slc_scenario", "Scenario", "Scenario", "Fare scenario", 850, 278, "A · Fares hold (post-Nov 2024 level)")
default_slicer(p, "slc_metric", "Forecast", "Metric", "Chart metric", 1136, 128, "Revenue")
p.deneb("hero_fan", RX, 72, 776, 424, pp.fan(736, 350),
        [(col("Forecast", "Month Label"), "Month"), (col("Forecast", "Month"), "Date"), (mea("Fcst Actual"), "Actual"), (mea("Fcst P50"), "Median"), (mea("Fcst P10"), "Low"), (mea("Fcst P90"), "High")],
        title="The rest of 2025 under the chosen fare scenario", dark=pv.NIGHT, subtitle="₹ Cr a month, or thousands of passengers when the metric is switched",
        alt="Monthly actuals to May 2025 and the forecast to December with its 80 percent range")
p.deneb("levers", 880, 72, 384, 424, pp.lever_list(344, 340, N["names"]), [(col("Levers", "Lever"), "Lever"), (col("Levers", "Confidence"), "Confidence"), (mea("Lever Uplift ₹ Cr"), "Uplift")],
        title="Four ways to earn more, a year", subtitle="Sized on Jun 2024 to May 2025, before any test", alt="Revenue levers by yearly size with their confidence")
p.deneb("outlook", RX, 508, 610, 174, pp.outlook(570, 100),
        [(mea("F25 Revenue (Cr)"), "Revenue"), (mea("Δ F25 Revenue"), "Revenue note"), (mea("F25 Revenue Range"), "Range"), (mea("F25 Passengers (M)"), "Passengers"),
         (mea("Δ F25 Passengers"), "Passengers note"), (mea("Card Backtest"), "Error"), (mea("Δ Backtest"), "Error note")],
        title="The full year in four figures", alt="2025 revenue, its 80 percent range, passengers and the backtest error")
p.deneb("tests", 714, 508, 550, 174, pp.test_plan(508, 114, N["plan"]), FL, title="Test first: weeks needed, and the smallest effect each can detect",
        alt="Weeks per test: " + "; ".join(f"{r['t']} {r['weeks']} weeks" for r in N["plan"]))
pages.append(p)

# =====================================================================
# Route detail: drillthrough page (right-click a route anywhere)
# =====================================================================
DT_FILTER = "dt_route"
half = (W - 2 * M - G) // 2
p = Page("route_detail", "Route detail", page_type="Drillthrough", hidden=True,
         binding={"name": "route_detail_binding", "type": "Drillthrough",
                  "parameters": [{"name": "route_param", "boundFilter": DT_FILTER, "fieldExpr": ROUTE}]},
         filters=[{"name": DT_FILTER, "field": ROUTE, "type": "Categorical", "howCreated": "Drillthrough"}])
p.header("Route detail", "Drill-through page: one route against the network  |  Use the back arrow (Ctrl+click in Desktop) to return",
         title_measure=mea("Title Route Detail"), title_w=1000)
p.add("btn_back", "actionButton", W - M - 120, 18, 120, 36, alt="Back to the previous page",
      objects={"icon": [{"properties": {"shapeType": L("back")}, "selector": {"id": "default"}}],
               "text": [{"properties": {"show": L(True), "text": L("Back"), "fontColor": C(WHITE)}, "selector": {"id": "default"}}]},
      container={"visualLink": [{"properties": {"show": L(True), "type": L("Back")}}],
                 "background": [{"properties": {"show": L(False)}}], "border": [{"properties": {"show": L(False)}}],
                 "title": [{"properties": {"show": L(False)}}]})
p.cards([
    ("card_route", mea("Selected Route"), "Route"),
    ("card_quadrant", mea("Route Quadrant"), "Position vs network"),
    ("card_rev", mea("Card Revenue"), "Revenue"),
    ("card_lf", mea("Card Load Factor"), "Load factor", mea("Δ LF vs Network"), mea("Δ Neutral Color")),
    ("card_rask", mea("Card RASK"), "RASK"),
    ("card_fare", mea("Card Avg Fare"), "Average fare"),
], small=("card_quadrant",))
p.add("col_route_rev", "clusteredColumnChart", M, row2_y, half, row2_h,
      roles={"Category": [YM], "Y": [(mea("Revenue ₹ Cr"), "Revenue")]},
      title="Revenue by month", subtitle="₹ Cr", objects={**NO_AXIS_TITLES, "dataPoint": [{"properties": {"fill": C(TEAL)}}]},
      sort=[(YM, "Ascending")])
NLF = mea("Network Load Factor %")
p.add("line_route_lf", "lineChart", M + half + G, row2_y, W - 2 * M - half - G, row2_h,
      roles={"Category": [YM], "Y": [(mea("Load Factor %"), "Route"), (NLF, "Network")]},
      title="Load factor vs the network", subtitle="Route (blue) and network average (grey), by month",
      objects={**NO_AXIS_TITLES, **LEGEND_TOP,
               "dataPoint": [series_color_by_measure(mea("Load Factor %"), TEAL), series_color_by_measure(NLF, GREY)],
               "lineStyles": line_styles((mea("Load Factor %"), 3, True), (NLF, 2, False))},
      sort=[(YM, "Ascending")])
p.add("line_route_fare", "lineChart", M, row3_y, half, row3_h,
      roles={"Category": [YM], "Y": [(mea("Avg Fare"), "Average fare")]},
      title="Average fare by month", subtitle="₹ per passenger",
      objects={**NO_AXIS_TITLES, **LABELS, "dataPoint": [{"properties": {"fill": C(AMBER)}}],
               "lineStyles": [{"properties": {"strokeWidth": L(3), "showMarker": L(True)}}]},
      sort=[(YM, "Ascending")])
p.add("col_route_weekday", "clusteredColumnChart", M + half + G, row3_y, W - 2 * M - half - G, row3_h,
      roles={"Category": [WEEKDAY], "Y": [(mea("Avg Passengers per Flight"), "Passengers per flight")]},
      title="Passengers per flight by weekday", subtitle="Average",
      objects={**NO_AXIS_TITLES, **LABELS, "dataPoint": [{"properties": {"fill": C(TEAL)}}], "valueAxis": [{"properties": {"show": L(False)}}]},
      sort=[(WEEKDAY, "Ascending")])
p.footer(FOOTER, nav=False)
pages.append(p)

# =====================================================================
# Route tooltip: report-page tooltip shown when hovering a route
# =====================================================================
TW, TH = 400, 300
p = Page(TIP, "Route tooltip", page_type="Tooltip", hidden=True, binding={"name": "route_tip_binding", "type": "Tooltip"}, size=(TW, TH))
tw = (TW - 2 * 8 - 2 * 6) / 3
p.cards([("tip_route", mea("Selected Route"), "Route"), ("tip_quad", mea("Route Quadrant"), "Position")],
        y=6, h=64, x0=8, width=TW - 16, small=("tip_route", "tip_quad"))
p.cards([("tip_rev", mea("Card Revenue"), "Revenue"), ("tip_lf", mea("Card Load Factor"), "Load factor"), ("tip_rask", mea("Card RASK"), "RASK")],
        y=76, h=64, x0=8, width=TW - 16, small=("tip_rev", "tip_lf", "tip_rask"))
# (values set to 12pt below so ₹ Cr amounts fit)
p.add("tip_line", "lineChart", 8, 146, TW - 16, TH - 152,
      roles={"Category": [col("Date", "Month Start")], "Y": [(mea("Revenue ₹ Cr"), "Revenue")]},
      title="Revenue by month, Jan 2024–May 2025 (₹ Cr)", container={"subTitle": [{"properties": {"show": L(False)}}],
                                                 "padding": [{"properties": {"top": L(4), "bottom": L(4), "left": L(6), "right": L(6)}}]},
      objects={**NO_AXIS_TITLES, "dataPoint": [{"properties": {"fill": C(TEAL)}}], "lineStyles": [{"properties": {"strokeWidth": L(2)}}],
               "categoryAxis": [{"properties": {"show": L(False), "axisType": L("Scalar")}}]},
      sort=[(col("Date", "Month Start"), "Ascending")])
for v in p.visuals:   # compact text for the small canvas
    if v["visual"]["visualType"] == "cardVisual":
        v["visual"]["objects"]["value"] = [{"properties": {"fontSize": L(12)}, "selector": {"id": "default"}}]
        v["visual"]["objects"]["label"] = [{"properties": {"fontSize": L(8)}, "selector": {"id": "default"}}]
pages.append(p)

# =====================================================================
# Phone layout: the same charts redrawn for a narrow screen (_build/premium_phone.py), stored in mobile.json only
# =====================================================================
KPI = lambda label, fmt, **kw: {"spec": pv.kpi_trend(label, fmt, ph.PW, 106, **kw)}
PCT = {"scale": 100, "suffix": "%"}
PHONE = {
    "network": {"map_routes": {"spec": ph.route_map(), "subtitle": "Tap a group to see only its routes"},
                "kpi_1": KPI("Revenue, ₹ Cr a month", ".1f"), "kpi_2": KPI("Load factor", ".1f", **PCT), "kpi_3": KPI("RASK, ₹ per seat-km", ".3f"),
                "mix_action": {"spec": ph.action_rows()}, "ladder_review": {"spec": ph.review_rows(), "title": "Biggest review routes"}},
    "trends": {"hero_gap": {"spec": ph.demand(), "subtitle": "2024 average = 100 · shaded gap = fares"},
               "kpi_1": KPI("Passengers, thousands a month", ".0f"), "kpi_2": KPI("Average fare, ₹", ",.0f"), "kpi_3": KPI("Flights a month", ",.0f"),
               "bridge": {"spec": ph.bridge_rows()}, "season": {"spec": ph.season()}},
    "kpi_rask": {"hero_plane": {"spec": ph.rask(), "title": "Fuller planes, or a better price", "subtitle": "Light blue = 2025 · each curve = one RASK"},
                 "kpi_1": KPI("RASK, ₹ per seat-km", ".3f"), "kpi_2": KPI("Yield, ₹ per passenger-km", ".3f"), "kpi_3": KPI("Seat-km load factor", ".1f", **PCT),
                 "distance": {"spec": ph.distance()}, "markets": {"spec": ph.markets()}},
    "insights": {"hdr_title": {"h": 80}, "hero_evidence": {"spec": ph.evidence(N["evidence"]), "subtitle": "Dot = estimate, bar = 95% range"},
                 "city_check": {"spec": ph.city_check(N["checks"])}, "limits": {"spec": ph.limits(N["limits"])}},
    "forecast": {"hero_fan": {"spec": ph.forecast(), "subtitle": "₹ Cr or '000 passengers · band = 80% range"},
                 "levers": {"spec": ph.levers(N["names"])}, "outlook": {"spec": ph.outlook()}, "tests": {"spec": ph.tests(N["plan"])}}}
for pg in pages:
    if pg.name in PHONE:
        pg.phone = {"hdr_title": {}, "hdr_sub": {"size": 9}, "ftr_text": {"size": 8, "h": 56}, **PHONE[pg.name]}
        assert pg.phone.keys() <= {v["name"] for v in pg.visuals}, pg.name

# keep the Market slicer in sync across the network, demand and RASK pages
for pg in pages:
    for v in pg.visuals:
        if v["name"] == "slc_market":
            v["visual"]["syncGroup"] = {"groupName": "Market", "fieldChanges": True, "filterChanges": True}
k.finish(pages)
