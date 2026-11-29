"""Turn data/lots.csv into the tables behind the page, deck and workbook.

Scope: German buyers only. A lot counts as a bridge lot when its notice carries a bridge CPV
(45221 family) or it is an Autobahn GmbH / DEGES notice whose title names a bridge.
Writes data/results.json and data/winners.csv.
"""
import csv
import json
import math
import pathlib
import re
import statistics as st
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Contractor groups: subsidiaries counted with their parent (from company websites, see README).
GROUPS = [
    (r"strabag|z(ü|ue)blin|heilit|kirchhoff", "STRABAG group"),
    (r"max b(ö|oe)gl", "Max Bögl"),
    (r"leonhard weiss", "Leonhard Weiss"),
    (r"hentschke", "Hentschke Bau"),
    (r"heitkamp", "Heitkamp"),
    (r"echterhoff", "Echterhoff"),
    (r"implenia", "Implenia"),
    (r"hochtief", "Hochtief"),
    (r"porr\b", "PORR"),
    (r"eiffage|wittfeld", "Eiffage"),
    (r"eurovia|vinci", "VINCI/Eurovia"),
    (r"bunte", "Johann Bunte"),
    (r"habau", "HABAU"),
    (r"swietelsky", "Swietelsky"),
    (r"matth(ä|ae)i", "Matthäi"),
    (r"schälerbau|schaelerbau", "Schälerbau"),
    (r"bickhardt", "Bickhardt Bau"),
    (r"dallmann", "Dallmann"),
    (r"b \+ h bau|b\+h bau", "B + H Bau"),
    (r"adam hörnig|hörnig", "Adam Hörnig"),
    (r"depenbrock", "Depenbrock"),
    (r"köster|koester", "Köster"),
    (r"wolff & müller|wolff \& mueller", "Wolff & Müller"),
    (r"glass gmbh|glass ingenieurbau", "Glass"),
    (r"sch(ü|ue)?thlein", "Schüthlein"),
]


def group(name):
    n = (name or "").lower()
    for pat, g in GROUPS:
        if re.search(pat, n):
            return g
    return re.sub(r"\s+(gmbh.*|ag\b.*|se\b.*|kg\b.*)$", "", (name or "").strip(), flags=re.I) or "unknown"


def buyer_type(b):
    b = (b or "").lower()
    if "autobahn gmbh" in b or "deges" in b:
        return "federal motorways (Autobahn GmbH, DEGES)"
    if b.startswith("db ") or "db netz" in b or "db infrago" in b or "deutsche bahn" in b:
        return "rail (DB)"
    if any(k in b for k in ("landesbetrieb", "straßen.nrw", "strassen.nrw", "hessen mobil", "staatliches bauamt",
                            "landesamt für straßenbau", "lsbb", "lbm", "straßenbauverwaltung", "regierungspräsidium",
                            "landesstraßenbau", "straßenbauamt", "strassenbauamt", "niedersächsische landesbehörde",
                            "straßen und verkehr", "lasuv", "landesbaudirektion")):
        return "state road authorities"
    if any(k in b for k in ("wasserstraßen", "wsa ", "wasserstrassen", "generaldirektion wasser")):
        return "federal waterways"
    return "municipal and other"


WORK_TYPES = [
    # safety first: "Verkehrssicherung Ersatzneubau BW 57" is a traffic safety lot, not the bridge works.
    # "BMP" in titles means Brückenmodernisierungsprogramm, not monitoring.
    ("traffic safety, monitoring, checks", r"verkehrssich|monitoring|notunterst|prüf|messung|schadstoff|sigeko"),
    ("replacement or new build", r"ersatzneubau|\benb\b|neubau|ersatzbau|rückbau|abbruch|"
                                 r"(erneuerung|ern\.)[^,;]{0,40}(bw|brücke|bauwerk|überbau|überführung)|"
                                 r"(bw|brücke|bauwerk|überbau)[^,;]{0,40}(erneuerung|ern\.)"),
    ("repair and strengthening", r"instandsetz|sanier|erhaltung|ertüchtig|verstärk|\bbri\b|grundinstand|fahrbahnplatte|"
                                 r"kappen|überbau|lager|übergangskonstr|ükon?|korrosionsschutz|beschichtung"),
]


def work_type(title):
    t = (title or "").lower()
    if re.search(r"fahrbahn(?!platte)|fahrbahndecke|deckenerneuerung|schutzeinrichtung|verkehrstechnik|tunnel", t) \
            and not re.search(r"brücke|\bbw\b|bauwerk|überbau|talbr", t):
        return "other works"
    for name, pat in WORK_TYPES:
        if re.search(pat, t):
            return name
    return "other works"


def quarter(d):
    y, m = int(d[:4]), int(d[5:7])
    return f"{y}Q{(m - 1) // 3 + 1}"


def size_class(v):
    if v is None:
        return "value not published"
    if v < 1e6:
        return "< €1m"
    if v < 5e6:
        return "€1m to 5m"
    if v < 20e6:
        return "€5m to 20m"
    return "≥ €20m"


SIZE_ORDER = ["< €1m", "€1m to 5m", "€5m to 20m", "≥ €20m", "value not published"]


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def summarise(lots):
    # bid statistics only for procedures with a call for competition (a direct award has one offer by design)
    bids = [l["bids"] for l in lots if l["bids"] is not None and l["competitive"]]
    vals = [l["value"] for l in lots if l["value"] is not None]
    return {
        "lots": len(lots),
        "with_bids": len(bids),
        "median_bids": st.median(bids) if bids else None,
        "mean_bids": round(st.mean(bids), 2) if bids else None,
        "single_bid_share": round(sum(1 for b in bids if b == 1) / len(bids), 3) if bids else None,
        "two_or_less_share": round(sum(1 for b in bids if b <= 2) / len(bids), 3) if bids else None,
        "with_value": len(vals),
        "value_sum_m": round(sum(vals) / 1e6, 1) if vals else 0,
        "median_value_m": round(st.median(vals) / 1e6, 2) if vals else None,
    }


def load():
    out = []
    for r in csv.DictReader(open(ROOT / "data" / "lots.csv")):
        if r["buyer_country"] != "DEU":
            continue
        if r["result"] != "selec-w":
            continue
        bids = f(r["bids"])
        if bids is None:
            bids = f(r["bids_esubm"])
        if bids is not None and (bids < 1 or bids > 100):
            bids = None
        value = f(r["value"])
        if value is not None and value <= 0:  # Autobahn GmbH masks values as -1
            value = None
        # open procedures only: in restricted and negotiated procedures the buyer may cap the number of invited firms
        competitive = r["procedure"] == "open"
        cpv = (r.get("lot_cpv") or r.get("main_cpv") or "")
        out.append({**r, "bids": bids, "value": value, "lowest": f(r["lowest"]), "highest": f(r["highest"]),
                    "estimate": f(r["estimate"]), "btype": buyer_type(r["buyer"]),
                    "q": quarter(r["pub_date"]), "competitive": competitive, "cpv": cpv,
                    "wtype": work_type((r["lot_title"] or "") + " " + (r["title"] or "")), "year": r["pub_date"][:4], "size": size_class(value)})
    return out


def hhi(shares):
    return round(sum((s * 100) ** 2 for s in shares))


def main():
    lots = load()
    res = {"scope": {"lots_awarded": len(lots), "notices": len({l["pub"] for l in lots}),
                     "first": min(l["pub_date"] for l in lots), "last": max(l["pub_date"] for l in lots)}}
    res["by_buyer_type"] = {bt: summarise([l for l in lots if l["btype"] == bt])
                            for bt in sorted({l["btype"] for l in lots})}
    res["by_nature"] = {n: summarise([l for l in lots if l["nature"] == n]) for n in ("works", "services")}
    allfed = [l for l in lots if l["btype"].startswith("federal motorways")]
    eng = [l for l in allfed if l["nature"] == "services" and l["cpv"].startswith("71")]
    res["federal_services_by_year"] = {y: summarise([l for l in eng if l["year"] == y]) for y in sorted({l["year"] for l in allfed})}
    res["federal_services"] = summarise(eng)
    res["federal_services_all_cpv"] = summarise([l for l in allfed if l["nature"] == "services"])
    fed = [l for l in allfed if l["nature"] == "works"]
    res["federal_works"] = summarise(fed)
    wb_ = [l["bids"] for l in fed if l["bids"] is not None and l["competitive"]]
    sb_ = [l["bids"] for l in eng if l["bids"] is not None and l["competitive"]]
    x1, n1, x2, n2 = sum(b <= 2 for b in wb_), len(wb_), sum(b <= 2 for b in sb_), len(sb_)
    pp = (x1 + x2) / (n1 + n2)
    z = (x2 / n2 - x1 / n1) / math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n2))
    res["two_or_less_test"] = {"works": [x1, n1], "services": [x2, n2], "z": round(z, 2),
                               "p_two_sided": round(math.erfc(abs(z) / math.sqrt(2)), 6)}
    res["procedures_federal"] = {f"{nat} {p}": len([l for l in allfed if l["nature"] == nat and l["procedure"] == p])
                                 for nat in ("works", "services") for p in sorted({l["procedure"] for l in allfed})}
    res["federal_works_by_type"] = {w: summarise([l for l in fed if l["wtype"] == w])
                                    for w in [x[0] for x in WORK_TYPES] + ["other works"]}
    res["federal_works_type_by_year"] = {y: {w: sum(1 for l in fed if l["year"] == y and l["wtype"] == w)
                                             for w in [x[0] for x in WORK_TYPES] + ["other works"]}
                                         for y in sorted({l["year"] for l in fed})}
    res["federal_by_year"] = {y: summarise([l for l in fed if l["year"] == y]) for y in sorted({l["year"] for l in fed})}
    res["federal_by_quarter"] = {q: summarise([l for l in fed if l["q"] == q]) for q in sorted({l["q"] for l in fed})}
    res["all_by_year"] = {y: summarise([l for l in lots if l["year"] == y]) for y in sorted({l["year"] for l in lots})}
    res["federal_by_size"] = {s: summarise([l for l in fed if l["size"] == s]) for s in SIZE_ORDER}
    res["all_by_size"] = {s: summarise([l for l in lots if l["size"] == s]) for s in SIZE_ORDER}
    res["works_by_size_all_buyers"] = {s: summarise([l for l in lots if l["size"] == s and l["nature"] == "works"]) for s in SIZE_ORDER}
    res["federal_works_volume_per_year"] = round(sum(1 for l in fed if l["year"] in ("2024", "2025")) / 2)
    res["federal_by_procedure"] = {p: summarise([l for l in fed if l["procedure"] == p])
                                   for p in sorted({l["procedure"] for l in fed})}

    # Price spread between highest and lowest tender where both are published
    spreads = [l["highest"] / l["lowest"] for l in lots if l["lowest"] and l["highest"] and l["lowest"] > 0
               and (l["bids"] or 0) >= 2]
    res["spread"] = {"n": len(spreads), "median_high_over_low": round(st.median(spreads), 3) if spreads else None}
    ratio = [l["value"] / l["estimate"] for l in lots if l["value"] and l["estimate"] and l["estimate"] > 0
             and l["nature"] == "works" and 0.2 < l["value"] / l["estimate"] < 5]
    res["award_vs_estimate"] = {"n": len(ratio), "median": round(st.median(ratio), 3) if ratio else None,
                                "share_above_estimate": round(sum(1 for x in ratio if x > 1) / len(ratio), 3) if ratio else None}

    # Winners: value shares in federal motorway bridge lots (value known); joint bids split equally
    def shares(sub):
        val, cnt = defaultdict(float), Counter()
        for l in sub:
            names = [n for n in l["winners"].split(" | ") if n]
            gs = sorted({group(n) for n in names}) or ["not published"]
            for g in gs:
                cnt[g] += 1 / len(gs)
                if l["value"]:
                    val[g] += l["value"] / len(gs)
        total_v = sum(val.values())
        total_c = sum(cnt.values())
        rows = [{"group": g, "lots": round(cnt[g], 1), "value_m": round(val[g] / 1e6, 1),
                 "value_share": round(val[g] / total_v, 4) if total_v else None,
                 "count_share": round(cnt[g] / total_c, 4)} for g in cnt]
        rows.sort(key=lambda r: (-r["lots"], -(r["value_m"] or 0)))
        return rows, total_v
    fed_rows, fed_total = shares([l for l in fed if l["wtype"] != "traffic safety, monitoring, checks"])
    res["federal_winners_top"] = fed_rows[:15]
    res["federal_winner_count"] = len(fed_rows)
    vs = [r["value_share"] for r in fed_rows if r["value_share"]]
    res["federal_hhi_value"] = hhi(vs)
    res["federal_top5_value_share"] = round(sum(sorted(vs, reverse=True)[:5]), 3)
    cs = [r["count_share"] for r in fed_rows if r["group"] != "not published"]
    res["federal_top5_count_share"] = round(sum(sorted(cs, reverse=True)[:5]), 3)
    res["federal_hhi_count"] = hhi(cs)
    res["federal_works_winner_published"] = round(sum(1 for l in fed if l["winners"]) / len(fed), 3)
    res["federal_value_total_m"] = round(fed_total / 1e6, 1)
    big = [l for l in fed if l["value"] and l["value"] >= 20e6]
    big_rows, _ = shares(big)
    res["federal_big_winners"] = big_rows[:10]
    res["federal_big_lots"] = len(big)
    all_rows, _ = shares(lots)
    res["all_winners_top"] = all_rows[:15]
    with open(ROOT / "data" / "winners.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(fed_rows[0].keys()))
        w.writeheader()
        w.writerows(fed_rows)
    with open(ROOT / "data" / "lots_scored.csv", "w", newline="") as fh:
        cols = ["pub", "pub_date", "buyer", "btype", "nature", "procedure", "competitive", "wtype", "bids", "value",
                "winners", "title", "lot_title", "seg", "cpv"]
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for l in lots:
            seg = ""
            if l["btype"].startswith("federal motorways") and l["competitive"]:
                seg = ("federal works" if l["nature"] == "works" else
                       "federal services" if l["nature"] == "services" and l["cpv"].startswith("71") else "federal other")
            w.writerow({**l, "seg": seg, "bids": "" if l["bids"] is None else l["bids"]})
    (ROOT / "data" / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps({k: res[k] for k in ("scope", "federal_by_year", "federal_by_size", "spread",
                                          "award_vs_estimate", "federal_hhi_value", "federal_top5_value_share")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
