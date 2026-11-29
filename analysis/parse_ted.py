"""Parse cached TED eForms award notices into one row per lot result.

Output: data/lots.csv (one row per lot result) and data/notices.csv (one row per notice).
Fields follow the eForms business terms:
  BT-759 received submissions (code "tenders"), BT-720 tender value, BT-710/711 lowest and
  highest tender, BT-27 estimated value, BT-142 winner chosen, BT-105 procedure type.
Notices published before eForms (old TED schema) are skipped and counted.
"""
import csv
import json
import pathlib
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
XML_DIR = ROOT / ".cache" / "ted_xml"
OUT = ROOT / "data"


def local(tag):
    return tag.rsplit("}", 1)[-1]


def children(el, name):
    return [c for c in el if local(c.tag) == name]


def child(el, name):
    for c in el:
        if local(c.tag) == name:
            return c
    return None


def path(el, *names):
    for n in names:
        if el is None:
            return None
        el = child(el, n)
    return el


def text(el, *names):
    e = path(el, *names)
    return e.text.strip() if e is not None and e.text else None


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def find_all(el, name):
    return [e for e in el.iter() if local(e.tag) == name]


def parse(file):
    root = ET.parse(file).getroot()
    if local(root.tag) != "ContractAwardNotice":
        return None, []
    pn = file.stem
    ext = None
    for e in root.iter():
        if local(e.tag) == "EformsExtension" and child(e, "NoticeResult") is not None:
            ext = e
            break
    if ext is None:
        return None, []
    orgs = {}
    for o in find_all(ext, "Organization"):
        comp = child(o, "Company")
        if comp is None:
            continue
        oid = text(comp, "PartyIdentification", "ID")
        orgs[oid] = {
            "name": text(comp, "PartyName", "Name"),
            "nuts": text(comp, "PostalAddress", "CountrySubentityCode"),
            "country": text(comp, "PostalAddress", "Country", "IdentificationCode"),
            "size": text(o, "CompanySizeCode"),
        }
    nres = child(ext, "NoticeResult")
    parties = {}
    for tp in children(nres, "TenderingParty"):  # direct children hold the members; others are references
        tid = text(tp, "ID")
        members = [text(t, "ID") for t in children(tp, "Tenderer")]
        parties[tid] = members
    tenders = {}
    for lt in children(nres, "LotTender"):
        tenders[text(lt, "ID")] = {
            "value": num(text(lt, "LegalMonetaryTotal", "PayableAmount")),
            "party": text(lt, "TenderingParty", "ID"),
            "lot": text(lt, "TenderLot", "ID"),
        }
    buyer_id = text(root, "ContractingParty", "Party", "PartyIdentification", "ID")
    buyer = orgs.get(buyer_id, {})
    proc = text(root, "TenderingProcess", "ProcedureCode")
    title = text(root, "ProcurementProject", "Name")
    main_cpv = text(root, "ProcurementProject", "MainCommodityClassification",
                    "ItemClassificationCode")
    pub_date = None
    for e in ext.iter():
        if local(e.tag) == "PublicationDate":
            pub_date = e.text[:10]
    lots_meta = {}
    for lot in children(root, "ProcurementProjectLot"):
        lid = text(lot, "ID")
        pp = child(lot, "ProcurementProject")
        lots_meta[lid] = {
            "lot_title": text(pp, "Name"),
            "estimate": num(text(pp, "RequestedTenderTotal", "EstimatedOverallContractAmount")),
            "lot_cpv": text(pp, "MainCommodityClassification", "ItemClassificationCode"),
            "lot_nuts": text(pp, "RealizedLocation", "Address", "CountrySubentityCode"),
            "nature": text(pp, "ProcurementTypeCode"),
        }
    notice_total = num(text(nres, "TotalAmount"))
    rows = []
    for lr in find_all(ext, "LotResult"):
        lot_id = text(lr, "TenderLot", "ID")
        stats = {}
        for st in children(lr, "ReceivedSubmissionsStatistics"):
            stats[text(st, "StatisticsCode")] = num(text(st, "StatisticsNumeric"))
        lot_tenders = [tenders.get(text(t, "ID"), {}) for t in children(lr, "LotTender")]
        winners, value = [], 0.0
        has_value = False
        for t in lot_tenders:
            if t.get("value") is not None:
                value += t["value"]
                has_value = True
            for m in parties.get(t.get("party"), []):
                o = orgs.get(m, {})
                winners.append(o.get("name") or "")
        win_orgs = [orgs.get(m, {}) for t in lot_tenders for m in parties.get(t.get("party"), [])]
        meta = lots_meta.get(lot_id, {})
        rows.append({
            "pub": pn,
            "pub_date": pub_date,
            "buyer": buyer.get("name"),
            "buyer_nuts": buyer.get("nuts"),
            "buyer_country": buyer.get("country"),
            "procedure": proc,
            "title": title,
            "main_cpv": main_cpv,
            "lot": lot_id,
            "lot_title": meta.get("lot_title"),
            "lot_cpv": meta.get("lot_cpv"),
            "nature": meta.get("nature") or text(root, "ProcurementProject", "ProcurementTypeCode"),
            "lot_nuts": meta.get("lot_nuts"),
            "result": text(lr, "TenderResultCode"),
            "bids": stats.get("tenders"),
            "bids_esubm": stats.get("t-esubm"),
            "bids_sme": stats.get("t-sme"),
            "bids_foreign": (stats.get("t-oth-eea") or 0) + (stats.get("t-no-eea") or 0)
            if ("t-oth-eea" in stats or "t-no-eea" in stats) else None,
            "lowest": num(text(lr, "LowerTenderAmount")),
            "highest": num(text(lr, "HigherTenderAmount")),
            "value": value if has_value else None,
            "estimate": meta.get("estimate"),
            "winners": " | ".join(w for w in winners if w),
            "winner_sizes": " | ".join(o.get("size") or "" for o in win_orgs),
            "winner_countries": " | ".join(o.get("country") or "" for o in win_orgs),
            "notice_total": notice_total,
            "via": "xml",
        })
    notice = {"pub": pn, "pub_date": pub_date, "buyer": buyer.get("name"),
              "procedure": proc, "title": title, "main_cpv": main_cpv,
              "lots": len(rows), "notice_total": notice_total}
    return notice, rows


def api_rows(pn, n):
    """Rows from the search API's eForms fields, for notices whose XML TED would not serve (HTTP 429).
    Statistics come as one flat list per notice; a new lot result starts at each 'tenders' code."""
    def first(v):
        if isinstance(v, dict):
            v = v.get("deu") or next(iter(v.values()), [])
        if isinstance(v, list):
            return v[0] if v else None
        return v
    codes, nums = n.get("BT-760-LotResult") or [], n.get("BT-759-LotResult") or []
    blocks, cur = [], None
    for c, v in zip(codes, nums):
        if c == "tenders" or cur is None:
            cur = {}
            blocks.append(cur)
        cur[c] = num(v)
    results = n.get("BT-142-LotResult") or []
    lot_ids = n.get("BT-13713-LotResult") or []
    k = max(len(results), len(blocks), 1)
    winners = n.get("winner-name") or {}
    winners = winners.get("deu") or next(iter(winners.values()), []) if isinstance(winners, dict) else winners
    values = [num(v) for v in (n.get("BT-720-Tender") or [])]
    natures = n.get("BT-23-Lot") or []
    titles = n.get("BT-21-Lot") or {}
    titles = titles.get("deu") or next(iter(titles.values()), []) if isinstance(titles, dict) else titles
    buyer = first(n.get("buyer-name"))
    country = first(n.get("buyer-country"))
    title = n.get("notice-title") or {}
    title = title.get("deu") or next(iter(title.values()), "") if isinstance(title, dict) else title
    rows = []
    for i in range(k):
        st = blocks[i] if i < len(blocks) else {}
        rows.append({
            "pub": pn, "pub_date": (n.get("publication-date") or "")[:10], "buyer": buyer, "buyer_nuts": None,
            "buyer_country": country, "procedure": first(n.get("BT-105-Procedure")),
            "title": title.split(" – ", 2)[-1] if title else None, "main_cpv": first(n.get("BT-262-Lot")),
            "lot": lot_ids[i] if i < len(lot_ids) else None,
            "lot_title": titles[i] if i < len(titles) else None, "lot_cpv": None,
            "nature": natures[i] if i < len(natures) else first(natures), "lot_nuts": None,
            "result": results[i] if i < len(results) else first(results),
            "bids": st.get("tenders"), "bids_esubm": st.get("t-esubm"), "bids_sme": st.get("t-sme"),
            "bids_foreign": None, "lowest": None, "highest": None,
            # values and winners cannot be tied to lots in multi-lot notices; keep them only for single-lot notices
            "value": (values[0] if values and k == 1 else None),
            "estimate": None,
            "winners": " | ".join(winners) if k == 1 else "",
            "winner_sizes": "", "winner_countries": "", "notice_total": None, "via": "api",
        })
    return rows


def main():
    universe = {n["publication-number"]: n for n in
                json.loads((ROOT / ".cache" / "universe.json").read_text())}
    api_file = ROOT / ".cache" / "api_fields.json"
    api = json.loads(api_file.read_text()) if api_file.exists() else {}
    notices, lots, skipped = [], [], 0
    for pn, meta in sorted(universe.items()):
        f = XML_DIR / f"{pn}.xml"
        if not f.exists():
            a = api.get(pn)
            if a is None:
                skipped += 1
                continue
            rows = api_rows(pn, a)
            for r in rows:
                r["source"] = meta.get("_source")
            notices.append({"pub": pn, "pub_date": rows[0]["pub_date"], "buyer": rows[0]["buyer"],
                            "procedure": rows[0]["procedure"], "title": rows[0]["title"], "main_cpv": rows[0]["main_cpv"],
                            "lots": len(rows), "notice_total": None, "source": meta.get("_source")})
            lots += rows
            continue
        try:
            n, rows = parse(f)
        except ET.ParseError:
            skipped += 1
            continue
        if n is None:
            skipped += 1
            continue
        n["source"] = meta.get("_source")
        for r in rows:
            r["source"] = meta.get("_source")
        notices.append(n)
        lots += rows
    OUT.mkdir(exist_ok=True)
    for name, rows in (("notices", notices), ("lots", lots)):
        with open(OUT / f"{name}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print(f"notices {len(notices)} lots {len(lots)} skipped {skipped}", file=sys.stderr)


if __name__ == "__main__":
    main()
