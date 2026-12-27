# battery-dispatch

When should a grid battery charge and discharge? This project answers that for one day at a time, with a mixed-integer linear program written in Pyomo and solved with the open-source solver HiGHS.

![Prices, charging and discharging over one day](dispatch.png)

## Run it

```bash
pip install -r requirements.txt
pytest
python backtest.py   # value of a simple forecast compared with perfect foresight
python plot.py       # draws the chart above
```

## The model

Maximise revenue minus wear, for a 10 MW / 20 MWh battery:

| Part | Meaning |
| --- | --- |
| Variables | Charging, discharging, stored energy, and a binary for the direction |
| Energy balance | Losses on the way in and on the way out |
| End level | The day ends with as much energy as it started with |
| Cycle limit | At most 1.5 full cycles per day |
| Wear cost | 5 EUR for every MWh discharged |

**Why the binary is needed:** at negative prices, a plain linear model charges and discharges in the same hour, because burning energy in the losses earns money. A real battery cannot do that.

## What a forecast is worth

A schedule is only as good as the prices it was made with. `backtest.py` plans each day with yesterday's prices and values the plan at today's prices. Results for 30 synthetic days, in EUR:

| Cycles per day | With forecast | Perfect foresight | Captured |
| --- | --- | --- | --- |
| 1.0 | 71,554 | 74,032 | 97% |
| 1.5 | 82,259 | 86,366 | 95% |
| 2.0 | 87,741 | 93,474 | 94% |
| No limit | 86,798 | 93,961 | 92% |

Without a cycle limit the battery trades small spreads that the forecast gets wrong, and earns less than with two cycles.

## Limits

- The prices are synthetic and every day has a similar shape. Real prices vary more, so expect a simple forecast to capture less.
- Only the day-ahead market is modelled: no intraday trading, no balancing services, no grid fees.
- Wear is a fixed cost per MWh. Real ageing also depends on temperature and depth of discharge.

## About this repository

A small demo project on synthetic data, written with the help of an AI assistant. It contains no code or data from an employer or client.

## License

MIT
