"""Build site/index.html from data/results.json, data/funding.csv and the workbook scenario.

All numbers on the page come from these files; tests/test_page_numbers.py checks the page against them.
"""
import csv
import html
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from scenario import scenario  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "data" / "results.json").read_text())
OUT = [r for r in csv.DictReader(open(ROOT / "data" / "bridge_output.csv"))]


def pct(x, d=0):
    return f"{x * 100:.{d}f}%".replace("-", "−")


def n(x):
    return f"{x:,.0f}"


def m(x):
    return f"€{x / 1000:.2f} bn" if x >= 1000 else f"€{x:,.0f} m"


# ---------------------------------------------------------------- charts (inline SVG, tokens via CSS vars)
def bid_hist(lots_bids, label_id):
    """Share of lots by number of bids, 1 to 9 and 10+."""
    counts = [0] * 10
    for b in lots_bids:
        counts[min(int(b), 10) - 1] += 1
    total = sum(counts) or 1
    shares = [c / total for c in counts]
    W, H, l, b, t = 340, 190, 34, 30, 14
    bw = (W - l - 6) / 10
    y = lambda v: t + (H - t - b) * (1 - v / 0.35)
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="{label_id}">']
    for v in (0, 0.1, 0.2, 0.3):
        out.append(f'<line class="grid" x1="{l}" x2="{W - 6}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        out.append(f'<text class="tick" x="{l - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{int(v * 100)}%</text>')
    for i, s in enumerate(shares):
        x = l + i * bw + 2
        h = y(0) - y(s)
        lab = "10+" if i == 9 else str(i + 1)
        tip = f"{lab} bid{'s' if i else ''}: {pct(s)} of lots ({counts[i]})"
        if h > 0:
            out.append(f'<path class="bar{" low" if i < 2 else ""}" d="{bar_path(x, y(s), bw - 4, h)}"><title>{tip}</title></path>')
        out.append(f'<text class="tick" x="{x + (bw - 4) / 2:.1f}" y="{H - 12}" text-anchor="middle">{lab}</text>')
    out.append(f'<text class="tick" x="{W - 6}" y="{H}" text-anchor="end">bids per lot</text>')
    out.append("</svg>")
    return "".join(out)


def bar_path(x, ytop, w, h, r=4):
    """Column with 4px rounded top, square at the baseline."""
    r = min(r, h, w / 2)
    yb = ytop + h
    return (f"M{x:.1f} {yb:.1f} L{x:.1f} {ytop + r:.1f} Q{x:.1f} {ytop:.1f} {x + r:.1f} {ytop:.1f} "
            f"L{x + w - r:.1f} {ytop:.1f} Q{x + w:.1f} {ytop:.1f} {x + w:.1f} {ytop + r:.1f} L{x + w:.1f} {yb:.1f} Z")


def output_chart():
    rows = [r for r in OUT if r["kind"] == "ist"] + [r for r in OUT if r["kind"] == "forecast_oct2026"]
    W, H, l, b, t = 640, 230, 40, 30, 16
    n_ = len(rows)
    bw = (W - l - 90) / n_
    y = lambda v: t + (H - t - b) * (1 - v / 450)
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="out-title">']
    for v in (0, 100, 200, 300, 400):
        out.append(f'<line class="grid" x1="{l}" x2="{W - 90}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        out.append(f'<text class="tick" x="{l - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    for i, r in enumerate(rows):
        v = int(r["structures"])
        x = l + i * bw + bw * 0.25
        w = min(24, bw * 0.5)
        x = l + i * bw + (bw - w) / 2
        cls = "bar" if r["kind"] == "ist" else "bar est"
        lab = r["year"] + ("*" if r["kind"] != "ist" else "")
        out.append(f'<path class="{cls}" d="{bar_path(x, y(v), w, y(0) - y(v))}"><title>{lab}: {v} sub-structures</title></path>')
        out.append(f'<text class="val" x="{x + w / 2:.1f}" y="{y(v) - 6:.1f}" text-anchor="middle">{v}</text>')
        out.append(f'<text class="tick" x="{x + w / 2:.1f}" y="{H - 10}" text-anchor="middle">{lab}</text>')
    out.append(f'<line class="target" x1="{l}" x2="{W - 90}" y1="{y(400):.1f}" y2="{y(400):.1f}"/>')
    out.append(f'<text class="val" x="{W - 86}" y="{y(400) + 4:.1f}">target 400</text>')
    out.append(f'<line class="target brh" x1="{l}" x2="{W - 90}" y1="{y(400):.1f}" y2="{y(400):.1f}" opacity="0"/>')
    out.append("</svg>")
    return "".join(out)


def funding_chart(s):
    """Two stacked columns: 2026 and 2027 bridge money, secured vs depending on the borrowing law."""
    W, H, l, b, t = 640, 250, 46, 30, 18
    y = lambda v: t + (H - t - b) * (1 - v / 4500)
    cols = [("2026", s["y2026_svik"], s["y2026_kap"], 0), ("2027 base", s["y2027_svik"], 0, s["y2027_loans"])]
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="fund-title">']
    for v in (0, 1000, 2000, 3000, 4000):
        out.append(f'<line class="grid" x1="{l}" x2="{W - 220}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        out.append(f'<text class="tick" x="{l - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{v // 1000 if v else 0}{"bn" if v else ""}</text>')
    for i, (lab, svik, kap, loans) in enumerate(cols):
        x = l + 60 + i * 160
        w = 24
        base = 0
        segs = [("seg-a", svik, "Sondervermögen, in the budget law"), ("seg-b", kap, "Kap. 1201 bridge part, assumed 30% of the cut"),
                ("seg-c", loans, "Autobahn GmbH loans, needs the new law")]
        top_seg = max(i for i, sg in enumerate(segs) if sg[1] > 0)
        for j, (cls, v, name) in enumerate(segs):
            if v <= 0:
                continue
            y0, y1 = y(base), y(base + v)
            gap = 2 if base > 0 else 0
            if j == top_seg:
                out.append(f'<path class="{cls}" d="{bar_path(x, y1, w, y0 - y1 - gap)}"><title>{lab}: {name} {m(v)}</title></path>')
            else:
                out.append(f'<rect class="{cls}" x="{x}" y="{y1:.1f}" width="{w}" height="{max(0, y0 - y1 - gap):.1f}"><title>{lab}: {name} {m(v)}</title></rect>')
            base += v
        out.append(f'<text class="val" x="{x + w / 2}" y="{y(base) - 6:.1f}" text-anchor="middle">{m(base)}</text>')
        out.append(f'<text class="tick" x="{x + w / 2}" y="{H - 10}" text-anchor="middle">{lab}</text>')
    lx = W - 200
    for k, (cls, name) in enumerate((("seg-a", "Sondervermögen"), ("seg-b", "Kap. 1201 part (assumed)"),
                                     ("seg-c", "loans, need new law"))):
        yy = t + 10 + k * 22
        out.append(f'<rect class="{cls}" x="{lx}" y="{yy - 9}" width="10" height="10" rx="2"/>')
        out.append(f'<text class="tick" x="{lx + 16}" y="{yy}">{name}</text>')
    out.append("</svg>")
    return "".join(out)


def quarter_chart():
    q = R["federal_by_quarter"]
    keys = [k for k in q if k >= "2024Q1"]
    W, H, l, b, t = 640, 200, 34, 30, 16
    mx = max(q[k]["lots"] for k in keys) or 1
    top = ((mx // 10) + 1) * 10
    bw = (W - l - 10) / len(keys)
    y = lambda v: t + (H - t - b) * (1 - v / top)
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="q-title">']
    for v in range(0, top + 1, max(5, top // 4 // 5 * 5)):
        out.append(f'<line class="grid" x1="{l}" x2="{W - 10}" y1="{y(v):.1f}" y2="{y(v):.1f}"/>')
        out.append(f'<text class="tick" x="{l - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{v}</text>')
    for i, k in enumerate(keys):
        v = q[k]["lots"]
        w = min(24, bw * 0.6)
        x = l + i * bw + (bw - w) / 2
        partial = k == R["scope"]["last"][:4] + "Q" + str((int(R["scope"]["last"][5:7]) - 1) // 3 + 1)
        if v:
            out.append(f'<path class="bar{" est" if partial else ""}" d="{bar_path(x, y(v), w, y(0) - y(v))}"><title>{k}{" (to " + R["scope"]["last"] + ")" if partial else ""}: {v} federal bridge works lots awarded</title></path>')
        if k.endswith("Q1"):
            out.append(f'<text class="tick" x="{x}" y="{H - 10}">{k[:4]}</text>')
    out.append("</svg>")
    return "".join(out)


def winners_table():
    rows = R["federal_winners_top"][:10]
    trs = "".join(f"<tr><td>{html.escape(r['group'])}</td><td class=num>{r['lots']:g}</td><td class=num>{pct(r['count_share'], 1)}</td></tr>"
                  for r in rows)
    return ("<table><caption>Winners of federal motorway bridge works lots, Nov 2023 to Nov 2026, by number of lots</caption>"
            "<thead><tr><th scope=col>Contractor group</th><th scope=col class=num>Lots</th><th scope=col class=num>Share</th></tr></thead>"
            f"<tbody>{trs}</tbody></table>")


def main():
    lots = [l for l in csv.DictReader(open(ROOT / "data" / "lots_scored.csv"))]
    works_b = [float(l["bids"]) for l in lots if l["seg"] == "federal works" and l["bids"]]
    serv_b = [float(l["bids"]) for l in lots if l["seg"] == "federal services" and l["bids"]]
    s = scenario()
    fw, fs = R["federal_works"], R["federal_services"]
    t = (ROOT / "analysis" / "page_template.html").read_text()
    repl = {
        "{{WORKS_MEDIAN}}": f"{fw['median_bids']:g}",
        "{{WORKS_SINGLE}}": pct(fw["single_bid_share"]),
        "{{WORKS_TWO}}": pct(fw["two_or_less_share"]),
        "{{WORKS_N}}": n(fw["with_bids"]),
        "{{SERV_MEDIAN}}": f"{fs['median_bids']:g}",
        "{{SERV_SINGLE}}": pct(fs["single_bid_share"]),
        "{{SERV_TWO}}": pct(fs["two_or_less_share"]),
        "{{SERV_N}}": n(fs["with_bids"]),
        "{{LOTS_ALL}}": n(R["scope"]["lots_awarded"]),
        "{{NOTICES_ALL}}": n(R["scope"]["notices"]),
        "{{GROUPS}}": n(R["federal_winner_count"]),
        "{{TOP5}}": pct(R["federal_top5_count_share"]),
        "{{MULTI_SHARE}}": pct(s["multi_year_share"]),
        "{{CHANGE_BASE}}": pct(s["change"]),
        "{{SECURED_BASE}}": pct(s["secured"]),
        "{{AWARDABLE_BASE}}": f"{s['awardable']:.0f}",
        "{{AWARDABLE_LATE}}": f"{s['awardable_late']:.0f}",
        "{{AWARDABLE_NONE}}": f"{s['awardable_none']:.0f}",
        "{{CHANGE_NONE}}": pct(s["change_none"]),
        "{{HIST_WORKS}}": bid_hist(works_b, "hw-title"),
        "{{HIST_SERV}}": bid_hist(serv_b, "hs-title"),
        "{{OUTPUT_CHART}}": output_chart(),
        "{{FUND_CHART}}": funding_chart(s),
        "{{Q_CHART}}": quarter_chart(),
        "{{WINNERS}}": winners_table(),
        "{{SERV_ALL_TWO}}": pct(R["federal_services_all_cpv"]["two_or_less_share"]),
        "{{VOL}}": str(R["federal_works_volume_per_year"]),
        "{{BIG_MEDIAN}}": f"{R['works_by_size_all_buyers']['≥ €20m']['median_bids']:g}",
        "{{BIG_N}}": str(R["works_by_size_all_buyers"]["≥ €20m"]["with_bids"]),
        "{{AWARD_EST}}": pct(R["award_vs_estimate"]["median"]),
        "{{AWARD_EST_N}}": str(R["award_vs_estimate"]["n"]),
        "{{Z}}": f"{R['two_or_less_test']['z']:.1f}",
        "{{LAST}}": R["scope"]["last"],
        "{{Q_AVG_2026}}": f"{s['q_avg_2026']:.0f}",
        "{{Q_STRESS}}": f"{s['q_stress']:.0f}",
    }
    for k, v in repl.items():
        t = t.replace(k, v)
    missing = [k for k in repl if k in t]
    if "{{" in t:
        sys.exit("unfilled placeholder: " + t[t.index("{{"):t.index("{{") + 30])
    (ROOT / "site" / "index.html").write_text(t)
    print("wrote site/index.html", missing)


if __name__ == "__main__":
    main()
