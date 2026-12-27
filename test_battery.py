import pytest

from backtest import backtest, make_days
from battery import Battery, build_model, profit_of, solve

LOSSLESS = Battery(power_mw=1, energy_mwh=1, charge_efficiency=1, discharge_efficiency=1,
                   start_soc=0, max_cycles=None, wear_cost_eur_mwh=0)


def test_buys_low_and_sells_high():
    profit, plan = solve([10, 50], LOSSLESS)
    assert profit == pytest.approx(40)
    assert plan[0]["charge_mw"] == pytest.approx(1)
    assert plan[1]["discharge_mw"] == pytest.approx(1)


def test_does_nothing_when_the_spread_is_below_the_losses():
    b = Battery(max_cycles=None, wear_cost_eur_mwh=0, charge_efficiency=0.9, discharge_efficiency=0.9)
    profit, _ = solve([50, 55, 50, 55], b)   # 10% spread, 19% losses
    assert profit == pytest.approx(0, abs=1e-6)


def test_never_charges_and_discharges_together_at_negative_prices():
    _, plan = solve([-50, -80, -60, 20], Battery(max_cycles=None))
    assert all(min(s["charge_mw"], s["discharge_mw"]) < 1e-6 for s in plan)


def test_respects_limits_on_a_random_day():
    b = Battery()
    _, plan = solve(make_days(1)[0], b)
    assert all(-1e-6 <= s["soc_mwh"] <= b.energy_mwh + 1e-6 for s in plan)
    assert plan[-1]["soc_mwh"] == pytest.approx(b.start_soc * b.energy_mwh)
    used = sum(s["discharge_mw"] for s in plan) / b.discharge_efficiency
    assert used <= b.max_cycles * b.energy_mwh + 1e-4


def test_wear_cost_reduces_trading():
    day = make_days(1)[0]
    def sold(cost):
        _, plan = solve(day, Battery(max_cycles=None, wear_cost_eur_mwh=cost))
        return sum(s["discharge_mw"] for s in plan)
    assert sold(60) < sold(0)


def test_quarter_hours_give_the_same_profit_as_hours_for_flat_prices():
    day = make_days(1)[0]
    hourly, _ = solve(day)
    quarterly, _ = solve([p for p in day for _ in range(4)], hours=0.25)
    assert quarterly >= hourly - 1e-3
    assert quarterly == pytest.approx(hourly, rel=0.02)


def test_profit_of_matches_the_objective():
    day = make_days(1)[0]
    profit, plan = solve(day)
    assert profit_of(plan, day) == pytest.approx(profit, abs=0.01)


def test_a_forecast_never_beats_perfect_foresight():
    achieved, possible = backtest(make_days(6))
    assert achieved <= possible


def test_model_size():
    m = build_model([1.0] * 24, Battery())
    assert m.nvariables() == 4 * 24
