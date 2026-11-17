"""Test the rules engine: every threshold, edge case, and verdict path."""

import math
import pytest
from datetime import datetime, timedelta

from adset_judge.rules import (
    AdSetRow,
    Verdict,
    compute_breakeven_roas,
    judge_ad_set,
    judge_all,
    MIN_DAYS,
    MIN_SPEND,
    MIN_PURCHASES,
    MIN_ATC,
    MIN_DAYS_FOR_SIGNAL,
    SCALE_ROAS_MULTIPLIER,
    RAISE_BUDGET_ROAS_MULTIPLIER,
)


def _make_row(
    spend=100.0,
    purchases=5,
    add_to_carts=10,
    revenue=300.0,
    days=10,
    impressions=5000,
    clicks=200,
    name="Test Ad Set",
    campaign="Test Campaign",
):
    end = datetime(2026, 11, 1)
    start = end - timedelta(days=days - 1)
    return AdSetRow(
        ad_set_name=name,
        campaign_name=campaign,
        spend=spend,
        purchases=purchases,
        add_to_carts=add_to_carts,
        revenue=revenue,
        impressions=impressions,
        clicks=clicks,
        start_date=start,
        end_date=end,
    )


class TestBreakevenRoas:
    def test_sixty_percent_margin(self):
        assert abs(compute_breakeven_roas(0.6) - 1 / 0.6) < 1e-9

    def test_forty_percent_margin(self):
        assert abs(compute_breakeven_roas(0.4) - 2.5) < 1e-9

    def test_hundred_percent_margin(self):
        assert compute_breakeven_roas(1.0) == 1.0

    def test_invalid_zero(self):
        with pytest.raises(ValueError):
            compute_breakeven_roas(0)

    def test_invalid_negative(self):
        with pytest.raises(ValueError):
            compute_breakeven_roas(-0.1)

    def test_invalid_over_one(self):
        with pytest.raises(ValueError):
            compute_breakeven_roas(1.1)


class TestAdSetProperties:
    def test_days_running(self):
        row = _make_row(days=7)
        assert row.days_running == 7

    def test_days_running_single_day(self):
        row = _make_row(days=1)
        assert row.days_running == 1

    def test_aov(self):
        row = _make_row(purchases=4, revenue=200)
        assert row.aov == 50.0

    def test_aov_zero_purchases(self):
        row = _make_row(purchases=0, revenue=0)
        assert row.aov == 0.0

    def test_roas(self):
        row = _make_row(spend=100, revenue=300)
        assert row.roas == 3.0

    def test_roas_zero_spend(self):
        row = _make_row(spend=0, revenue=0)
        assert row.roas == 0.0

    def test_cost_per_purchase(self):
        row = _make_row(spend=100, purchases=5)
        assert row.cost_per_purchase == 20.0

    def test_cost_per_purchase_zero(self):
        row = _make_row(spend=100, purchases=0)
        assert row.cost_per_purchase == float("inf")

    def test_ctr(self):
        row = _make_row(impressions=1000, clicks=30)
        assert abs(row.ctr - 3.0) < 1e-9

    def test_ctr_zero_impressions(self):
        row = _make_row(impressions=0, clicks=0)
        assert row.ctr == 0.0


class TestUntested7DayRule:
    """An ad set with fewer than 7 days is UNTESTED regardless of metrics."""

    def test_6_days_is_untested(self):
        row = _make_row(days=6, spend=200, purchases=10, add_to_carts=20, revenue=1000)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "UNTESTED"
        assert "7 full days" in v.reason

    def test_exactly_7_days_is_not_untested_for_days(self):
        row = _make_row(days=7, spend=200, purchases=10, add_to_carts=20, revenue=1000)
        v = judge_ad_set(row, margin=0.6)
        assert v.action != "UNTESTED"

    def test_1_day_always_untested(self):
        row = _make_row(days=1, spend=500, purchases=20, add_to_carts=30, revenue=5000)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "UNTESTED"


class TestUntestedMinimumSample:
    """Below the minimum thresholds → UNTESTED even after 7+ days."""

    def test_below_min_spend(self):
        row = _make_row(days=10, spend=49.99, purchases=5, add_to_carts=10, revenue=200)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "UNTESTED"
        assert "$49.99 spend" in v.reason

    def test_exactly_min_spend(self):
        row = _make_row(days=10, spend=50.0, purchases=5, add_to_carts=10, revenue=200)
        v = judge_ad_set(row, margin=0.6)
        assert v.action != "UNTESTED"

    def test_below_min_purchases(self):
        row = _make_row(days=10, spend=100, purchases=2, add_to_carts=10, revenue=100)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "UNTESTED"
        assert "2 purchases" in v.reason

    def test_exactly_min_purchases(self):
        row = _make_row(days=10, spend=100, purchases=3, add_to_carts=10, revenue=200)
        v = judge_ad_set(row, margin=0.6)
        assert v.action != "UNTESTED"

    def test_below_min_atc(self):
        row = _make_row(days=10, spend=100, purchases=5, add_to_carts=4, revenue=300)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "UNTESTED"
        assert "4 add-to-carts" in v.reason

    def test_exactly_min_atc(self):
        row = _make_row(days=10, spend=100, purchases=5, add_to_carts=5, revenue=300)
        v = judge_ad_set(row, margin=0.6)
        assert v.action != "UNTESTED"

    def test_multiple_below_thresholds(self):
        row = _make_row(days=10, spend=20, purchases=1, add_to_carts=2, revenue=50)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "UNTESTED"
        assert "spend" in v.reason
        assert "purchases" in v.reason
        assert "add-to-carts" in v.reason


class TestScaleVerdict:
    """ROAS >= 2x break-even → SCALE."""

    def test_scale_at_2x(self):
        be = compute_breakeven_roas(0.6)
        target_roas = be * 2.0
        revenue = target_roas * 100
        row = _make_row(days=10, spend=100, purchases=5, add_to_carts=10, revenue=revenue)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "SCALE"

    def test_scale_above_2x(self):
        row = _make_row(days=10, spend=100, purchases=10, add_to_carts=15, revenue=500)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "SCALE"
        assert "CBO" in v.reason or "aggressively" in v.reason


class TestRaiseBudgetVerdict:
    """ROAS >= 1.3x break-even but < 2x → RAISE BUDGET."""

    def test_raise_budget_at_1_3x(self):
        be = compute_breakeven_roas(0.6)
        target_roas = be * 1.3
        revenue = target_roas * 100
        row = _make_row(days=10, spend=100, purchases=5, add_to_carts=10, revenue=revenue)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "RAISE BUDGET"

    def test_raise_budget_just_below_scale(self):
        be = compute_breakeven_roas(0.6)
        target_roas = be * 1.99
        revenue = target_roas * 100
        row = _make_row(days=10, spend=100, purchases=5, add_to_carts=10, revenue=revenue)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "RAISE BUDGET"


class TestKeepRunningVerdict:
    """ROAS >= break-even but < 1.3x → KEEP RUNNING."""

    def test_keep_at_breakeven(self):
        be = compute_breakeven_roas(0.6)
        revenue = be * 100
        row = _make_row(days=10, spend=100, purchases=5, add_to_carts=10, revenue=revenue)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "KEEP RUNNING"

    def test_keep_just_below_raise(self):
        be = compute_breakeven_roas(0.6)
        target_roas = be * 1.29
        revenue = target_roas * 100
        row = _make_row(days=10, spend=100, purchases=5, add_to_carts=10, revenue=revenue)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "KEEP RUNNING"


class TestKillVerdict:
    """ROAS < break-even after qualifying → KILL."""

    def test_kill_below_breakeven(self):
        row = _make_row(days=10, spend=200, purchases=5, add_to_carts=10, revenue=100)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "KILL"
        assert "Kill the whole ad set" in v.reason

    def test_kill_zero_revenue(self):
        row = _make_row(days=10, spend=100, purchases=3, add_to_carts=5, revenue=0)
        v = judge_ad_set(row, margin=0.6)
        assert v.action == "KILL"

    def test_kill_different_margin(self):
        row = _make_row(days=10, spend=100, purchases=5, add_to_carts=10, revenue=200)
        v40 = judge_ad_set(row, margin=0.4)
        assert v40.action == "KILL"
        v80 = judge_ad_set(row, margin=0.8)
        assert v80.action != "KILL"


class TestBreakevenPerAdSet:
    """Each ad set is judged against its OWN break-even, not a global one."""

    def test_different_margins_different_verdicts(self):
        row = _make_row(days=10, spend=100, purchases=5, add_to_carts=10, revenue=200)
        v_low = judge_ad_set(row, margin=0.4)
        v_high = judge_ad_set(row, margin=0.8)
        assert v_low.breakeven_roas > v_high.breakeven_roas


class TestJudgeAll:
    """judge_all processes a list of ad sets."""

    def test_returns_list(self):
        rows = [_make_row(name=f"Set {i}") for i in range(3)]
        verdicts = judge_all(rows, margin=0.6)
        assert len(verdicts) == 3
        assert all(isinstance(v, Verdict) for v in verdicts)

    def test_empty_input(self):
        assert judge_all([], margin=0.6) == []


class TestVerdictFields:
    """Every verdict carries all the numbers."""

    def test_all_fields_populated(self):
        row = _make_row(days=10, spend=100, purchases=5, add_to_carts=10, revenue=300)
        v = judge_ad_set(row, margin=0.6)
        assert v.ad_set_name == "Test Ad Set"
        assert v.campaign_name == "Test Campaign"
        assert v.spend == 100.0
        assert v.purchases == 5
        assert v.add_to_carts == 10
        assert v.roas == 3.0
        assert v.days_running == 10
        assert v.aov == 60.0
        assert v.revenue == 300.0
        assert isinstance(v.reason, str) and len(v.reason) > 0
