"""Build model/bridge_market_2027.xlsx: inputs with named cells, a 2027 funding scenario with live formulas,
and the TED evidence tables as values. Run after analyze.py.

Needs openpyxl (installed to the session scratchpad: PYTHONPATH=<scratchpad>/pylib).
"""
import json
import pathlib

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = pathlib.Path(__file__).resolve().parents[1]
res = json.loads((ROOT / "data" / "results.json").read_text())

BOLD = Font(bold=True)
INPUT = PatternFill("solid", fgColor="FFF2CC")
HEAD = PatternFill("solid", fgColor="DDE5EC")
WRAP = Alignment(wrap_text=True, vertical="top")

wb = Workbook()

# ---------- Read me
ws = wb.active
ws.title = "Read me"
lines = [
    "Federal bridge market after the 2027 budget: funding scenario and award evidence",
    "Independent work sample by Julius Petersen (MSc student, Nova SBE, Lisbon), 29 Nov 2026. Not affiliated with or endorsed by EY-Parthenon, Autobahn GmbH or any company named.",
    "",
    "Question: an investor looks at a German bridge contractor or engineering firm. How much of the 2027 federal bridge money is secured, and does construction capacity or award flow set the pace?",
    "Yellow cells on 'Inputs' are inputs. Facts carry a source; assumptions are marked 'Assumption'. 'Scenario' computes 2027 against 2026 with live formulas.",
    "'Award evidence' and 'Winners' are values from 'analyze.py' over EU contract award notices on TED (eForms, Nov 2023 to Nov 2026).",
    "Units: million euro unless stated. Fiscal year = calendar year.",
    "Limits: TED shows only contracts above the EU threshold (5.538m euro for works since 2024, lower for services); Autobahn GmbH masks award values (-1), so federal shares are by number of lots, not euro.",
]
for i, t in enumerate(lines, 1):
    ws.cell(i, 1, t).alignment = WRAP
ws["A1"].font = Font(bold=True, size=14)
ws.column_dimensions["A"].width = 120

# ---------- Inputs
wi = wb.create_sheet("Inputs")
wi.append(["Input", "Value", "Unit", "Type", "Source or reasoning"])
for c in wi[1]:
    c.font, c.fill = BOLD, HEAD
inputs = [
    ("svik_2026", "Sondervermögen: bridges and tunnels, federal trunk roads, 2026", 3250, "m EUR", "Fact",
     "Bundestag, 27 Nov 2026 (2026: 3.25 bn)"),
    ("svik_2027", "Sondervermögen: bridges and tunnels, federal trunk roads, 2027", 2900, "m EUR", "Fact",
     "Bundestag, 27 Nov 2026, after budget committee (2.81 bn draft + 90 m)"),
    ("cut_1201", "Cut to Autobahn GmbH investment (Kap. 1201) in the 2027 budget", 1980, "m EUR", "Fact",
     "hib 943/2026, 16 Nov 2026: cut by 1.98 bn to 2.38 bn"),
    ("ve_struck", "Commitment appropriations (VE) struck from Kap. 1201", 5510, "m EUR", "Fact",
     "hib 943/2026: 5.51 bn VE struck entirely"),
    ("svik_ve_2026", "Sondervermögen bridges and tunnels: commitment appropriations (VE) 2026", 4620, "m EUR", "Fact",
     "hib 623/2025, 14 Nov 2025: VE raised by 1.35 bn to 4.62 bn"),
    ("svik_ve_2027", "Sondervermögen bridges and tunnels: VE 2027 (government draft)", 2450, "m EUR", "Fact",
     "Regierungsentwurf Epl. 60, Anlage 2, Titel 891 11 (31 Jul 2026). Final figure after the budget committee not checked."),
    ("bridge_share", "Share of the cut (and of the struck VE) that would have gone to bridges", 0.3, "share", "Assumption",
     "Not published. Bridges were about a third of motorway maintenance spend in 2024 (1,446 of 4,279 m, Drs. 21/2449). Test 0 to 0.5."),
    ("law_month", "Month the borrowing law (InfrGFinÄndG) is in force in 2027", 4, "month 1-13", "Assumption",
     "Drs. 21/8868 in committee, hearing 23 Nov 2026. Art. 1 in force the day after promulgation. 13 = not in 2027."),
    ("loan_share", "Share of the cut replaced by Autobahn GmbH loans once the law is in force", 1.0, "share", "Assumption",
     "Government intention (BMV, 7 Oct 2026). Lower if the borrowing limit binds."),
    ("multi_year_share", "Share of federal bridge works lots that are replacement or new builds", None, "share", "Data",
     "TED award notices, federal motorway buyers, works lots (see 'Award evidence')"),
]
wt = res["federal_works_by_type"]
tot = sum(v["lots"] for k, v in wt.items() if k != "traffic safety, monitoring, checks")
mys = round(wt["replacement or new build"]["lots"] / tot, 3) if tot else 0.5
for name, label, value, unit, typ, src in inputs:
    if name == "multi_year_share":
        value = mys
    wi.append([label, value, unit, typ, src])
    r = wi.max_row
    wi.cell(r, 2).fill = INPUT
    wb.defined_names[name] = DefinedName(name, attr_text=f"Inputs!$B${r}")
    if unit == "share":
        wi.cell(r, 2).number_format = "0%"
    if name == "law_month":
        dv = DataValidation(type="whole", operator="between", formula1="1", formula2="13", allow_blank=False)
        wi.add_data_validation(dv)
        dv.add(wi.cell(r, 2))
for col, w in zip("ABCDE", (62, 12, 11, 12, 90)):
    wi.column_dimensions[col].width = w
for row in wi.iter_rows(min_row=2):
    row[4].alignment = WRAP

# ---------- Scenario
sc = wb.create_sheet("Scenario")
sc.append(["Line", "2026", "2027", "Formula logic"])
for c in sc[1]:
    c.font, c.fill = BOLD, HEAD
rows = [
    ("Sondervermögen bridges and tunnels (secured by budget law)", "=svik_2026", "=svik_2027", "Fact"),
    ("Kap. 1201 bridge part (assumed: bridge_share of the 1.98 bn cut)", "=cut_1201*bridge_share", "=cut_1201*bridge_share",
     "Assumption: 2026 had the same bridge money in Kap. 1201 as the 2027 draft before the cut"),
    ("Of which still in the 2027 budget", "=B3", "=0", "Cut in full"),
    ("Replaced by loans in 2027", "=0", "=C3*loan_share*MAX(0,12-law_month+1)/12",
     "Months with the law in force, pro rata"),
    ("Bridge money available", "=B2+B4+B5", "=C2+C4+C5", ""),
    ("Change against 2026", "", "=C6/B6-1", ""),
    ("Of which secured by law today", "", "=C2/C6", "Share that does not depend on the new borrowing law"),
    ("VE for new multi-year bridge contracts (index, 2026 = 100)", 100,
     "=100*(svik_ve_2027+ve_struck*bridge_share*loan_share*MAX(0,12-law_month+1)/12)/(svik_ve_2026+ve_struck*bridge_share)",
     "Sondervermögen VE plus the bridge part of Kap. 1201 VE; 2026 Kap. 1201 bridge VE assumed equal to the struck draft amount times bridge_share"),
    ("Share of federal works lots that need VE (replacement or new build)", "", "=multi_year_share", "TED data"),
    ("Federal bridge works lots that can still be awarded (index, 2026 = 100)", 100,
     "=100*(1-multi_year_share)+C9*multi_year_share",
     "Repairs within the year continue; replacement builds wait for VE"),
]
for label, b, c, note in rows:
    sc.append([label, b, c, note])
for r in range(2, sc.max_row + 1):
    for col in (2, 3):
        cell = sc.cell(r, col)
        cell.number_format = "#,##0"
sc["C7"].number_format = "0.0%"
sc["C8"].number_format = "0%"
sc["C10"].number_format = "0%"
sc.column_dimensions["A"].width = 70
sc.column_dimensions["D"].width = 80
sc.append([])
sc.append(["Scenarios to try on 'Inputs': law_month 4 (base), 9 (late), 13 (not in 2027); bridge_share 0, 0.3, 0.5."])

# ---------- Award evidence
ev = wb.create_sheet("Award evidence")
ev.append(["Segment", "Lots awarded", "Lots with bid count", "Median bids", "Mean bids",
           "Share with 1 bid", "Share with ≤ 2 bids"])
for c in ev[1]:
    c.font, c.fill = BOLD, HEAD


def put(label, s):
    ev.append([label, s["lots"], s["with_bids"], s["median_bids"], s["mean_bids"],
               s["single_bid_share"], s["two_or_less_share"]])
    ev.cell(ev.max_row, 6).number_format = "0%"
    ev.cell(ev.max_row, 7).number_format = "0%"


put("Federal motorways: construction works", res["federal_works"])
put("Federal motorways: engineering services", res["federal_services"])
for w, s in res["federal_works_by_type"].items():
    put(f"Federal works: {w}", s)
for y, s in res["federal_by_year"].items():
    put(f"Federal works {y}", s)
for y, s in res["federal_services_by_year"].items():
    put(f"Federal services {y}", s)
for b, s in res["by_buyer_type"].items():
    put(f"All bridge lots: {b}", s)
ev.append([])
ev.append([f"Scope: {res['scope']['lots_awarded']} awarded lots in {res['scope']['notices']} notices, "
           f"{res['scope']['first']} to {res['scope']['last']}. Bid statistics only for procedures with a call for competition."])
ev.column_dimensions["A"].width = 58

# ---------- Winners
wn = wb.create_sheet("Winners")
wn.append(["Group", "Federal lots won (joint bids split)", "Share of federal lots"])
for c in wn[1]:
    c.font, c.fill = BOLD, HEAD
for r in res["federal_winners_top"]:
    wn.append([r["group"], r["lots"], r["count_share"]])
    wn.cell(wn.max_row, 3).number_format = "0.0%"
wn.append([])
wn.append([f"{res['federal_winner_count']} groups won at least one federal bridge lot. Shares by number of lots: "
           "Autobahn GmbH publishes no award values."])
wn.column_dimensions["A"].width = 40
wn.column_dimensions["B"].width = 34

out = ROOT / "model" / "bridge_market_2027.xlsx"
out.parent.mkdir(exist_ok=True)
wb.save(out)
print("wrote", out)
