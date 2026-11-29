"""Download missing notice XML one at a time; TED answers 429 when hit too fast, so back off and honour Retry-After."""
import json, pathlib, time, urllib.request, urllib.error, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
XML = ROOT / ".cache" / "ted_xml"
uni = json.loads((ROOT / ".cache" / "universe.json").read_text())
todo = [n["publication-number"] for n in uni if not (XML / f"{n['publication-number']}.xml").exists()]
print("todo", len(todo), file=sys.stderr, flush=True)
gap = 0.7
for i, pn in enumerate(todo):
    for attempt in range(8):
        try:
            with urllib.request.urlopen(f"https://ted.europa.eu/en/notice/{pn}/xml", timeout=60) as r:
                (XML / f"{pn}.xml").write_bytes(r.read())
            break
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = float(e.headers.get("Retry-After") or 10)
                gap = min(gap * 1.3, 5)
                time.sleep(wait)
                continue
            break
        except Exception:
            time.sleep(5)
    time.sleep(gap)
    if i % 50 == 0:
        print(i, "gap", round(gap, 2), file=sys.stderr, flush=True)
