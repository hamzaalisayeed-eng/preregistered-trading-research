import math

import numpy as np
import pytest

from researchkit import break_even as be


def test_cost_bp_mnq_stress_matches_relval_report():
    # relval/s1 report: MNQ STRESS $2.22 -> 0.9829 bp; implied avg price ~11,290
    assert be.cost_bp(2.22, 11290.0, 2.0) == pytest.approx(0.9832, abs=2e-3)
    # hand: 2.22 / (20000*2) * 1e4 = 0.555
    assert be.cost_bp(2.22, 20000.0, 2.0) == pytest.approx(0.555, abs=1e-9)


def test_required_ic_hand_case_and_relval_value():
    # hand: cost 0.9829 bp, sigma 6.1207 bp -> 0.9829/(6.1207*0.797885) = 0.2013 (relval B1 row)
    ic = 0.9829 / (6.1207 * be.SQRT_2_OVER_PI)
    assert ic == pytest.approx(0.2013, abs=1e-3)
    r = be.break_even(instrument="MNQ", cost_usd=2.22, point_value=2.0, price=11290.0,
                      sigma_bp=6.1207, trades_per_year=1000)
    assert r.required_ic == pytest.approx(0.2013, abs=2e-3)
    assert r.required_edge_usd == 2.22
    assert r.required_edge_bp == pytest.approx(r.cost_bp)


def test_required_hit_rate_symmetric_and_payoff():
    # cost 1 bp, loss 10 bp, symmetric: 0.5*(1+0.1) = 0.55
    assert be.required_hit_rate(1.0, 10.0) == pytest.approx(0.55)
    # payoff 2: (1.1)/3
    assert be.required_hit_rate(1.0, 10.0, 2.0) == pytest.approx(1.1 / 3.0)
    assert math.isnan(be.required_hit_rate(1.0, 0.0))


def test_adjusted_t_values_and_monotone():
    assert be.adjusted_t(1) == pytest.approx(1.95996, abs=1e-4)
    assert be.adjusted_t(10) == pytest.approx(2.8070, abs=1e-3)
    ts = [be.adjusted_t(m) for m in (1, 5, 50, 500, 50000)]
    assert ts == sorted(ts) and len(set(ts)) == len(ts)


def test_trades_for_t_hand_case_and_monotone():
    # edge 1 bp, sigma 10 bp, t=2 -> (2*10/1)^2 = 400
    assert be.trades_for_t(1.0, 10.0, 2.0) == pytest.approx(400.0)
    assert be.trades_for_t(2.0, 10.0) < be.trades_for_t(1.0, 10.0)
    assert be.trades_for_t(1.0, 20.0) > be.trades_for_t(1.0, 10.0)
    assert math.isinf(be.trades_for_t(0.0, 10.0))


def test_monotonicity_in_cost_and_vol():
    base = dict(instrument="MNQ", point_value=2.0, price=15000.0, trades_per_year=500)
    a = be.break_even(cost_usd=1.72, sigma_bp=20.0, **base)
    b = be.break_even(cost_usd=2.22, sigma_bp=20.0, **base)
    c = be.break_even(cost_usd=2.22, sigma_bp=40.0, **base)
    assert a.required_ic < b.required_ic
    assert c.required_ic < b.required_ic
    assert a.required_hit_rate < b.required_hit_rate
    assert c.required_hit_rate < b.required_hit_rate


def test_zero_vol_edge_case():
    r = be.break_even(instrument="MNQ", cost_usd=2.22, point_value=2.0, price=15000.0,
                      sigma_bp=0.0, trades_per_year=100)
    assert math.isinf(r.required_ic)
    assert math.isnan(r.required_hit_rate)
    assert any(h.startswith("KILL-hint") for h in r.verdict_hints)


def test_quantile_scale():
    assert be.quantile_scale(None) == pytest.approx(be.SQRT_2_OVER_PI)
    # top 20% of |z|: 2*phi(1.2816)/0.2 = 1.755
    assert be.quantile_scale(0.2) == pytest.approx(1.755, abs=2e-3)
    assert be.quantile_scale(0.1) > be.quantile_scale(0.2) > be.quantile_scale(0.5)
    with pytest.raises(ValueError):
        be.quantile_scale(0.0)


def test_horizon_vol_bp_known_series():
    # alternating +-1bp 1-minute log returns -> 1-min std about 1 bp
    rng = np.random.default_rng(1)
    rets = rng.choice([-1e-4, 1e-4], size=20000)
    closes = 10000 * np.exp(np.cumsum(rets))
    v1 = be.horizon_vol_bp(closes, 1)
    v30 = be.horizon_vol_bp(closes, 30)
    assert v1 == pytest.approx(1.0, abs=0.05)
    assert v30 == pytest.approx(1.0 * math.sqrt(30), rel=0.1)
    assert math.isnan(be.horizon_vol_bp([1.0, 2.0], 30))


def test_verdict_hints_ladder():
    kill = be.break_even(instrument="MES", cost_usd=3.72, point_value=5.0, price=3600.0,
                         sigma_bp=5.0, trades_per_year=8000)
    assert kill.verdict_hints[0].startswith("KILL-hint")
    go = be.break_even(instrument="MNQ", cost_usd=2.22, point_value=2.0, price=15000.0,
                       sigma_bp=90.0, trades_per_year=130)
    assert go.verdict_hints[0].startswith("GO-hint")


def test_multiple_testing_lengthens_years():
    a = be.break_even(instrument="MNQ", cost_usd=2.22, point_value=2.0, price=15000.0,
                      sigma_bp=30.0, trades_per_year=200, variants=1)
    b = be.break_even(instrument="MNQ", cost_usd=2.22, point_value=2.0, price=15000.0,
                      sigma_bp=30.0, trades_per_year=200, variants=1000)
    assert b.years_for_adjusted_t > a.years_for_adjusted_t
    assert b.adjusted_t > a.adjusted_t
