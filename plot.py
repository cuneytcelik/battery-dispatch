"""Draw one optimised day to dispatch.png."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from backtest import make_days
from battery import solve

day = make_days(1)[0]
_, plan = solve(day)
hours = range(24)
fig, (top, bottom) = plt.subplots(2, 1, figsize=(8, 5), sharex=True, layout="constrained")
top.step(hours, day, where="mid", color="#334155")
top.axhline(0, color="#cbd5e1", lw=1, zorder=0)
top.set_ylabel("Price (EUR/MWh)")
bottom.bar(hours, [s["discharge_mw"] for s in plan], color="#0f766e", label="Discharge")
bottom.bar(hours, [-s["charge_mw"] for s in plan], color="#f59e0b", label="Charge")
bottom.plot(hours, [s["soc_mwh"] for s in plan], color="#334155", label="Stored energy (MWh)")
bottom.axhline(0, color="#cbd5e1", lw=1, zorder=0)
bottom.set_ylabel("MW / MWh")
bottom.set_xlabel("Hour of the day")
bottom.legend(frameon=False, ncols=3, loc="upper center", bbox_to_anchor=(0.5, 1.16))
for ax in (top, bottom):
    ax.spines[["top", "right"]].set_visible(False)
fig.savefig("dispatch.png", dpi=130)
