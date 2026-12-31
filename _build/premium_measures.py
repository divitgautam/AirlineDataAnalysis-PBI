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
    return (f"VAR d = CALCULATE ( [{yoy}], REMOVEFILTERS ( 'Date' ), 'Date'[Year] = 2025 ) "
            f"RETURN IF ( NOT ISBLANK ( [Flights] ) && NOT ISBLANK ( d ), IF ( d >= 0, \"▲ \", \"▼ \" ) & FORMAT ( ABS ( d ), \"{fmt}\" ) & \"{unit} Jan–May 2025 vs 2024\" )")


SHARE = "DIVIDE ( SUMX ( FILTER ( r, [Route Quadrant] = \"{}\" ), [Revenue] ), SUMX ( r, [Revenue] ) )"
MEASURES = [   # name, DAX, format string, description
    ("RASK vs Network %", "IF ( NOT ISBLANK ( [Flights] ), DIVIDE ( [RASK] - [Network RASK], [Network RASK] ) )", "+0%;-0%;0%",
     "Route RASK against the network RASK, as a %."),
    ("Trend Headline Revenue", headline("Card Revenue"), None, "Revenue for the whole selection, repeated on every month for the KPI trend tile."),
    ("Trend Headline Load Factor", headline("Card Load Factor"), None, "Load factor for the whole selection, repeated on every month for the KPI trend tile."),
    ("Trend Headline RASK", headline("Card RASK"), None, "RASK for the whole selection, repeated on every month for the KPI trend tile."),
    ("Trend Change Revenue", change("Revenue YoY %", "0%"), None, "Change line of the revenue tile: Jan to May 2025 against the same months of 2024."),
    ("Trend Change Load Factor", change("Load Factor YoY (pp)", "0.0", " pp"), None, "Change line of the load factor tile, in points."),
    ("Trend Change RASK", change("RASK YoY %", "0%"), None, "Change line of the RASK tile."),
    ("Title Action Mix", "VAR r = CALCULATETABLE ( VALUES ( Flights[Route] ), REMOVEFILTERS ( Flights[Route] ) ) "
     f"VAR s = {SHARE.format('Star')} VAR f = {SHARE.format('Review route')} "
     "RETURN FORMAT ( s, \"0%\" ) & \" of revenue needs protecting; \" & FORMAT ( f, \"0%\" ) & \" needs fixing\"", None,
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
