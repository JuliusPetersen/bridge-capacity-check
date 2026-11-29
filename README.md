# Bridge market check

Who sets the pace on German motorway bridges, the builders or the flow of awards? And what does the 2027 federal budget mean for a buyer of a bridge contractor or an engineering firm?

Live page: https://bridge-capacity-check.bot-pulse.workers.dev · Deck: `deck/bridge_market_2027_deck.pdf` · Workbook: `model/bridge_market_2027.xlsx`

## What it finds
- Germany wants about 400 motorway bridge structures modernised a year and finished about 170 in 2026.
- In open procedures of the Autobahn GmbH and DEGES, 13% of bridge construction lots drew two bids or fewer (median 5 bids, 292 lots). For engineering services on the same bridges (CPV 71) it was 32% (median 3, 200 lots). The difference is far from chance (two-proportion z = 5.0). At today's volume of about 95 federal construction lots a year, builders are not the thin market; design, supervision and checks are. Lots of €20 m and more draw fewer bids (median 3 across all buyers), and bid counts say nothing about capacity at 400 structures a year.
- Competition per construction lot stayed in the same range in 2024, 2025 and 2026 while the number of awards moved.
- The 2027 budget cut Autobahn GmbH investment by €1.98 bn and struck all €5.51 bn of its commitment appropriations. Loans under a law that is not passed yet are meant to replace them. The Sondervermögen bridge title may commit €2.45 bn for later years in the 2027 draft, after €4.62 bn in 2026. In my base case bridge money falls 13% against 2026, and new replacement builds (52% of federal bridge construction lots) may wait for the law.
- Up to 148 contractor groups won federal bridge construction lots (joint ventures counted on their own); the top five won 24%.

The full argument, charts and limits are on the page.

## How the idea changed
I started from EY-Parthenon's study Digitale Straße Deutschland (August 2026), which says the state has enough money for roads and needs better steering. The open question for an investor was the supply side. My first comparison of construction and engineering lots used every procedure with a call for competition and showed engineering at a median of 3 bids. Checking the procedure types showed that in negotiated procedures the buyer can cap the number of invited firms, which pushes engineering down by design. I switched the comparison to open procedures only. The gap shrank but stayed large.

## Data and method
- `analysis/fetch_ted.py` queries the TED search API for German contract award notices (eForms, from 1 Nov 2023) with a bridge works code (CPV 45221) and for Autobahn GmbH notices whose title names a bridge, and downloads each notice's XML. TED answers HTTP 429 when asked too fast, so `analysis/fetch_api_fields.py` gets the same eForms fields for the rest through the search API.
- `analysis/parse_ted.py` reads per lot: tenders received (BT-759), procedure, contract type, winners, value. It prefers the XML; for multi-lot notices from the API it keeps bid counts but drops winners and values that cannot be tied to a lot.
- `analysis/analyze.py` keeps German buyers and awarded lots, groups buyers and contractors, and computes the tables in `data/results.json`.
- `analysis/scenario.py` mirrors the workbook's scenario sheet; `analysis/build_workbook.py`, `build_site.py` and `build_deck.py` build the outputs.
- Budget figures come from Bundestag documents of November 2026 (`data/funding.csv`), bridge output from government answers (`data/bridge_output.csv`).

Run:
```
python3 analysis/fetch_ted.py && python3 analysis/fetch_api_fields.py
python3 analysis/parse_ted.py && python3 analysis/analyze.py
PYTHONPATH=<path with openpyxl and formulas> python3 analysis/build_workbook.py
python3 analysis/build_site.py && python3 analysis/build_deck.py
python3 tests/test_core.py
```

## Not validated yet
- TED mainly holds projects above the EU threshold (€5.4 m for works since 2026). Most smaller repairs and municipal work are missing.
- The Autobahn GmbH masks award values (−1), so federal shares count lots, not euros.
- The bridge share of the 2027 cut (30%) is an assumption; the workbook lets you test 0% to 50%.
- Bid counts measure competition, not margins.
- No interviews with contractors, engineering firms or the Autobahn GmbH yet.

## What exists already
GranTender, Auftragsatlas and Sell to State publish counts of bids and winners for German bridge or civil works across all buyers. I found no work that compares construction and engineering lots for federal bridges in open procedures and links the award flow to the 2027 budget (19 searches, log in research/novelty_log.md).

## Sources
TED (EU Publications Office); Bundestag Drucksache 21/2449 and 21/8868, hib 943/2026, text archive 27 Nov 2026; Bundesrat Drucksache 592/26; BMV press release 093/2026; Wissenschaftliche Dienste WD 5-3000-092/26; HDB Branchen-Report 2026 Brücken- und Tunnelbau; BASt Brückenstatistik 03/2026; EY press release of 14 Aug 2026 on Digitale Straße Deutschland. Dates and exact claims are on the page.

Built with Claude Code as the tool for data work and code.

Independent work sample by [Julius Petersen](https://www.linkedin.com/in/julius-petersen-is), MSc student at Nova SBE, Lisbon. Not affiliated with or endorsed by EY-Parthenon, the Autobahn GmbH or any company named. Award data from TED, reused under the EU Publications Office's reuse policy.
