"""Terminal table and static HTML report for ad set verdicts."""

from __future__ import annotations

import html
from typing import List

from .rules import Verdict


ACTION_COLORS = {
    "KILL": "#dc3545",
    "KEEP RUNNING": "#ffc107",
    "RAISE BUDGET": "#198754",
    "SCALE": "#0d6efd",
    "UNTESTED": "#6c757d",
}

ACTION_ORDER = ["SCALE", "RAISE BUDGET", "KEEP RUNNING", "KILL", "UNTESTED"]


def render_terminal_table(verdicts: List[Verdict]) -> None:
    """Print a formatted table to stdout."""
    sorted_v = sorted(verdicts, key=lambda v: ACTION_ORDER.index(v.action) if v.action in ACTION_ORDER else 99)

    hdr = f"{'Ad Set':<35} {'Verdict':<15} {'ROAS':>7} {'BE ROAS':>8} {'Spend':>9} {'CPA':>8} {'Purch':>6} {'Days':>5}"
    print("\n" + "=" * len(hdr))
    print("AD SET JUDGE — VERDICTS")
    print("=" * len(hdr))
    print(hdr)
    print("-" * len(hdr))

    for v in sorted_v:
        name = v.ad_set_name[:34]
        cpa = f"${v.cost_per_purchase:.2f}" if v.cost_per_purchase < float("inf") else "—"
        print(
            f"{name:<35} {v.action:<15} {v.roas:>7.2f} {v.breakeven_roas:>8.2f} "
            f"{'$' + f'{v.spend:.2f}':>9} {cpa:>8} {v.purchases:>6} {v.days_running:>5}"
        )

    print("-" * len(hdr))

    counts = {}
    for v in sorted_v:
        counts[v.action] = counts.get(v.action, 0) + 1
    summary_parts = [f"{a}: {counts.get(a, 0)}" for a in ACTION_ORDER if counts.get(a, 0)]
    print(f"Total: {len(verdicts)} ad sets — {', '.join(summary_parts)}\n")

    for v in sorted_v:
        print(f"  [{v.action}] {v.ad_set_name}")
        print(f"    {v.reason}")
        print()


def render_html_report(verdicts: List[Verdict], output_path: str, margin: float) -> None:
    """Write a clean static HTML report file."""
    sorted_v = sorted(verdicts, key=lambda v: ACTION_ORDER.index(v.action) if v.action in ACTION_ORDER else 99)

    counts = {}
    for v in sorted_v:
        counts[v.action] = counts.get(v.action, 0) + 1

    total_spend = sum(v.spend for v in verdicts)
    total_revenue = sum(v.revenue for v in verdicts)
    overall_roas = total_revenue / total_spend if total_spend > 0 else 0

    rows_html = ""
    for v in sorted_v:
        color = ACTION_COLORS.get(v.action, "#333")
        cpa = f"${v.cost_per_purchase:.2f}" if v.cost_per_purchase < float("inf") else "—"
        rows_html += f"""
        <tr>
            <td>{html.escape(v.ad_set_name)}</td>
            <td>{html.escape(v.campaign_name)}</td>
            <td><span class="badge" style="background:{color}">{v.action}</span></td>
            <td class="num">{v.roas:.2f}</td>
            <td class="num">{v.breakeven_roas:.2f}</td>
            <td class="num">${v.spend:,.2f}</td>
            <td class="num">${v.revenue:,.2f}</td>
            <td class="num">{cpa}</td>
            <td class="num">{v.purchases}</td>
            <td class="num">{v.add_to_carts}</td>
            <td class="num">{v.days_running}</td>
            <td class="reason">{html.escape(v.reason)}</td>
        </tr>"""

    summary_badges = ""
    for action in ACTION_ORDER:
        c = counts.get(action, 0)
        if c > 0:
            color = ACTION_COLORS.get(action, "#333")
            summary_badges += f'<span class="stat-badge" style="background:{color}">{action}: {c}</span> '

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Ad Set Judge — Report</title>
<style>
  :root {{
    --bg: #f8f9fa;
    --card: #ffffff;
    --text: #212529;
    --muted: #6c757d;
    --border: #dee2e6;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
    padding: 2rem 1rem;
  }}
  .container {{ max-width: 1200px; margin: 0 auto; }}
  h1 {{ font-size: 1.75rem; margin-bottom: 0.25rem; }}
  .subtitle {{ color: var(--muted); margin-bottom: 1.5rem; }}
  .stats {{
    display: flex;
    gap: 1rem;
    flex-wrap: wrap;
    margin-bottom: 1.5rem;
  }}
  .stat-card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1rem 1.25rem;
    flex: 1;
    min-width: 150px;
  }}
  .stat-card .label {{ font-size: 0.8rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.05em; }}
  .stat-card .value {{ font-size: 1.5rem; font-weight: 700; }}
  .verdicts-row {{
    margin-bottom: 1.5rem;
    display: flex;
    gap: 0.5rem;
    flex-wrap: wrap;
    align-items: center;
  }}
  .stat-badge {{
    display: inline-block;
    color: #fff;
    font-size: 0.85rem;
    font-weight: 600;
    padding: 0.3rem 0.75rem;
    border-radius: 4px;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow: hidden;
    font-size: 0.875rem;
  }}
  th {{
    background: #343a40;
    color: #fff;
    text-align: left;
    padding: 0.6rem 0.75rem;
    font-weight: 600;
    white-space: nowrap;
  }}
  td {{
    padding: 0.5rem 0.75rem;
    border-top: 1px solid var(--border);
    vertical-align: top;
  }}
  tr:hover {{ background: #f1f3f5; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .reason {{ font-size: 0.8rem; color: var(--muted); max-width: 280px; }}
  .badge {{
    display: inline-block;
    color: #fff;
    font-size: 0.75rem;
    font-weight: 700;
    padding: 0.2rem 0.5rem;
    border-radius: 3px;
    white-space: nowrap;
  }}
  footer {{
    text-align: center;
    color: var(--muted);
    font-size: 0.8rem;
    margin-top: 2rem;
  }}
  @media (max-width: 768px) {{
    table {{ font-size: 0.75rem; }}
    .stat-card {{ min-width: 120px; }}
    td, th {{ padding: 0.4rem 0.5rem; }}
  }}
</style>
</head>
<body>
<div class="container">
  <h1>Ad Set Judge</h1>
  <p class="subtitle">Kill / Keep / Scale verdicts — Margin: {margin:.0%}</p>

  <div class="stats">
    <div class="stat-card">
      <div class="label">Ad Sets</div>
      <div class="value">{len(verdicts)}</div>
    </div>
    <div class="stat-card">
      <div class="label">Total Spend</div>
      <div class="value">${total_spend:,.2f}</div>
    </div>
    <div class="stat-card">
      <div class="label">Total Revenue</div>
      <div class="value">${total_revenue:,.2f}</div>
    </div>
    <div class="stat-card">
      <div class="label">Overall ROAS</div>
      <div class="value">{overall_roas:.2f}x</div>
    </div>
    <div class="stat-card">
      <div class="label">Break-even ROAS</div>
      <div class="value">{1/margin:.2f}x</div>
    </div>
  </div>

  <div class="verdicts-row">
    {summary_badges}
  </div>

  <table>
    <thead>
      <tr>
        <th>Ad Set</th>
        <th>Campaign</th>
        <th>Verdict</th>
        <th>ROAS</th>
        <th>BE ROAS</th>
        <th>Spend</th>
        <th>Revenue</th>
        <th>CPA</th>
        <th>Purchases</th>
        <th>ATCs</th>
        <th>Days</th>
        <th>Reason</th>
      </tr>
    </thead>
    <tbody>
      {rows_html}
    </tbody>
  </table>

  <footer>
    Generated by adset-judge &middot; Synthetic data only
  </footer>
</div>
</body>
</html>"""

    with open(output_path, "w") as f:
        f.write(page)
