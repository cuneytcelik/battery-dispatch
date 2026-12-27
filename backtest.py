"""How much of the possible profit is left when the schedule is based on a forecast?"""
import random

from battery import Battery, profit_of, solve

# Typical summer shape: cheap or negative at noon, expensive in the evening.
SHAPE = [62, 58, 55, 54, 56, 68, 84, 92, 70, 42, 18, 2,
         -8, -12, -4, 16, 44, 82, 118, 134, 121, 98, 80, 70]


def make_days(n, seed=1):
    rng = random.Random(seed)
    days = []
    for _ in range(n):
        level = rng.uniform(-15, 15)
        stretch = rng.uniform(0.6, 1.4)
        days.append([(p - 60) * stretch + 60 + level + rng.gauss(0, 6) for p in SHAPE])
    return days


def backtest(days, battery=Battery()):
    """Forecast each day with the day before and compare with perfect foresight."""
    achieved = possible = 0.0
    for yesterday, today in zip(days, days[1:]):
        _, plan = solve(yesterday, battery)
        achieved += profit_of(plan, today, battery)
        possible += solve(today, battery)[0]
    return achieved, possible


if __name__ == "__main__":
    days = make_days(31)
    print(f"{'cycles/day':>10} {'forecast':>10} {'perfect':>10} {'captured':>9}")
    for cycles in (1.0, 1.5, 2.0, None):
        a, p = backtest(days, Battery(max_cycles=cycles))
        print(f"{cycles or 'no limit':>10} {a:>10,.0f} {p:>10,.0f} {a / p:>9.0%}")
