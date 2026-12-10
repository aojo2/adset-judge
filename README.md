# adset-judge

A Python CLI that reads a Meta Ads Manager CSV export and decides **kill / keep running / raise budget / scale** for every ad set — using the same rules a real DTC media buyer follows daily.

**Demo video (3:24):** [Watch it here](https://drive.google.com/file/d/1UKaRtoRyqegTqKMi2rmGex1r03WkQ2f0/view)

## Why this exists

Running paid ads on Meta means judging dozens of ad sets every week: which ones deserve more budget, which ones are bleeding money, and which ones haven't earned a verdict yet. Most operators make these calls by gut or by staring at spreadsheets.

`adset-judge` encodes the full decision playbook into a rules engine — the same rules I use to run Meta ad tests for DTC brands. Feed it an export, set your margin, and get a clean verdict for every ad set in seconds.

## Tech stack

- **Python 3.10+** (standard library + pandas for CSV parsing, pytest for tests)
- Rules engine with configurable margin and break-even ROAS per ad set
- Static HTML report generator (no JavaScript dependencies)
- Synthetic data generator for demos and testing

## Setup

```bash
git clone https://github.com/aojo2/adset-judge.git
cd adset-judge
pip install -r requirements.txt
```

## Usage

### Generate sample data

```bash
python generate_sample.py              # writes sample_export.csv (12 ad sets)
python generate_sample.py -n 25        # 25 ad sets
python generate_sample.py -o demo.csv  # custom filename
```

### Run the judge

```bash
python -m adset_judge report sample_export.csv --margin 0.6
```

`--margin` is your gross margin as a decimal. A 60% margin means break-even ROAS = 1 / 0.6 = 1.67x.

This prints a terminal table and writes an HTML report:

```
======================================
AD SET JUDGE — VERDICTS
======================================
Ad Set                              Verdict            ROAS  BE ROAS     Spend      CPA  Purch  Days
----------------------------------------------------------------------------------------------------
Recipe / How-To — Carousel          SCALE              4.73     1.67   $202.70   $25.34      8    21
Founder Story TSL — Carousel        RAISE BUDGET       2.65     1.67   $300.22   $23.09     13    10
Challenge / 30-Day — Video          KILL               1.46     1.67    $66.79   $22.26      3    14
Lifestyle Montage — Static          KILL               0.71     1.67   $352.40  $117.47      3     7
Objection Handler — Carousel        UNTESTED           4.30     1.67   $329.44   $25.34     13     6
...
```

### Custom HTML output path

```bash
python -m adset_judge report export.csv --margin 0.55 --html my_report.html
```

## The rules

These aren't arbitrary thresholds — they come from running real ad accounts:

1. **Judge at ad set (concept) level**, never individual ads. One concept = one verdict.
2. **Wait 7 full days** before making any call. Meta's algorithm needs time to optimize delivery.
3. **Minimum sample before any "winner" call**: $50 spent AND 3 purchases AND 3 days of data AND 5 add-to-carts. Below that = "untested / micro-signal."
4. **Each ad set judged against its OWN break-even ROAS**, computed from the margin you provide: `break-even ROAS = 1 / gross_margin`.
5. **Verdicts**:
   - **SCALE** — ROAS ≥ 2× break-even. Duplicate into a CBO campaign or raise budget aggressively.
   - **RAISE BUDGET** — ROAS ≥ 1.3× break-even. Profitable, increase daily budget 20–30%.
   - **KEEP RUNNING** — ROAS ≥ break-even. Covers costs, collect more data.
   - **KILL** — ROAS below break-even after enough time and spend. Kill the whole ad set.
   - **UNTESTED** — Not enough data yet (days, spend, purchases, or add-to-carts below minimum).

## Sample HTML report

![HTML report screenshot](sample_report_screenshot.png)

The report shows summary stats (total spend, revenue, overall ROAS, break-even ROAS), color-coded verdict badges, and a full table with the reason behind every call.

## Running tests

```bash
python -m pytest tests/ -v
```

The test suite covers every rule edge case:

- 7-day waiting period (6 days → untested, 7 days → eligible)
- Each minimum threshold at the boundary ($49.99 vs $50 spend, 2 vs 3 purchases, 4 vs 5 ATCs)
- All four verdict paths (SCALE, RAISE BUDGET, KEEP RUNNING, KILL) with exact ROAS boundaries
- Break-even calculation for different margins
- Multiple-failure micro-signal detection
- Verdict field completeness

```
======================== 39 passed in 0.11s =========================
```

## Features

- **Flexible CSV parsing** — handles multiple Meta export column-name formats (e.g. "Amount spent (USD)" or "amount_spent")
- **Automatic aggregation** — if the export has per-ad rows, they're summed up to the ad-set level
- **Multiple date formats** — YYYY-MM-DD, MM/DD/YYYY, and others
- **Clean HTML report** — responsive, no JavaScript, works in any browser
- **Synthetic data generator** — realistic fake data with controllable seed for reproducible demos
- **Configurable margin** — your products' margin drives the entire decision tree

## Challenge / lesson learned

The hardest part wasn't the rules themselves — it was handling the variety of CSV formats Meta exports. Column names change between "Amount spent (USD)" and "Amount Spent (USD)" depending on the export settings, dates come in different formats, and some exports break out individual ads while others aggregate to the ad-set level. The parser had to normalize all of this before the rules engine could do its job.

The bigger lesson: encoding "operator knowledge" into code forces you to be precise about rules you normally apply by feel. Writing the minimum-sample thresholds as explicit constants (not just "I need to see enough data") made the whole system testable and consistent.
