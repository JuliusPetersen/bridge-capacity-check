"""Python mirror of the workbook's 'Scenario' sheet, so the page and the workbook show the same numbers.
tests/test_workbook.py recalculates the workbook and compares."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASE = dict(svik_2026=3250, svik_2027=2900, cut_1201=1980, ve_struck=5510, svik_ve_2026=4620, svik_ve_2027=2450,
            bridge_share=0.3, law_month=4, loan_share=1.0)


def multi_year_share():
    r = json.loads((ROOT / "data" / "results.json").read_text())
    wt = r["federal_works_by_type"]
    tot = sum(v["lots"] for k, v in wt.items() if k != "traffic safety, monitoring, checks")  # bridge works only
    return round(wt["replacement or new build"]["lots"] / tot, 3)


def run(law_month=4, bridge_share=0.3, loan_share=1.0, mys=None):
    p = {**BASE, "law_month": law_month, "bridge_share": bridge_share, "loan_share": loan_share}
    mys = multi_year_share() if mys is None else mys
    kap = p["cut_1201"] * p["bridge_share"]
    months = max(0, 12 - p["law_month"] + 1) / 12
    loans = kap * p["loan_share"] * months
    y26 = p["svik_2026"] + kap
    y27 = p["svik_2027"] + loans
    # new multi-year commitments for bridges: Sondervermögen VE plus the bridge part of Kap. 1201 VE
    ve26 = p["svik_ve_2026"] + p["ve_struck"] * p["bridge_share"]
    ve27 = p["svik_ve_2027"] + p["ve_struck"] * p["bridge_share"] * p["loan_share"] * months
    ve = 100 * ve27 / ve26
    return dict(y2026_svik=p["svik_2026"], y2026_kap=kap, y2027_svik=p["svik_2027"], y2027_loans=loans,
                total_2026=y26, total_2027=y27, change=y27 / y26 - 1, secured=p["svik_2027"] / y27,
                ve_index=ve, ve_2026=ve26, ve_2027=ve27, multi_year_share=mys, awardable=100 * (1 - mys) + ve * mys)


def scenario():
    r = json.loads((ROOT / "data" / "results.json").read_text())
    base = run(4)
    late = run(9)
    none = run(13)
    q = r["federal_by_quarter"]
    q26 = [q[k]["lots"] for k in ("2026Q1", "2026Q2", "2026Q3") if k in q]  # complete quarters only
    avg = sum(q26) / len(q26) if q26 else 0
    return {**base, "awardable_late": late["awardable"], "awardable_none": none["awardable"],
            "change_none": none["change"], "q_avg_2026": avg, "q_stress": avg * none["awardable"] / 100}


if __name__ == "__main__":
    print(json.dumps(scenario(), indent=1))
