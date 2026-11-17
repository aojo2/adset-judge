"""
Rules engine for ad set verdicts.

Encodes a real DTC operator playbook:
- Judge at ad SET level, never individual ads
- 7 full days before any verdict
- Minimum sample before calling anything a "winner"
- Each ad set judged against its OWN break-even ROAS
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import List, Optional


MIN_DAYS = 7
MIN_SPEND = 50.0
MIN_PURCHASES = 3
MIN_ATC = 5
MIN_DAYS_FOR_SIGNAL = 3

SCALE_ROAS_MULTIPLIER = 2.0
RAISE_BUDGET_ROAS_MULTIPLIER = 1.3


@dataclass
class AdSetRow:
    """One row from a Meta Ads Manager export, aggregated to ad-set level."""

    ad_set_name: str
    campaign_name: str
    spend: float
    purchases: int
    add_to_carts: int
    revenue: float
    impressions: int
    clicks: int
    start_date: datetime
    end_date: datetime

    @property
    def days_running(self) -> int:
        delta = self.end_date - self.start_date
        return delta.days + 1

    @property
    def aov(self) -> float:
        if self.purchases == 0:
            return 0.0
        return self.revenue / self.purchases

    @property
    def roas(self) -> float:
        if self.spend == 0:
            return 0.0
        return self.revenue / self.spend

    @property
    def cost_per_purchase(self) -> float:
        if self.purchases == 0:
            return float("inf")
        return self.spend / self.purchases

    @property
    def ctr(self) -> float:
        if self.impressions == 0:
            return 0.0
        return (self.clicks / self.impressions) * 100


@dataclass
class Verdict:
    """The decision for one ad set."""

    ad_set_name: str
    campaign_name: str
    action: str  # UNTESTED, KILL, KEEP RUNNING, RAISE BUDGET, SCALE
    reason: str
    spend: float
    roas: float
    breakeven_roas: float
    days_running: int
    purchases: int
    add_to_carts: int
    cost_per_purchase: float
    aov: float
    revenue: float


def compute_breakeven_roas(margin: float) -> float:
    """Break-even ROAS = 1 / gross_margin. A 60% margin means you need 1.67 ROAS to break even."""
    if margin <= 0 or margin > 1:
        raise ValueError(f"Margin must be between 0 (exclusive) and 1 (inclusive), got {margin}")
    return 1.0 / margin


def judge_ad_set(row: AdSetRow, margin: float) -> Verdict:
    """
    Apply the full rules engine to one ad set and return a verdict.

    Rules applied in order:
    1. Not enough days → UNTESTED (need 7 full days)
    2. Below minimum sample thresholds → UNTESTED (micro-signal)
    3. Above 2x break-even ROAS → SCALE
    4. Above 1.3x break-even ROAS → RAISE BUDGET
    5. Above break-even ROAS → KEEP RUNNING
    6. Below break-even ROAS → KILL
    """
    be_roas = compute_breakeven_roas(margin)

    base = dict(
        ad_set_name=row.ad_set_name,
        campaign_name=row.campaign_name,
        spend=row.spend,
        roas=row.roas,
        breakeven_roas=be_roas,
        days_running=row.days_running,
        purchases=row.purchases,
        add_to_carts=row.add_to_carts,
        cost_per_purchase=row.cost_per_purchase,
        aov=row.aov,
        revenue=row.revenue,
    )

    if row.days_running < MIN_DAYS:
        return Verdict(
            action="UNTESTED",
            reason=f"Only {row.days_running} days running — need {MIN_DAYS} full days before any call.",
            **base,
        )

    below_sample = []
    if row.spend < MIN_SPEND:
        below_sample.append(f"${row.spend:.2f} spend (need ${MIN_SPEND})")
    if row.purchases < MIN_PURCHASES:
        below_sample.append(f"{row.purchases} purchases (need {MIN_PURCHASES})")
    if row.days_running < MIN_DAYS_FOR_SIGNAL:
        below_sample.append(f"{row.days_running} days (need {MIN_DAYS_FOR_SIGNAL})")
    if row.add_to_carts < MIN_ATC:
        below_sample.append(f"{row.add_to_carts} add-to-carts (need {MIN_ATC})")

    if below_sample:
        return Verdict(
            action="UNTESTED",
            reason=f"Micro-signal — {'; '.join(below_sample)}.",
            **base,
        )

    if row.roas >= be_roas * SCALE_ROAS_MULTIPLIER:
        return Verdict(
            action="SCALE",
            reason=(
                f"ROAS {row.roas:.2f} is {row.roas / be_roas:.1f}x break-even ({be_roas:.2f}). "
                f"Duplicate into CBO or raise budget aggressively."
            ),
            **base,
        )

    if row.roas >= be_roas * RAISE_BUDGET_ROAS_MULTIPLIER:
        return Verdict(
            action="RAISE BUDGET",
            reason=(
                f"ROAS {row.roas:.2f} is {row.roas / be_roas:.1f}x break-even ({be_roas:.2f}). "
                f"Profitable — increase daily budget 20-30%."
            ),
            **base,
        )

    if row.roas >= be_roas:
        return Verdict(
            action="KEEP RUNNING",
            reason=(
                f"ROAS {row.roas:.2f} is at or above break-even ({be_roas:.2f}). "
                f"Covers costs — let it run and collect more data."
            ),
            **base,
        )

    return Verdict(
        action="KILL",
        reason=(
            f"ROAS {row.roas:.2f} is below break-even ({be_roas:.2f}) after "
            f"{row.days_running} days and ${row.spend:.2f} spend. Kill the whole ad set."
        ),
        **base,
    )


def judge_all(rows: List[AdSetRow], margin: float) -> List[Verdict]:
    """Judge every ad set in the export."""
    return [judge_ad_set(row, margin) for row in rows]
