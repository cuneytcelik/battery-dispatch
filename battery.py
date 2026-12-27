"""Day-ahead dispatch of a grid battery as a mixed-integer linear program."""
from dataclasses import dataclass

import pyomo.environ as pyo


@dataclass(frozen=True)
class Battery:
    power_mw: float = 10.0
    energy_mwh: float = 20.0
    charge_efficiency: float = 0.94
    discharge_efficiency: float = 0.94
    start_soc: float = 0.5            # share of energy_mwh, also required at the end
    max_cycles: float | None = 1.5    # full cycles over the horizon, None = no limit
    wear_cost_eur_mwh: float = 5.0    # paid per MWh discharged


def build_model(prices, battery, hours=1.0):
    """Maximise market revenue minus wear. prices: EUR/MWh, one value per time step."""
    m = pyo.ConcreteModel()
    m.T = pyo.RangeSet(0, len(prices) - 1)
    m.charge = pyo.Var(m.T, bounds=(0, battery.power_mw))
    m.discharge = pyo.Var(m.T, bounds=(0, battery.power_mw))
    m.soc = pyo.Var(m.T, bounds=(0, battery.energy_mwh))
    m.is_charging = pyo.Var(m.T, domain=pyo.Binary)

    start = battery.start_soc * battery.energy_mwh

    @m.Constraint(m.T)
    def balance(m, t):
        before = start if t == 0 else m.soc[t - 1]
        return m.soc[t] == before + hours * (
            battery.charge_efficiency * m.charge[t]
            - m.discharge[t] / battery.discharge_efficiency
        )

    # Without the binary, negative prices make it pay to charge and
    # discharge in the same hour and burn energy in the losses.
    @m.Constraint(m.T)
    def charge_only_if_charging(m, t):
        return m.charge[t] <= battery.power_mw * m.is_charging[t]

    @m.Constraint(m.T)
    def discharge_only_if_not(m, t):
        return m.discharge[t] <= battery.power_mw * (1 - m.is_charging[t])

    m.end_level = pyo.Constraint(expr=m.soc[m.T.last()] == start)

    if battery.max_cycles is not None:
        m.cycle_limit = pyo.Constraint(
            expr=hours * sum(m.discharge[t] for t in m.T) / battery.discharge_efficiency
            <= battery.max_cycles * battery.energy_mwh
        )

    m.profit = pyo.Objective(
        expr=hours * sum(
            prices[t] * (m.discharge[t] - m.charge[t])
            - battery.wear_cost_eur_mwh * m.discharge[t]
            for t in m.T
        ),
        sense=pyo.maximize,
    )
    return m


def solve(prices, battery=Battery(), hours=1.0):
    """Return the profit in EUR and the schedule as a list of dicts."""
    m = build_model(prices, battery, hours)
    result = pyo.SolverFactory("appsi_highs").solve(m)
    pyo.assert_optimal_termination(result)
    schedule = [
        {
            "step": t,
            "price": prices[t],
            "charge_mw": round(pyo.value(m.charge[t]), 6),
            "discharge_mw": round(pyo.value(m.discharge[t]), 6),
            "soc_mwh": round(pyo.value(m.soc[t]), 6),
        }
        for t in m.T
    ]
    return pyo.value(m.profit), schedule


def profit_of(schedule, prices, battery=Battery(), hours=1.0):
    """Value a fixed schedule at other prices, for example the ones that really occurred."""
    return hours * sum(
        p * (s["discharge_mw"] - s["charge_mw"])
        - battery.wear_cost_eur_mwh * s["discharge_mw"]
        for p, s in zip(prices, schedule, strict=True)
    )
