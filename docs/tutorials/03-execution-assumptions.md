# Tutorial 3 — Execution assumptions: what a bracket must win, and what one cost number misses

*Two backtest assumptions checked against committed numbers in about five minutes, offline,
with nothing to install.*

**You will:** compute the win rate a take-profit/stop-loss bracket needs just to break even after
costs, and see why two brackets with the same reward-to-risk ratio need very different win
rates; then take the single cost figure a parameter sweep charges every trade and compare it
with the cost of the trades a dip-buying strategy actually took, using this base's archived
paper-trading log. Last, what neither check covers: a stop does not bound an overnight gap.
**You need:** `git` and Python 3.11+. No packages, no network, no keys.
**Studies:** [the F179 break-even table](../research/F179_breakeven_table.md),
[the F242 cost model](../research/F242_cost_model_point_estimate.md) with its correction in
[F245](../research/F245_bracket_nonfill_root_cause.md), and
[study #16, overnight gap risk](../research/D6_overnight_gap_risk_study.md).
**Evidence nodes:** `F179`, `F220`, `F242`, `F245`, `F47`, `F50`.
**Read alongside:** [`docs/METHODS.md` §4](../METHODS.md#4-the-execution-model) (the execution
model) and [`docs/LESSONS.md` §3 and §6](../LESSONS.md#3-in-mean-reversion-the-exit-not-the-entry-is-the-lever).
**Checked by:** `tests/test_tutorials.py`, which runs every command block below.

---

## Why this matters

A backtest of a bracket strategy quietly decides three things: how much each round trip costs,
how that cost varies with price, and what price a stop actually fills at. Each decision can turn
a positive backtest into a losing live strategy without any change to the signal. The three
sections below take them in turn, on committed numbers only.

## 0. Set up

<!-- tutorial: skip -->
```bash
git clone https://github.com/huthargrave-lang/MONAD-quant.git
cd MONAD-quant
```

## 1. The win rate a bracket needs

A long trade either reaches its target `t` or its stop `s`, and a round-trip cost `c` comes off
both outcomes. It breaks even when `p·(t − c) = (1 − p)·(s + c)`, so the break-even win rate is

```text
p* = (s + c) / ((t − c) + (s + c))
```

Three brackets from this base's configuration ([`config.py`](../../config.py) `ASSETS`), all
2:1 reward to risk, at zero cost and at the repository's realistic (2 bp) and harsh (5 bp)
round-trip costs:

```bash
python3 - <<'EOF'
import sys
sys.path.insert(0, ".")
import config

print(f"{'mode':<11} {'target':>7} {'stop':>6} {'R:R':>6}   break-even win rate at 0 / 2 / 5 bp   band   5 bp share")
for mode in ("BTC", "BTC_HOURLY", "QQQ_HOURLY"):
    t, s = config.ASSETS[mode]["target_gain_pct"], config.ASSETS[mode]["stop_loss_pct"]
    be = [(s + c) / ((t - c) + (s + c)) for c in (0.0, 0.0002, 0.0005)]
    print(f"{mode:<11} {t:>7.2%} {s:>6.2%} {t / s:>4.2f}:1   {be[0]:>6.1%} {be[1]:>7.1%} {be[2]:>7.1%}"
          f"   {(t + s) * 1e4:>5.0f} bp   {0.0005 / (t + s):>6.1%}")
EOF
```

<!-- tutorial: expected -->
```text
mode         target   stop    R:R   break-even win rate at 0 / 2 / 5 bp   band   5 bp share
BTC           3.00%  1.50% 2.00:1    33.3%   33.8%   34.4%     450 bp     1.1%
BTC_HOURLY    0.40%  0.20% 2.00:1    33.3%   36.7%   41.7%      60 bp     8.3%
QQQ_HOURLY    0.24%  0.12% 2.00:1    33.3%   38.9%   47.2%      36 bp    13.9%
```

At zero cost all three need a third of trades to win: reward-to-risk alone fixes that. A real cost
is charged against the **band** — target plus stop — and the bands differ thirteen-fold. A 5 bp
round trip is 1.1% of the daily BTC band and 13.9% of the hourly QQQ band, so at the same 2:1 the
required win rate spans 34.4% to 47.2%, a 12.8-point gap (`F220`). Reward-to-risk tells you what a
bracket needs only at zero cost; band width tells you how fast cost eats it. The full table for
every configured mode is in the [F179 writeup](../research/F179_breakeven_table.md).

## 2. One cost number, charged to every trade

The parameter sweep charges each trade a single round-trip cost: a per-share bid-ask spread for
the broker, taken at the window's **median** price, as a fraction of that price
(`sweep.py:246-262`; spread tiers in
[`src/optimization/sweep_costs.py`](../../src/optimization/sweep_costs.py)). A spread is a fixed
number of cents, so as a fraction of price it grows as price falls. A dip-buying strategy enters
on falls.

The base has real prices to test this on: the paper trader's archived log, committed under
`data/live_runs/archive_2026-06-18_pre_clean_run/` — 543 hourly TQQQ bars from 2026-03-24 to
2026-06-17 and the 65 trades taken on them:

```bash
python3 - <<'EOF'
import json, statistics as st, sys
from pathlib import Path
sys.path.insert(0, ".")
from src.optimization.sweep_costs import estimate_spread, round_trip_cost_pct

run = Path("data/live_runs/archive_2026-06-18_pre_clean_run")
rows = lambda name: [json.loads(l) for l in (run / name).read_text().splitlines() if l.strip()]
bars = [float(r["bar_close"]) for r in rows("signal_history.jsonl") if r.get("bar_close")]
# A long trade's entry, recovered from its logged exit and return (return_pct is a fraction).
entries = [float(t["exit_price"]) / (1 + float(t["return_pct"])) for t in rows("trades.jsonl")
           if t.get("exit_price") is not None and t.get("return_pct") is not None]

def cost(price):  # round-trip spread cost in percent, at IBKR's per-share spread tiers
    return round_trip_cost_pct(estimate_spread(price, "ibkr"), price) * 100

median = st.median(bars)
modelled = cost(median)
per_bar = [cost(p) for p in bars]
at_entries = [cost(p) for p in entries]
print(f"{len(bars)} TQQQ bars, ${min(bars):.2f} to ${max(bars):.2f}; median close ${median:.2f}")
print(f"{len(entries)} trades; median entry ${st.median(entries):.2f}")
print(f"the sweep's one number: {modelled:.4f}% round trip, charged to every trade")
print(f"true cost by bar: {min(per_bar):.4f}% to {max(per_bar):.4f}%; mean error over bars {st.mean(modelled - c for c in per_bar):+.4f} pp")
print(f"over the trades actually taken: understated by {100 * (st.mean(at_entries) - modelled) / modelled:.1f}%;"
      f" {sum(c > modelled for c in at_entries)} of {len(entries)} under-charged")
EOF
```

<!-- tutorial: expected -->
```text
543 TQQQ bars, $37.37 to $84.75; median close $64.79
65 trades; median entry $61.76
the sweep's one number: 0.0154% round trip, charged to every trade
true cost by bar: 0.0118% to 0.0268%; mean error over bars -0.0015 pp
over the trades actually taken: understated by 11.1%; 40 of 65 under-charged
```

Read the last two lines together. Over **bars**, the median-price cost is nearly unbiased (a mean
error of −0.0015 pp): as a summary of the window it does its job. Over the **trades** this
strategy took, it under-charges by 11.1%, because the entries sit below the median ($61.76 against
$64.79), where the same one-cent spread is a larger fraction of price. The bias comes from *where
the strategy trades*, not from the model being wrong on average — which is why checking a cost
model against the price series alone would miss it.

**Size, stated so it is not oversold:** about 0.0017 percentage points per trade here
([F242](../research/F242_cost_model_point_estimate.md)). The finding is the direction and the
mechanism; the size grows with trade count and with the price range an instrument covers. (F242
first reported 10.7% and a $61.87 median entry; [F245](../research/F245_bracket_nonfill_root_cause.md)
found `return_pct` had been read as a percent instead of a fraction and corrected both. The code
above reads it as a fraction.)

## 3. What neither check covers: a stop does not bound a gap

Both sections assume a stop fills at the stop. A stop order becomes a market order when
triggered, so a position held overnight through a gap past the stop fills at the open. In a 3×
leveraged ETF that is not a rare event. This base measured it on a live-shaped replay of its own
bracket strategy: of 127 trades carried overnight, 34 (26.8%) opened through the stop,
and total return at fixed 10% sizing went from −5.17% under exact-stop fills to −10.15% with fills
at the open (`F47`, `F50`; [study #16](../research/D6_overnight_gap_risk_study.md);
[LESSONS §6](../LESSONS.md#6-a-tight-stop-does-not-bound-overnight-risk-in-a-leveraged-etf-gap-tails-scale-with-leverage)).

The paper trader saw it happen once: an overnight hold turned a 0.5% stop into a −4.007% realized
loss (`F47`). Both records are in the evidence graph, which you can read offline:

```bash
python3 tools/ctx.py web F50 | head -1
python3 tools/ctx.py web F47 | head -1
```

<!-- tutorial: expected -->
```text
F50 — Exact-stop fills roughly halve observed hourly loss and drawdown; overnight gap risk is structural
F47 — Live gap-through-stop: overnight hold turned a 0.5% stop into a -4.007% realized loss (backtest never models this)
```

The replay result is **archived**: it needs vendor price panels that were never committed, so you
cannot re-run it from a clone ([reproduction index R6](../REPRODUCE.md#r6-how-much-overnight-loss-does-an-exact-stop-backtest-hide)).
What carries over is the model: the engine's `gap_stop` exit fills at the open less the configured
stop slippage, and `gap_target` at the open, when a session opens beyond the level ([`docs/METHODS.md` §4](../METHODS.md#4-the-execution-model)).

---

## What you can reuse

| Idea | Where it lives | Use it for |
|---|---|---|
| Break-even win rate with costs on both legs, `(s + c) / ((t − c) + (s + c))` | section 1; [`tests/test_f179_breakeven_table.py`](../../tests/test_f179_breakeven_table.py) | screening a bracket before any backtest |
| Cost as a share of the band, `c / (t + s)` | section 1 | comparing brackets of the same reward-to-risk |
| Evaluate a cost model at the prices the strategy trades, not only over the window | section 2; [`tests/test_f242_cost_model_point_estimate.py`](../../tests/test_f242_cost_model_point_estimate.py) | any per-trade cost charged as a constant |
| Fills at the open for stops and targets gapped through | `gap_stop` / `gap_target` in the engine; [`docs/METHODS.md` §4](../METHODS.md#4-the-execution-model) | strategies that hold overnight |

## What this does not establish

- Realized win rates: section 1 says what a bracket *needs*, not what it gets.
- Actual spreads: the broker tiers in `sweep_costs.py` are model constants, not measured quotes;
  thin instruments can cost more than either setting.
- Anything beyond one instrument and one 12-week window in section 2.
- A re-runnable gap figure: section 3's numbers are an archived result.

## Where to go next

- [Tutorial 1](01-index-revision-to-corporate-action.md) (point-in-time event data) and
  [tutorial 2](02-count-every-trial.md) (counting every trial).
- [Reproduction index R6–R8](../REPRODUCE.md#r6-how-much-overnight-loss-does-an-exact-stop-backtest-hide) — the
  execution-risk entries, with what each needs.
- [`docs/LESSONS.md` §8](../LESSONS.md#8-live-is-not-executed-and-a-simulator-can-be-provably-wrong-while-the-correction-stays-unidentifiable) —
  why "live" is not "executed".
