"""Download missing notice XML with a few parallel workers (reverse order, so it meets fetch_ted.py halfway)."""
import json, pathlib, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parents[1]
XML = ROOT / ".cache" / "ted_xml"
uni = json.loads((ROOT / ".cache" / "universe.json").read_text())
import random; todo = [n["publication-number"] for n in uni]; random.seed(1); random.shuffle(todo)
def get(pn):
    f = XML / f"{pn}.xml"
    if f.exists() and f.stat().st_size > 1000:
        return
    for a in range(4):
        try:
            with urllib.request.urlopen(f"https://ted.europa.eu/en/notice/{pn}/xml", timeout=90) as r:
                data = r.read()
            if not f.exists():
                f.write_bytes(data)
            return
        except Exception:
            time.sleep(3 * (a + 1))
with ThreadPoolExecutor(8) as ex:
    list(ex.map(get, todo))
