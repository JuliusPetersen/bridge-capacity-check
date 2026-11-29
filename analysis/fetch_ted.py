"""Collect German bridge-works contract award notices from TED (EU Official Journal S series).

Universe:
  A) any German buyer, contract award notice (eForms, can-standard), CPV in the 45221 bridge family
  B) Autobahn GmbH award notices whose title names a bridge (Brücke, BW, Überführung, ...)
Window: 1 Nov 2023 (eForms mandatory) to today.

Search results are cached in .cache/ted_search_*.json, notice XML in .cache/ted_xml/.
TED API docs: https://docs.ted.europa.eu/api/latest/search.html (open, no key).
"""
import json
import pathlib
import re
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache"
XML_DIR = CACHE / "ted_xml"
XML_DIR.mkdir(parents=True, exist_ok=True)
API = "https://api.ted.europa.eu/v3/notices/search"
BRIDGE_CPV = ("45221000 45221100 45221110 45221111 45221112 45221113 45221114 "
              "45221115 45221117 45221118 45221119 45221120 45221121 45221122")
FIELDS = ["publication-number", "publication-date", "notice-title", "buyer-name",
          "classification-cpv", "place-of-performance"]
BRIDGE_WORDS = re.compile(
    r"br(ü|ue)cke|\bbw\b|\bbwe?\b|überf(ü|ue)hrung|unterf(ü|ue)hrung|talbr|ersatzneubau|"
    r"bauwerk|viadukt|steg\b", re.I)


def post(body):
    req = urllib.request.Request(API, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # network hiccup or rate limit
            time.sleep(3 * (attempt + 1))
            last = e
    raise last


def search_all(name, query):
    out = CACHE / f"ted_search_{name}.json"
    if out.exists():
        return json.loads(out.read_text())
    notices, token = [], None
    while True:
        body = {"query": query, "fields": FIELDS, "limit": 250,
                "paginationMode": "ITERATION"}
        if token:
            body["iterationNextToken"] = token
        d = post(body)
        notices += d.get("notices", [])
        token = d.get("iterationNextToken")
        print(name, len(notices), "of", d.get("totalNoticeCount"), file=sys.stderr)
        if not token or not d.get("notices"):
            break
    for n in notices:
        n.pop("links", None)
    out.write_text(json.dumps(notices, ensure_ascii=False))
    return notices


def title_de(n):
    t = n.get("notice-title") or {}
    return t.get("deu") or t.get("eng") or next(iter(t.values()), "")


def main():
    a = search_all("de_bridge_cpv",
                   f"buyer-country=DEU AND classification-cpv IN ({BRIDGE_CPV}) "
                   "AND notice-type=can-standard AND publication-date>=20231101")
    b = search_all("autobahn_all",
                   'buyer-name~"Autobahn" AND notice-type=can-standard '
                   "AND publication-date>=20231101")
    b_bridge = [n for n in b if BRIDGE_WORDS.search(title_de(n))]
    seen, universe = set(), []
    for src, rows in (("cpv", a), ("autobahn_title", b_bridge)):
        for n in rows:
            pn = n["publication-number"]
            if pn in seen:
                continue
            seen.add(pn)
            n["_source"] = src
            universe.append(n)
    (CACHE / "universe.json").write_text(json.dumps(universe, ensure_ascii=False))
    print("universe", len(universe), "cpv", len(a), "autobahn bridge titles", len(b_bridge),
          file=sys.stderr)
    for i, n in enumerate(universe):
        pn = n["publication-number"]
        f = XML_DIR / f"{pn}.xml"
        if f.exists() and f.stat().st_size > 1000:
            continue
        url = f"https://ted.europa.eu/en/notice/{pn}/xml"
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url, timeout=60) as r:
                    f.write_bytes(r.read())
                break
            except Exception:
                time.sleep(3 * (attempt + 1))
        time.sleep(0.25)
        if i % 100 == 0:
            print("xml", i, file=sys.stderr)


if __name__ == "__main__":
    main()
