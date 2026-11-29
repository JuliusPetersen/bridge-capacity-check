"""Build a 7-slide PDF deck (16:9) from the same data as the page: deck/bridge_market_2027_deck.pdf."""
import html
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_site as B  # noqa: E402
from scenario import scenario  # noqa: E402

ROOT = B.ROOT
R = B.R
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def slide(title, body, n, source=""):
    return (f'<section class="slide"><h2>{title}</h2><div class="body">{body}</div>'
            f'<div class="foot"><span>{html.escape(source)}</span><span>{n}</span></div></section>')


def main():
    import csv
    s = scenario()
    fw, fs = R["federal_works"], R["federal_services"]
    lots = list(csv.DictReader(open(ROOT / "data" / "lots_scored.csv")))
    wb = [float(l["bids"]) for l in lots if l["seg"] == "federal works" and l["bids"]]
    sb = [float(l["bids"]) for l in lots if l["seg"] == "federal services" and l["bids"]]
    yrs = [y for y in R["federal_by_year"] if y >= "2024"]
    by_year = "".join(
        f"<tr><td>{y}</td><td class=num>{R['federal_by_year'][y]['lots']}</td>"
        f"<td class=num>{R['federal_by_year'][y]['median_bids']:g}</td><td class=num>{B.pct(R['federal_by_year'][y]['single_bid_share'])}</td>"
        f"<td class=num>{R['federal_services_by_year'][y]['lots']}</td>"
        f"<td class=num>{(R['federal_services_by_year'][y]['median_bids'] or 0):g}</td>"
        f"<td class=num>{B.pct(R['federal_services_by_year'][y]['two_or_less_share'] or 0)}</td></tr>" for y in yrs)
    slides = [
        slide("German motorway bridges after the 2027 budget: at today's volume engineering, not construction, is the thin market",
              f"<p class=sub>Outside-in commercial due diligence on public data for a buyer of a bridge contractor or engineering firm</p>"
              f"<p class=sub2>{R['scope']['lots_awarded']:,} awarded lots in {R['scope']['notices']:,} EU contract award notices (TED, Nov 2023 to Nov 2026), "
              "federal budget documents of November 2026, an Excel scenario model</p>"
              "<p class=author>Julius Petersen, MSc student at Nova SBE, Lisbon. Independent work sample, 29 November 2026. "
              "Not affiliated with or endorsed by EY-Parthenon or any company named.</p>", 1),
        slide("Germany finishes less than half the motorway bridges it planned, even though bridge money rose",
              f'<div class="two"><div>{B.output_chart()}</div><div class="txt">'
              "<p>Target about 400 structures a year to finish the 4,000 in the core network by 2032. The Bundesrechnungshof now says almost 600.</p>"
              "<p>Spending on motorway engineering structures rose from €1.10 bn in 2020 to €1.45 bn in 2024. The Sondervermögen added €2.42 bn for bridges in 2025.</p>"
              "<p>By area 2024 beat the target (395,000 m²) because large bridges went first. The ministry blames the 2025 drop on the provisional budget.</p></div></div>",
              2, "Drs. 21/2449 (Oct 2025); government answer to MdB Michaelsen (Oct 2026); Bauindustrie Brancheninfo (Jun 2026). *2026 expected."),
        slide(f"Engineering lots draw two bids or fewer more than twice as often as construction lots ({B.pct(fs['two_or_less_share'])} against {B.pct(fw['two_or_less_share'])})",
              f'<div class="two"><div><p class=ct>Federal bridge construction lots ({fw["with_bids"]})</p>{B.bid_hist(wb, "a")}'
              f'<p class=k>{B.pct(fw["single_bid_share"])} single bid, {B.pct(fw["two_or_less_share"])} two or fewer</p></div>'
              f'<div><p class=ct>Federal bridge engineering services lots, CPV 71 ({fs["with_bids"]})</p>{B.bid_hist(sb, "b")}'
              f'<p class=k>{B.pct(fs["single_bid_share"])} single bid, {B.pct(fs["two_or_less_share"])} two or fewer</p></div></div>'
              f"<p class=so>So what: at today's volume of about {R['federal_works_volume_per_year']} federal construction lots a year, building sites do not limit the programme. Design, supervision and checks are the thinner market. Lots of €20 m and more draw fewer bids (median {R['works_by_size_all_buyers']['≥ €20m']['median_bids']:g}, all buyers).</p>",
              3, "TED eForms award notices, buyers Autobahn GmbH and DEGES, open procedures only (in negotiated ones the buyer may cap invitations). Grey = one or two bids. Two-proportion test z = " + f"{R['two_or_less_test']['z']:.1f}" + "."),
        slide("Competition did not thin out while the number of awards changed",
              f'<div class="two"><div><p class=ct>Federal bridge construction lots awarded per quarter</p>{B.quarter_chart()}</div>'
              '<div><table><thead><tr><th>Year</th><th class=num>Works lots</th><th class=num>Median bids</th><th class=num>1 bid</th>'
              '<th class=num>Services lots</th><th class=num>Median bids</th><th class=num>≤ 2 bids</th></tr></thead>'
              f"<tbody>{by_year}</tbody></table>"
              f"<p class=k>2026 to {R['scope']['last']}. TED mainly holds projects above the EU threshold (€5.4 m for works since 2026).</p></div></div>",
              4, "TED eForms award notices, own analysis (analysis/analyze.py)."),
        slide("The 2027 budget moves part of the bridge money onto a borrowing law that is not passed yet",
              f'<div class="two"><div>{B.funding_chart(s)}</div><div class=txt>'
              "<p>Kap. 1201 Autobahn GmbH investment cut by €1.98 bn, all €5.51 bn of its commitment appropriations struck. Loans are meant to replace them (Drs. 21/8868, hearing 23 Nov 2026). The Sondervermögen bridge title may commit €2.45 bn for later years (draft), after €4.62 bn in 2026.</p>"
              f"<p>Base case, law from April 2027: bridge money {B.pct(s['change'])} against 2026, {B.pct(s['secured'])} secured today.</p>"
              f"<p>Replacement builds are {B.pct(s['multi_year_share'])} of federal bridge works lots and need multi-year commitments, so they may wait. Lots that can still be awarded, index 2026 = 100: "
              f"{s['awardable']:.0f} (law in April), {s['awardable_late']:.0f} (September), {s['awardable_none']:.0f} (not in 2027).</p>"
              "<p class=k>Assumptions: 30% of the cut and of the struck commitments is bridges, loans replace them fully once the law is in force. Test them in the workbook.</p></div></div>",
              5, "hib 943/2026; Bundestag 27 Nov 2026; BMV 7 Oct 2026; own scenario (model/bridge_market_2027.xlsx)."),
        slide(f"The market is fragmented: up to {R['federal_winner_count']} groups won federal lots, the top five {B.pct(R['federal_top5_count_share'])}",
              f'<div class="two"><div>{B.winners_table()}</div><div class=txt>'
              "<p>The Autobahn GmbH masks award values (−1), so shares count lots.</p>"
              "<p>Traffic safety and monitoring lots are left out of the ranking. Joint ventures count as their own group.</p>"
              "<p>A buy-and-build case cannot rely on scarce capacity raising prices. It needs its own logic, for example regional density, a bridge specialism or planning-and-build bids.</p></div></div>",
              6, "TED eForms award notices; subsidiaries grouped by name (STRABAG incl. Züblin)."),
        slide("What a buyer should underwrite, and the indicator to watch from January 2027",
              "<div class=two><div class=txt><p><b>Bridge contractor.</b> Underwrite order intake on federal award flow, not on the 8,000 motorway bridge structures that need work in the long run. Check how much of the backlog is replacement builds signed before 2027.</p>"
              "<p><b>Engineering firm.</b> Thinner competition makes price and selection power more plausible. Planning comes first, so a stop in new projects shows here first.</p>"
              f"<p><b>Indicator.</b> Federal bridge construction awards on TED per quarter. Q1 to Q3 2026 averaged {s['q_avg_2026']:.0f}. Near {s['q_stress']:.0f} in the first half of 2027 means the stress case.</p></div>"
              "<div class=txt><p><b>Not validated yet.</b> TED misses most work below the EU threshold. Bid counts measure competition, not margins. The bridge share of the cut is an assumption. "
              "No interviews with contractors, engineering firms or the Autobahn GmbH yet.</p>"
              "<p><b>Next steps.</b> Three to five calls with bid managers and Autobahn GmbH branches on how they read the struck commitments; add below-threshold awards from the national portal; rerun quarterly.</p></div></div>",
              7, "8,000 structures: BMV via VerkehrsRundschau (20 Jul 2026). Page: bridge-capacity-check.bot-pulse.workers.dev · Code and data: github.com/JuliusPetersen/bridge-capacity-check"),
    ]
    css = (ROOT / "analysis" / "deck.css").read_text()
    doc = (f"<!doctype html><html lang=en><head><meta charset=utf-8><style>{css}</style></head><body>"
           '<svg width="0" height="0" style="position:absolute"><defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
           '<rect width="6" height="6" fill="#ffffff"/><line x1="0" y1="0" x2="0" y2="6" stroke="#2a5d8f" stroke-width="3"/></pattern></defs></svg>'
           f"{''.join(slides)}</body></html>")
    out = ROOT / "deck"
    out.mkdir(exist_ok=True)
    src = out / "deck.html"
    src.write_text(doc)
    pdf = out / "bridge_market_2027_deck.pdf"
    subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", src.as_uri()],
                   check=True, capture_output=True)
    print("wrote", pdf)


if __name__ == "__main__":
    main()
