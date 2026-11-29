"""TED rate-limits per-notice XML downloads (HTTP 429). The search API returns the same eForms fields in pages
of 250, so this script fetches them for the whole universe. parse_ted.py prefers the XML where it exists."""
import json, pathlib, sys, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache"
API = "https://api.ted.europa.eu/v3/notices/search"
FIELDS = ["publication-number", "publication-date", "buyer-name", "buyer-country", "notice-title", "BT-105-Procedure",
          "BT-23-Lot", "BT-21-Lot", "BT-137-Lot", "BT-142-LotResult", "BT-13713-LotResult", "BT-759-LotResult",
          "BT-760-LotResult", "winner-name", "BT-720-Tender", "BT-262-Lot"]
sys.path.insert(0, str(ROOT / "analysis"))
from fetch_ted import BRIDGE_CPV  # noqa: E402
QUERIES = {
    "cpv": f"buyer-country=DEU AND classification-cpv IN ({BRIDGE_CPV}) AND notice-type=can-standard AND publication-date>=20231101",
    "autobahn": 'buyer-name~"Autobahn" AND notice-type=can-standard AND publication-date>=20231101',
}
out = {}
for name, q in QUERIES.items():
    token = None
    while True:
        body = {"query": q, "fields": FIELDS, "limit": 250, "paginationMode": "ITERATION"}
        if token:
            body["iterationNextToken"] = token
        req = urllib.request.Request(API, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        for a in range(6):
            try:
                with urllib.request.urlopen(req, timeout=90) as r:
                    d = json.load(r)
                break
            except Exception:
                time.sleep(10 * (a + 1))
        for n in d.get("notices", []):
            n.pop("links", None)
            out[n["publication-number"]] = n
        token = d.get("iterationNextToken")
        print(name, len(out), file=sys.stderr)
        if not token or not d.get("notices"):
            break
        time.sleep(2)
(CACHE / "api_fields.json").write_text(json.dumps(out, ensure_ascii=False))
print("notices", len(out))
