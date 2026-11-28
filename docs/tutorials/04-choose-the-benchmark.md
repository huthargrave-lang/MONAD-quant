# Tutorial 4 — Choose the benchmark: one trend filter judged against zero, the 60/40, and its family

*Benchmark design in about ten minutes, offline: a recorded ETF-timing search, re-judged from the
return series committed with this base's trial ledger.*

**You will:** take a 200-day trend filter whose recorded Sharpe beats a static 60/40 and whose
drawdown is less than half the 60/40's, and judge it three ways: against zero, against the 60/40
session by session, and against the whole search it came from. You will also find out which
episodes its drawdown advantage rests on. Step 1 reads the metrics recorded with each trial;
steps 3 to 5 recompute from the committed return series, and every verdict statistic `F404704`
states (the best active Sharpe, the SPA p-values, the active DSR and the vol-matched diagnostic)
comes back as recorded. Step 3 adds statistics the record does not give; the look-ahead check
the record also reports needs the private snapshot.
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

On 2026-11-28 the static 60/40, which has no timing in it at all, scored **DSR 0.9996**, above
the base's floor of 0.95 (`MIN_THRESHOLD` in
[`src/research/prereg.py`](../../src/research/prereg.py)). The trend filter, deflated at an
effective N of 12 from the 43 trials then in its family, scored **0.8698**: it falls short of the
floor only because the search lifts its bar to SR0 +0.68. (The tool's Sharpe is of total returns,
bill rate included, over a weekday calendar, so it reads higher than the recorded excess Sharpe.
Against zero, that is the literal question.) Both score high because they own stocks and bonds,
and a zero bar cannot tell a rule from its holdings. So for these domains the base deflates the
active series instead (step 4). The `allocation_stats.py` docstring gives the cautionary case:
H404700 passed the zero-bar test at DSR 0.9999 and turned out to be an execution artifact
(`F404703`). A pass against zero says little about a long-only rule. The two DSRs move when their
families record more trials, so the check does not pin them.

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
  (December 2007 to March 2009) the rule lost 1.5%. In 2020 both fell 6.4% in the week before the
  first tranche sold; the rest sold as their monthly checks came up, and by the March trough about
  three-quarters of the rule was in cash, yet it still fell 13.2% against 18.6%. The "less than
  half the drawdown" in step 1 is mostly one slow crisis, a property of 2008 rather than a promise
  about the next one (`F36`).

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
0.0003. Step 2 judged the trend filter against zero; against the 60/40 no rule in the whole search
comes near the bar. (`30` is the prior search
declared for this run. The domain has declared 51 since then,
[`src/research/daily_domains.py`](../../src/research/daily_domains.py), because every later
search in the family adds to it. That only lowers the DSR further.)

## 5. Sharpe at matched risk: a diagnostic, from a recovered cash series

Step 3 compared returns. But the trend filter's Sharpe *is* higher (0.73 against 0.63), and it
takes less risk. The risk-adjusted question is whether a 60/40 **scaled down to the trend
filter's volatility**, with the rest in cash, would have done as well. That is the
**vol-matched active series**, `allocation_stats.vol_matched_active(strategy, reference, cash)`,
whose mean is positive exactly when the strategy's Sharpe beats the reference's. `F404704`
reports it as a disclosed diagnostic, chosen after seeing the results, not as one of the tests
frozen with the grid. Later protocols declare it before they run, for example
[the levered-trend protocol](../research/LEVERED_TREND_PROTOCOL.md) ("Verdict, stated in advance")
and the `primary="vol_matched"` domains in
[`src/research/daily_domains.py`](../../src/research/daily_domains.py).

It needs the cash leg, which is not committed on its own: the full report
(`tools/daily_search.py --report-only --snapshot <sha>`) stops at its input check, exit 2, because
the snapshot holding the bill rate is private. The committed series contain it, though. The
turn-of-month rule `tom {"first":-1,"last":3,"off":"cash"}` holds SPY only from a month's last
session through the new month's third. On every session from the fourth to the third-to-last it
holds cash and trades nothing, so its return there *is* the cash leg: the previous session's
bond-equivalent bill rate times the calendar days since, over 365 (`session_returns` in
[`src/research/daily_data.py`](../../src/research/daily_data.py)). On the other sessions, carry
that per-day rate forward. This step takes about ten seconds:

```bash
venv/bin/python - "$WORK" <<'EOF'
import pathlib, sys
sys.path.insert(0, ".")
import pandas as pd
from src.research import allocation_stats as stats

work = pathlib.Path(sys.argv[1])
returns = pd.read_csv(work / "returns.csv.gz", index_col=0, parse_dates=True)

TOM = 'tom {"first":-1,"last":3,"off":"cash"}'
month = pd.Series(returns.index.to_period("M"), index=returns.index)
from_end = month.groupby(month).cumcount(ascending=False) + 1      # 1 = last session of the month
from_start = month.groupby(month).cumcount() + 1                   # 1 = first session
cash_only = (from_end > 2) & (from_start > 3)                      # holds cash, trades nothing
gap_days = returns.index.to_series().diff().dt.days.fillna(1)
per_day = (returns[TOM] / gap_days).where(cash_only).ffill().bfill()
cash = returns[TOM].where(cash_only, per_day * gap_days)
print(f"cash leg read exactly on {cash_only.sum()} of {len(cash)} sessions, carried forward on the rest")

bench = returns.pop("60/40")
TREND = 'sma {"off":"cash","sma_sessions":200}'
print(f"excess Sharpe from it: 60/40 {stats.annualized_sharpe(bench - cash):.2f}, "
      f"trend filter {stats.annualized_sharpe(returns[TREND] - cash):.2f}")

matched = {rule: stats.vol_matched_active(returns[rule], bench, cash) for rule in returns}
sharpe = pd.Series({rule: stats.annualized_sharpe(a) for rule, a in matched.items()}).sort_values()
best = sharpe.index[-1]
print(f"vol-matched: best {sharpe[best]:+.2f}, {best}")
for test in stats.familywise(matched, best):
    print(f"SPA, mean block {test['mean_block']:>3} sessions: family p = {test['spa_pvalue']:.2f}")
EOF
```

<!-- tutorial: expected -->
```text
cash leg read exactly on 3699 of 4861 sessions, carried forward on the rest
excess Sharpe from it: 60/40 0.63, trend filter 0.73
vol-matched: best +0.14, sma {"off":"cash","sma_sessions":200}
SPA, mean block  20 sessions: family p = 0.74
SPA, mean block  63 sessions: family p = 0.72
SPA, mean block 126 sessions: family p = 0.68
```

The recovered cash leg gives back the excess Sharpes recorded in step 1, and the vol-matched
figures are `F404704`'s: the trend filter is the best rule at +0.14, with a family p-value of
0.68–0.74, which is null. A 0.1–0.15 Sharpe edge is below what 19 years of daily data can resolve
(`F34`). Against the 60/40 the tests frozen before the run are null on return and across the
family, and the matched-risk diagnostic agrees: no reliable edge.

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
| Recover an input the record does not store, from a trial that holds only it | step 5: the cash leg from the turn-of-month rule's cash-only sessions | checking a reported statistic whose input is not committed on its own |
| Ask whether anything in the search beats the benchmark | `familywise()`: Hansen's SPA at mean blocks 20, 63 and 126 sessions | a grid or family, not a single survivor |
| All of step 4 in one command, for any recorded search and benchmark | `tools/trial_ledger.py relative <benchmark trial> <search run>`: the prior is read from the run's `run_open` row (`--prior` overrides), and a family judged on the vol-matched series is flagged ([reproduction index R21–R22](../REPRODUCE.md#r21-does-any-daily-timing-rule-beat-a-static-6040)) | re-checking a recorded verdict without the price data |
| Deflate the active series, not the raw one | `deflate_active(..., prior_trials=)` | admitting a winner, with the search the ledger cannot see declared |
| Record the benchmark as a counted trial under the same execution model | the `*_reference` families in [the trial ledger](../research/trials/README.md) | making the bar as checkable as the result |
| Name the episodes a drawdown advantage rests on | `deepest_drawdowns()` in step 3 | any claim of "lower drawdown" from a sample with few crises |

## What this does not establish

- That the return series are right. They are the committed outputs of the rules. Re-running the
  rules, and the look-ahead check `F404704` passed at 12 cuts, needs the private snapshot. What
  this tutorial recomputes is every statistic of the verdict from those outputs.
- The vol-matched figures to the last digit: 1,162 sessions of the cash leg are carried forward
  rather than read, so step 5 matches the record to the two decimals it states. And that
  comparison was a diagnostic chosen after the results, not a test.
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
