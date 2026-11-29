"""Core checks: parser on real notices, classifiers, scenario mirror, workbook formulas, page numbers.
Run: PYTHONPATH=<pylib> python3 -m pytest tests -q   (or python3 tests/test_core.py)"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
import analyze  # noqa: E402
import parse_ted  # noqa: E402
import scenario  # noqa: E402

FIX = ROOT / "tests" / "fixtures"


def test_parser_reads_winner_bids_and_value():
    n, rows = parse_ted.parse(FIX / "110437-2024.xml")
    assert n is not None and len(rows) == 1
    r = rows[0]
    assert r["bids"] == 4 and r["bids_sme"] == 3
    assert abs(r["value"] - 1663350.32) < 0.01
    assert r["winners"], "winner name must come from the TenderingParty, not the reference inside LotTender"


def test_parser_keeps_esubm_when_total_missing():
    _, rows = parse_ted.parse(FIX / "10489-2024.xml")
    assert rows[0]["bids"] is None and rows[0]["bids_esubm"] == 2


def test_masked_value_is_not_a_value():
    _, rows = parse_ted.parse(FIX / "masked.xml")
    assert any(r["value"] == -1 for r in rows)
    assert analyze.f("-1") == -1  # load() turns values <= 0 into None


def test_work_type():
    assert analyze.work_type("A 95 BW 62 Ersatzneubau Brücke") == "replacement or new build"
    assert analyze.work_type("A 255, Instandsetzung BW 779 & 780") == "repair and strengthening"
    assert analyze.work_type("Verkehrssicherung BW 10a") == "traffic safety, monitoring, checks"
    assert analyze.work_type("A10 Ersatzneubau BW57 Verkehrssicherung") == "traffic safety, monitoring, checks"
    assert analyze.work_type("Ersatzneubau BW Ki11 - BMP") == "replacement or new build"
    assert analyze.work_type("Bauleistung Brückenbau Bw 42") == "other works"


def test_groups_and_buyers():
    assert analyze.group("Ed. Züblin AG") == "STRABAG group"
    assert analyze.group("HEITKAMP Brückenbau GmbH") == "Heitkamp"
    assert analyze.buyer_type("Die Autobahn GmbH des Bundes - NL Ost").startswith("federal motorways")
    assert analyze.buyer_type("DB InfraGO AG – Geschäftsbereich Fahrweg") == "rail (DB)"


def test_scenario_logic():
    base = scenario.run(4, mys=0.5)
    assert abs(base["y2026_kap"] - 594) < 1e-9
    assert abs(base["y2027_loans"] - 594 * 9 / 12) < 1e-9
    none = scenario.run(13, mys=0.5)
    ve_none = 100 * 2450 / (4620 + 5510 * 0.3)
    assert none["y2027_loans"] == 0 and abs(none["awardable"] - (50 + 0.5 * ve_none)) < 1e-9
    full = scenario.run(1, mys=0.5)
    assert abs(full["ve_index"] - 100 * (2450 + 1653) / (4620 + 1653)) < 1e-9


def test_workbook_matches_python():
    try:
        import formulas
    except ImportError:
        return
    xl = formulas.ExcelModel().loads(str(ROOT / "model" / "bridge_market_2027.xlsx")).finish()
    sol = xl.calculate()
    get = lambda cell: next(v.value[0][0] for k, v in sol.items() if k.upper().endswith("SCENARIO'!" + cell))
    s = scenario.run(4)
    assert abs(get("C6") - s["total_2027"]) < 1e-6
    assert abs(get("C7") - s["change"]) < 1e-9
    assert abs(get("C11") - s["awardable"]) < 1e-6


def test_page_numbers_match_results():
    r = json.loads((ROOT / "data" / "results.json").read_text())
    page = (ROOT / "site" / "index.html").read_text()
    fw, fs = r["federal_works"], r["federal_services"]
    assert f"<b>{round(fw['two_or_less_share'] * 100)}%</b>" in page
    assert f"<b>{round(fs['two_or_less_share'] * 100)}%</b>" in page
    assert f"median {fw['median_bids']:g} bids" in page
    assert f"z = {r['two_or_less_test']['z']:.1f}" in page
    assert f"{r['scope']['lots_awarded']:,} awarded lots" in page
    assert "{{" not in page
    assert 'name="robots" content="noindex"' in page


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
