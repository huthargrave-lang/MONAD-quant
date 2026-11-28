# Tutorial 4 — Choose the benchmark: one trend filter judged against zero, the 60/40, and its family

*Benchmark design in about ten minutes, offline: a recorded ETF-timing search, re-judged from the
return series committed with this base's trial ledger.*

**You will:** take a 200-day trend filter whose recorded Sharpe beats a static 60/40 and whose
drawdown is less than half the 60/40's, and judge it three ways: against zero, against the 60/40
session by session, and against the whole search it came from. You will also find out which
episodes its drawdown advantage rests on. Every number is recomputed from committed data, and
each one matches the record (`F404704`).
**You need:** the research environment (`python3 -m venv venv && venv/bin/pip install -r
requirements.txt -r requirements-dev.txt`; the statistics use numpy and pandas). No network after
that install, no keys. Everything you write goes to a scratch directory.
**Study:** [daily strategies through the accountable workflow](../research/DAILY_STRATEGIES.md),
first family (ETF timing against the static 60/40), and
[study #2, active vs 60/40](../research/D6_active_vs_6040_study.md) for the decision it applies.
**Evidence nodes:** `F404704` (no daily timing rule beats the static 60/40), `D6` (the static
blend is the bar), `F34` (an edge this small is below what the sample can resolve), `F36`
(drawdown reductions that rest on a few crises).
**Read alongside:** [`docs/LESSONS.md` §2](../LESSONS.md#2-a-real-signal-is-not-a-tradable-edge-the-benchmark-that-kills-most-timing-is-a-trivial-static-blend),
[`docs/METHODS.md` §1 and §6](../METHODS.md#1-scope-and-stance), and the docstring of
[`src/research/allocation_stats.py`](../../src/research/allocation_stats.py).
**Checked by:** `tests/test_tutorials.py`, which runs every command block below.

---

## Why this matters

A long-only portfolio of stocks and bonds earns a positive Sharpe ratio from beta alone. Test a
timing rule against "Sharpe = 0" and you are testing whether it owns stocks. Test it against
buy-and-hold and you reward any rule that sits in cash through a crash. This base's reference
engine looked like a low-drawdown income strategy until it was measured against a trivial static
blend of the same assets. Against that blend it had no edge (`D6`;
[LESSONS §2](../LESSONS.md#2-a-real-signal-is-not-a-tradable-edge-the-benchmark-that-kills-most-timing-is-a-trivial-static-blend)).
Since then, every daily search here has been judged relative to a benchmark: on its **active**
series (strategy minus benchmark on the same sessions, with the same costs and the same cash) or
on that series matched for volatility. The benchmark is fixed with the grid before the run and is
recorded in the ledger as a counted trial of its own.

## 0. Set up

<!-- tutorial: skip -->
```bash
git clone https://github.com/huthargrave-lang/MONAD-quant.git
cd MONAD-quant
python3 -m venv venv
venv/bin/pip install -r requirements.txt -r requirements-dev.txt
```

```bash
WORK="$(mktemp -d)"
```

## 1. The data: a frozen search and its benchmark, as recorded

In October 2026 the base ran a 27-point grid of daily ETF-timing rules, frozen in code before the
run: time-series momentum, dual momentum, turn-of-month, overnight drift and a moving-average
trend filter. The static 60/40 (SPY/IEF) went through the same execution model: decisions
trade at the next session, holdings drift, costs are charged per asset and era, and cash earns
the lagged 3-month bill rate. The prices are vendor data that this repository does not
redistribute (snapshot `DS-32c992fb`; only its
[manifest](../research/data/DS-32c992fb5395668529a6bfca3214bf59a1242fbc1c6efb52ab97664154c3aaaf.json)
is committed; [`docs/research/data/README.md`](../research/data/README.md) explains the store). Each rule's daily **return series**, net of costs, is committed with the trial
ledger. Pull the 27 rules and the benchmark out of it:

```bash
venv/bin/python - "$WORK" <<'EOF'
import json, pathlib, sys
sys.path.insert(0, ".")
import pandas as pd
from src.research import trials
from src.research.daily_trials import stored_returns

work = pathlib.Path(sys.argv[1])
BENCHMARK = "TR-20261006T005053Z-9336581d"   # the static 60/40, recorded in its own family
SEARCH = "TR-20261006T005054Z-9e4bbccf"      # the 27-point grid frozen before F404704 ran

def name(record):                            # e.g. sma {"off":"cash","sma_sessions":200}
    if record.run_id == BENCHMARK:
        return "60/40"
    p = record.spec["params"]
    return p["class"] + " " + json.dumps(p["params"], sort_keys=True, separators=(",", ":"))

records = [r for r in trials.iter_trials() if r.run_id in (BENCHMARK, SEARCH)]
loaded = trials.load_returns(records)
returns = pd.DataFrame({name(r): stored_returns(loaded[r.key]) for r in records})
recorded = pd.DataFrame({name(r): r.metrics for r in records}).T
returns.to_csv(work / "returns.csv.gz")

print(f"{returns.shape[1] - 1} rules and the 60/40: {len(returns)} sessions, "
      f"{returns.index[0]:%Y-%m-%d} to {returns.index[-1]:%Y-%m-%d}, "
      f"from snapshot DS-{records[0].spec['data']['snapshot'][:8]}")
print(f"{'':39} {'Sharpe':>6} {'CAGR':>6} {'max DD':>7} {'exposure':>8}")
for rule in ("60/40", 'sma {"off":"cash","sma_sessions":200}'):
    m = recorded.loc[rule]
    print(f"{rule:39} {m.excess_sharpe:6.2f} {m.cagr:6.2%} {m.max_drawdown:7.1%} {m.mean_exposure:8.2f}")
EOF
```

<!-- tutorial: expected -->
```text
27 rules and the 60/40: 4861 sessions, 2007-06-08 to 2026-10-02, from snapshot DS-32c992fb
                                        Sharpe   CAGR  max DD exposure
60/40                                     0.63  8.19%  -32.2%     1.00
sma {"off":"cash","sma_sessions":200}     0.73  6.66%  -13.2%     0.79
```

The second row is the rule this tutorial follows. It holds the 60/40 while SPY's total-return
index is above its 200-session moving average and holds cash otherwise. The signal is checked
every 21 sessions in 21 staggered tranches, so the rule moves in and out a slice at a time
([`src/research/daily_classes.py`](../../src/research/daily_classes.py), `sma`). Its recorded
Sharpe (excess over the bill rate) is higher than the benchmark's, and its worst drawdown is
13.2% against 32.2%. Taken alone, those two numbers look like a better product. The 0.79 is its
average exposure: on average about a fifth of its capital sits in cash.

## 2. Judged against zero

The ledger's deflation tool asks whether a trial's true Sharpe exceeds what the best of its
family's zero-edge tries would show. That is the right question for a search over market-neutral
ideas. It is the wrong one here, as you can see by giving it the benchmark itself:

```bash
venv/bin/python tools/trial_ledger.py deflate 'TR-20261006T005053Z-9336581d#0' | grep -E "^(family|DSR)"
venv/bin/python tools/trial_ledger.py deflate 'TR-20261006T005054Z-9e4bbccf#25' | grep -E "^(family|trials|DSR)"
```

<!-- tutorial: expected -->
```text
family      daily_alloc_reference.v1
DSR         ...  = P(true Sharpe > SR0)
family      daily_alloc.v1
trials      ... recorded, ... with returns, ... distinct
DSR         ...  = P(true Sharpe > SR0)
```

On 2026-11-28 the static 60/40, which has no timing in it at all, scored **DSR 0.9996**. The trend
filter, deflated by every one of the 43 trials then in its family, scored **0.8698**. (The tool's
Sharpe is of total returns, bill rate included, over a weekday calendar, so it reads higher than
the recorded excess Sharpe. Against zero, that is the literal question.) Both pass because they
own stocks and bonds. A zero bar cannot tell a rule from its holdings. So for these domains the
base deflates the active series instead (step 4). The `allocation_stats.py` docstring records why:
H404700 passed the zero-bar test at DSR 0.9999 and turned out to be an execution artifact
(`F404703`). The two DSRs move when their families record more trials, so the check does not pin
them.

## 3. Judged against the 60/40, session by session

The active series is the trend filter's return minus the 60/40's on each of the 4,861 sessions.
Both carry the same costs and the same cash, so the cash leg cancels:

```bash
venv/bin/python - "$WORK" <<'EOF'
import pathlib, sys
sys.path.insert(0, ".")
import numpy as np, pandas as pd
from src.research import allocation_stats as stats

work = pathlib.Path(sys.argv[1])
returns = pd.read_csv(work / "returns.csv.gz", index_col=0, parse_dates=True)
TREND = 'sma {"off":"cash","sma_sessions":200}'
bench, trend = returns["60/40"], returns[TREND]

active = stats.active_series(trend, bench)       # strategy minus benchmark, session by session
print(f"active return {active.mean() * 252:+.2%}/yr   active Sharpe {stats.annualized_sharpe(active):+.2f}"
      f"   correlation with the 60/40 {np.corrcoef(active, bench)[0, 1]:+.2f}")

year = (1 + returns[["60/40", TREND]]).groupby(returns.index.year).prod() - 1
gap = year[TREND] - year["60/40"]
print(f"calendar years ahead by more than 0.1 point: {(gap > 0.001).sum()}, level: "
      f"{(gap.abs() <= 0.001).sum()}, behind: {(gap < -0.001).sum()}"
      f"   (best {gap.idxmax()} {gap.max():+.1%}, worst {gap.idxmin()} {gap.min():+.1%})")

def deepest_drawdowns(r, n):
    equity = (1 + r).cumprod()
    drawdown = equity / equity.cummax() - 1
    episodes = []
    while len(episodes) < n:
        trough = drawdown.idxmin()
        peak = equity[:trough].idxmax()
        after = equity[trough:]
        end = after[after >= equity[peak]].index.min()
        episodes.append((peak, trough))
        drawdown[peak:end] = 0                    # then look for the next one elsewhere
    return episodes

print("the 60/40's three deepest drawdowns, and the trend rule over the same sessions:")
for peak, trough in deepest_drawdowns(bench, 3):
    window = (1 + returns.loc[peak:trough].iloc[1:]).prod() - 1   # peak close to trough close
    print(f"  {peak:%Y-%m-%d} to {trough:%Y-%m-%d}   60/40 {window['60/40']:6.1%}   trend {window[TREND]:6.1%}")
EOF
```

<!-- tutorial: expected -->
```text
active return -1.80%/yr   active Sharpe -0.23   correlation with the 60/40 -0.78
calendar years ahead by more than 0.1 point: 4, level: 4, behind: 12   (best 2008 +16.8%, worst 2020 -13.3%)
the 60/40's three deepest drawdowns, and the trend rule over the same sessions:
  2007-12-10 to 2009-03-09   60/40 -32.2%   trend  -1.5%
  2021-12-27 to 2022-10-14   60/40 -21.2%   trend -10.4%
  2020-02-19 to 2020-03-23   60/40 -18.6%   trend -13.2%
```

Read the three lines in order:

- **The rule loses to its benchmark by 1.8% a year.** The active series is −0.78 correlated with
  the 60/40. Most of what the rule does differently from the benchmark is simply hold less of it.
- **The advantage is concentrated in a few years.** The rule was ahead in 4 of 20 calendar years,
  level in 4 (fully invested all year) and behind in 12. 2008 alone is worth +16.8 points. In 2020
  its tranches sold during the crash, sat in cash from April to June while the 60/40 rebounded
  about 12%, and were back in by July: 13.3 points behind for the year.
- **The drawdown advantage rests on episodes you can name.** Through the 60/40's worst decline
  (December 2007 to March 2009) the rule lost 1.5%. A crash as fast as 2020's is over before a
  monthly check can react: the rule fell 13.2% against 18.6%, its own worst drawdown. The "less
  than half the drawdown" in step 1 is mostly one slow crisis, a property of 2008 rather than a
  promise about the next one (`F36`).

## 4. Judged against its family

The trend filter is one of 27 rules searched at once. The question that matters is not whether
this one looks good but whether **anything** in the search beats the benchmark by more than the
best of 27 noisy active series would. Hansen's SPA test answers it over all 27 active series at
three mean block lengths, because trend and regime effects persist for months. The active-series
DSR then deflates the best rule by the family's effective size plus the prior search declared
when the grid was frozen. This step takes about ten seconds:

```bash
venv/bin/python - "$WORK" <<'EOF'
import pathlib, sys
sys.path.insert(0, ".")
import pandas as pd
from src.research import allocation_stats as stats

work = pathlib.Path(sys.argv[1])
returns = pd.read_csv(work / "returns.csv.gz", index_col=0, parse_dates=True)
bench = returns.pop("60/40")
active = {rule: stats.active_series(returns[rule], bench) for rule in returns}
sharpe = pd.Series({rule: stats.annualized_sharpe(a) for rule, a in active.items()}).sort_values()
best = sharpe.index[-1]
print(f"{len(sharpe)} rules; active Sharpe above zero: {(sharpe > 0).sum()}; "
      f"best {sharpe[best]:+.2f}, {best}")

for test in stats.familywise(active, best):      # Hansen's SPA over all 27 active series
    print(f"SPA, mean block {test['mean_block']:>3} sessions: family p = {test['spa_pvalue']:.2f}")

deflated = stats.deflate_active(active, best, calendar=bench.index, prior_trials=30)
print(f"active DSR {deflated.dsr:.4f}   N {deflated.n_trials:.0f} = {deflated.n_effective:.0f} "
      f"effective + {deflated.prior_trials} declared prior")
EOF
```

<!-- tutorial: expected -->
```text
27 rules; active Sharpe above zero: 2; best +0.02, dualmom {"lookback_months":6,"safe":"IEF"}
SPA, mean block  20 sessions: family p = 0.90
SPA, mean block  63 sessions: family p = 0.90
SPA, mean block 126 sessions: family p = 0.90
active DSR 0.0003   N 39 = 9 effective + 30 declared prior
```

These are `F404704`'s recorded figures. The best rule against the 60/40 is a six-month dual
momentum switch at +0.02 active Sharpe, not the trend filter. The family p-value of 0.90 means 27
zero-edge rules would usually produce a winner at least this good. The deflated active Sharpe is
0.0003. Same series as step 2, different benchmark, opposite verdict. (`30` is the prior search
declared for this run. The domain has declared 51 since then,
[`src/research/daily_domains.py`](../../src/research/daily_domains.py), because every later
search in the family adds to it. That only lowers the DSR further.)

## 5. The comparison a clone cannot make: Sharpe at matched risk

Step 3 compared returns. But the trend filter's Sharpe *is* higher (0.73 against 0.63), and it
takes less risk. A fair risk-adjusted question is whether a 60/40 **scaled down to the trend
filter's volatility**, with the rest in cash, would have done as well. That is the
**vol-matched active series**, `allocation_stats.vol_matched_active(strategy, reference, cash)`.
Its mean is positive exactly when the strategy's Sharpe beats the reference's. It needs the cash
series. The bill rate itself is public (FRED `DTB3`), but the exact lagged series this run used
is pinned inside the private snapshot, so here the full report stops at its input check (exit 2,
with the restore command):

<!-- tutorial: skip -->
```bash
venv/bin/python tools/daily_search.py --report-only \
  --snapshot 32c992fb5395668529a6bfca3214bf59a1242fbc1c6efb52ab97664154c3aaaf   # private snapshot
```

The recorded answer is an **archived result**: on the vol-matched series the trend filter is the
best rule, at +0.14 Sharpe, with SPA p 0.68–0.74, which is also null (`F404704`, run on the
snapshot). A 0.1–0.15 Sharpe edge is below what 19 years of daily data can resolve (`F34`).
Against the 60/40 the verdict is the same on return, across the family and at matched risk: no
reliable edge.

## 6. Clean up

```bash
rm -rf "$WORK"
```

---

## What you can reuse

| Idea | Where it lives | Use it for |
|---|---|---|
| Judge on the active series: strategy minus benchmark on identical sessions, costs and cash | `active_series()` in [`src/research/allocation_stats.py`](../../src/research/allocation_stats.py), which refuses misaligned windows rather than intersecting them | any timing, overlay or selection rule with a natural passive alternative |
| Compare Sharpe at matched risk | `vol_matched_active(strategy, reference, cash)` | a rule that holds more or less risk than its benchmark |
| Ask whether anything in the search beats the benchmark | `familywise()`: Hansen's SPA at mean blocks 20, 63 and 126 sessions | a grid or family, not a single survivor |
| Deflate the active series, not the raw one | `deflate_active(..., prior_trials=)` | admitting a winner, with the search the ledger cannot see declared |
| Record the benchmark as a counted trial under the same execution model | the `*_reference` families in [the trial ledger](../research/trials/README.md) | making the bar as checkable as the result |
| Name the episodes a drawdown advantage rests on | `deepest_drawdowns()` in step 3 | any claim of "lower drawdown" from a sample with few crises |

## What this does not establish

- That the return series are right. They are the committed outputs of the rules. Re-running the
  rules, and the look-ahead check `F404704` passed at 12 cuts, needs the private snapshot. What
  this tutorial recomputes is every statistic of the verdict from those outputs.
- The vol-matched result in step 5, which is archived.
- That the 60/40 is the right bar for every question. Each domain's benchmark is fixed with its
  grid before the run: an equal-weight universe for fund selection, a 50% BTC blend for crypto
  trend ([the domain table](../research/DAILY_STRATEGIES.md#domains-families-and-benchmarks)).
- Anything forward-looking. The 60/40's own statistics are a regime (`docs/LESSONS.md` §10).

## Where to go next

- [Tutorial 2](02-count-every-trial.md) — the trial ledger and deflation used in steps 2 and 4.
- [Tutorial 3](03-execution-assumptions.md) — the execution assumptions behind any return series.
- [Reproduction index R21](../REPRODUCE.md#r21-does-any-daily-timing-rule-beat-a-static-6040) and
  [R9](../REPRODUCE.md#r9-does-an-active-daily-mean-reversion-engine-beat-a-static-6040) — this
  check, and the reference engine's version of the same question, which needs a public fetch.
- [`docs/LESSONS.md` §7](../LESSONS.md#7-benchmark-every-risk-classifier-against-trivial-nulls-and-report-exposure-removed-beside-tail-capture) —
  the same principle for risk classifiers: report the exposure removed beside the tail captured.
