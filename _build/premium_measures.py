"""Measures for the premium (Deneb) pages, written into _Measures.tmdl with stable lineage tags, so a re-run changes nothing.
Run: python _build/premium_measures.py   (make_semantic_model.py calls it after a full rebuild)"""
import re
import uuid
from pathlib import Path

TMDL = Path(__file__).resolve().parents[1] / "AirlineDataAnalysis-PBI.SemanticModel" / "definition" / "tables" / "_Measures.tmdl"
FOLDER = "9 Premium visuals"


def headline(card):
    return f"IF ( NOT ISBLANK ( [Flights] ), CALCULATE ( [{card}], ALLSELECTED ( 'Date' ) ) & \"\" )"


def change(yoy, fmt, unit=""):
    # a market that started after January 2024 has no like-for-like year: say so instead of showing a four-digit %
    return (f"VAR s = CALCULATE ( MIN ( Flights[Departure Date] ), REMOVEFILTERS ( 'Date' ) ) VAR d = CALCULATE ( [{yoy}], REMOVEFILTERS ( 'Date' ), 'Date'[Year] = 2025 ) "
            f"RETURN IF ( NOT ISBLANK ( [Flights] ), IF ( s > DATE ( 2024, 1, 31 ), \"Flights began in \" & FORMAT ( s, \"mmm yyyy\" ), IF ( NOT ISBLANK ( d ), IF ( d >= 0, \"▲ \", \"▼ \" ) & FORMAT ( ABS ( d ), \"{fmt}\" ) & \"{unit} Jan–May 2025 vs 2024\" ) ) )")


LATE = "CALCULATE ( MIN ( Flights[Departure Date] ), REMOVEFILTERS ( 'Date' ) )"      # first flight of the selection


def jan_may(measure, year):
    return f"CALCULATE ( [{measure}], REMOVEFILTERS ( 'Date' ), 'Date'[Year] = {year}, 'Date'[Month No] <= 5 )"


def spread(column):
    return f"MAXX ( VALUES ( 'Date'[{column}] ), [Load Factor %] ) - MINX ( VALUES ( 'Date'[{column}] ), [Load Factor %] )"


SHARE = "DIVIDE ( SUMX ( FILTER ( r, [Route Quadrant] = \"{}\" ), [Revenue] ), SUMX ( r, [Revenue] ) )"
STAGE_B = -0.37   # RASK falls with stage length: ASK-weighted log-log fit over routes with 30+ flights (check_premium.py asserts it)
MEASURES = [   # name, DAX, format string, description
    ("RASK vs Network %", "IF ( NOT ISBLANK ( [Flights] ), DIVIDE ( [RASK] - [Network RASK], [Network RASK] ) )", "+0%;-0%;0%",
     "Route RASK against the network RASK, as a %."),
    ("RASK vs Same Distance %",
     "VAR t = CALCULATETABLE ( ADDCOLUMNS ( VALUES ( Flights[Route] ), \"@x\", [ASK] * POWER ( [Avg Stage Length Km], " + str(STAGE_B) + " ) ), REMOVEFILTERS ( Flights[Route] ) ) "
     "VAR lvl = DIVIDE ( CALCULATE ( [Revenue], REMOVEFILTERS ( Flights[Route] ) ), SUMX ( t, [@x] ) ) "
     "RETURN IF ( NOT ISBLANK ( [Flights] ), DIVIDE ( [RASK], lvl * POWER ( [Avg Stage Length Km], " + str(STAGE_B) + " ) ) - 1 )", "+0%;-0%;0%",
     "RASK against what the network earns on routes of the same length (RASK falls about 0.37% per 1% of distance)."),
    ("Subtitle Network",
     "VAR air = COUNTROWS ( DISTINCT ( UNION ( VALUES ( Flights[Origin] ), VALUES ( Flights[Destination] ) ) ) ) "
     "VAR rare = COUNTROWS ( FILTER ( VALUES ( Flights[Route] ), [Flights] <= 2 ) ) "
     "RETURN FORMAT ( [Flights], \"#,##0\", \"en-US\" ) & \" flights on \" & DISTINCTCOUNT ( Flights[Route] ) & \" routes between \" & air & \" airports, \" "
     "& FORMAT ( MIN ( Flights[Departure Date] ), \"mmm yyyy\" ) & \" to \" & FORMAT ( MAX ( Flights[Departure Date] ), \"mmm yyyy\" ) "
     "& IF ( rare > 0, \"  ·  \" & rare & \" routes flew only once or twice (faint on the map)\" )", None, "Page 1 context line, true for any filter."),
    ("Trend Headline Revenue", headline("Card Revenue"), None, "Revenue for the whole selection, repeated on every month for the KPI trend tile."),
    ("Trend Headline Load Factor", headline("Card Load Factor"), None, "Load factor for the whole selection, repeated on every month for the KPI trend tile."),
    ("Trend Headline RASK", headline("Card RASK"), None, "RASK for the whole selection, repeated on every month for the KPI trend tile."),
    ("Trend Change Revenue", change("Revenue YoY %", "0%"), None, "Change line of the revenue tile: Jan to May 2025 against the same months of 2024."),
    ("Trend Change Load Factor", change("Load Factor YoY (pp)", "0.0", " pp"), None, "Change line of the load factor tile, in points."),
    ("Trend Change RASK", change("RASK YoY %", "0%"), None, "Change line of the RASK tile."),
    *[(f"Trend Headline {n}", headline(c), None, f"{n} for the whole selection, repeated on every month for the KPI trend tile.")
      for n, c in (("Passengers", "Card Passengers"), ("Avg Fare", "Card Avg Fare"), ("Flights", "Card Flights"), ("Yield", "Card Yield"), ("Seat-km LF", "Card Seat-km LF"))],
    ("Yield YoY %", "DIVIDE ( [Yield per RPK] - [Yield per RPK PY], [Yield per RPK PY] )", "0.0%", "Yield per passenger-km against the same months of last year."),
    ("Seat-km LF YoY (pp)", "IF ( NOT ISBLANK ( [Seat-km Load Factor PY] ), ( [Seat-km Load Factor %] - [Seat-km Load Factor PY] ) * 100 )", "0.0",
     "Seat-km load factor against the same months of last year, in points."),
    *[(f"Trend Change {n}", change(m, f, u), None, f"Change line of the {n} tile: Jan to May 2025 against the same months of 2024.")
      for n, m, f, u in (("Passengers", "Passengers YoY %", "0%", ""), ("Avg Fare", "Avg Fare YoY %", "0%", ""), ("Flights", "Flights YoY %", "0%", ""),
                         ("Yield", "Yield YoY %", "0%", ""), ("Seat-km LF", "Seat-km LF YoY (pp)", "0.0", " pp"))],
    ("Trend Change Target", f"VAR s = {LATE} RETURN IF ( NOT ISBLANK ( [Flights] ), IF ( s > DATE ( 2024, 1, 31 ), \"No full year to set a target\", "
     "\"2025: \" & CALCULATE ( [Δ RASK Target], REMOVEFILTERS ( 'Date' ), 'Date'[Year] = 2025 ) ) )", None, "RASK tile: 2025 to date against its target (last year + 5%)."),
    *[(f"{n} Jan-May {y}", jan_may(n, y), "#,##0", f"{n} in January to May {y}, for the revenue bridge.") for n in ("Revenue", "Passengers") for y in (2024, 2025)],
    ("RASK Target 2025", f"IF ( NOT ISBLANK ( [Flights] ) && {LATE} <= DATE ( 2024, 1, 31 ), CALCULATE ( [RASK Target], REMOVEFILTERS ( 'Date' ), 'Date'[Year] = 2025 ) )", "0.000",
     "The 2025 RASK target, the same on every month; blank when the selection has no full prior year."),
    ("Headline Demand", f"VAR s = {LATE} RETURN IF ( s > DATE ( 2024, 1, 31 ), \"These flights began in \" & FORMAT ( s, \"mmm yyyy\" ) & \", no full year to compare\", [Title Demand] )", None,
     "Page 2 headline; says so when the selection has no full prior year."),
    ("Headline RASK", f"VAR s = {LATE} RETURN IF ( s > DATE ( 2024, 1, 31 ), \"RASK is \" & CALCULATE ( [Card RASK], 'Date'[Year] = 2025 ) & \" in 2025; no target, flights began in \" "
     "& FORMAT ( s, \"mmm yyyy\" ), [Title RASK] )", None, "Page 3 headline; drops the target when the selection has no full prior year."),
    ("Title Season", f"VAR m = {spread('Year Month')} VAR d = {spread('Weekday')} RETURN \"Load factor moves \" & FORMAT ( m * 100, \"0.0\" ) & \" pp by month, \" "
     "& FORMAT ( d * 100, \"0.0\" ) & \" pp by weekday\"", None, "Page 2 season grid title: range across months against range across weekdays."),
    ("Title Insights", "\"Fares and international seats are ready to test; route labels need a pilot first\"", None, "Page 4 headline (notebook results for all flights)."),
    ("Title Action Mix", "VAR r = CALCULATETABLE ( VALUES ( Flights[Route] ), REMOVEFILTERS ( Flights[Route] ) ) "
     f"VAR s = {SHARE.format('Star')} VAR f = {SHARE.format('Review route')} "
     "RETURN FORMAT ( s, \"0%\" ) & \" of revenue needs protecting; \" & FORMAT ( f, \"0%\" ) & \" needs review\"", None,
     "Action ribbon title: revenue share of star routes and of review routes."),
]


def write():
    raw = TMDL.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    # drop an earlier copy of these measures, then insert the current one before the hidden column
    text = re.sub(rf"\t/// [^\n]*\n\tmeasure [^\n]*\n(?:\t\t[^\n]*\n)*?\t\tdisplayFolder: {FOLDER}\n(?:\t\t[^\n]*\n)*\n", "", text)
    block = "".join(
        f"\t/// {d}\n\tmeasure '{n}' = {e}\n" + (f"\t\tformatString: {f}\n" if f else "")
        + f"\t\tdisplayFolder: {FOLDER}\n\t\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_URL, 'airline-premium/' + n)}\n\n" for n, e, f, d in MEASURES)
    assert text.count("\tcolumn Hidden\n") == 1, "insertion point not found"
    text = text.replace("\tcolumn Hidden\n", block + "\tcolumn Hidden\n")
    TMDL.write_bytes(text.replace("\n", nl).encode("utf-8"))
    print(f"{len(MEASURES)} premium measures written")


if __name__ == "__main__":
    write()
