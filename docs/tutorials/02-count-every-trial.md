# Tutorial 2 — Count every trial: how a search manufactures a Sharpe ratio

*Multiple testing in about ten minutes, offline: the committed trial ledger, then a search of
your own on clearly synthetic data.*

**You will:** check that this base's record of every backtest run since its trial ledger began
(September 2026) is intact; deflate a
recorded search result by everything its family tried; then run a twenty-variant search on pure
noise, watch it produce a respectable-looking Sharpe ratio, and see the same number judged two
ways — against the whole search, and as if the winner were the only thing tried. Last, you
will edit one row of your ledger and watch the hash chain catch it.
**You need:** the research environment (`python3 -m venv venv && venv/bin/pip install -r
requirements.txt -r requirements-dev.txt`; the deflation uses numpy and pandas). No network
after that install, no keys. Everything you write goes to a scratch directory.
**Read alongside:** [`docs/LESSONS.md` §5](../LESSONS.md#5-count-every-trial--and-measure-the-power-of-your-multiplicity-rule-before-trusting-it),
[`docs/METHODS.md` §6](../METHODS.md#6-multiple-testing), the
[trial ledger's rules](../research/trials/README.md). **Evidence nodes:** `F2` (holdout winners
are best-of-many), `F404708` (a later null trial lowered a registered hypothesis's deflated Sharpe
below its bar).
**Checked by:** `tests/test_tutorials.py`, which runs every command block below and compares the
output with the expected blocks.

---

## Why this matters

Try twenty strategies and report the best one, and you have reported the maximum of twenty
noisy estimates. Its Sharpe ratio is biased upward by the search itself, and nothing in the
winner's own return series can tell you how much. Only the count of what was tried can. This base
learned that the expensive way — its sweep picked winners by their holdout score (`F2`) — and
answered with a hash-chained ledger in which every evaluator call is a trial, losers, errors and
crashes included, and against which any result is deflated
([LESSONS §5](../LESSONS.md#5-count-every-trial--and-measure-the-power-of-your-multiplicity-rule-before-trusting-it)).

The tool here is the Deflated Sharpe Ratio (Bailey and López de Prado, 2014,
[`src/research/significance.py`](../../src/research/significance.py)): the probability that the
true Sharpe exceeds **SR0**, the Sharpe the best of *N* zero-edge strategies would be expected to
show. More trials, higher SR0, lower DSR.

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

## 1. The record of every trial is intact

The committed ledger under [`docs/research/trials/`](../research/trials/README.md) holds one
hash-chained shard per run. `verify` walks every chain; `--against` also checks that nothing
already on `development` has been edited or removed. It is the check CI runs, and it needs only
the standard library:

```bash
python3 tools/trial_ledger.py verify --require-closed --against origin/development
```

<!-- tutorial: expected -->
```text
... shard(s) checked, 0 invalid; append-only vs origin/development: 0 violation(s)
```

On 2026-11-28 that was 140 shards: 956 trials across 66 families, every one counted whether it
won, lost, errored or was abandoned. The per-family counts are what results get deflated by:

```bash
python3 tools/trial_ledger.py stats | grep -E "^(family|cef_discount\.v1) "
```

<!-- tutorial: expected -->
```text
family ...
cef_discount.v1 ...
```

## 2. Deflate a recorded search result

One trial from the closed-end-fund discount search (the family behind hypothesis `H404702`),
deflated against its whole family, using the return series committed with the ledger:

```bash
venv/bin/python tools/trial_ledger.py deflate 'TR-20261006T034817Z-5245a64f#3'
```

<!-- tutorial: expected -->
```text
candidate   TR-20261006T034817Z-5245a64f#3
family      cef_discount.v1
trials      ... recorded, ... with returns, ... distinct
effective N ...
Sharpe      ... annualized over ... days (skew ..., kurtosis ...)
SR0         ... annualized: what the best of ... zero-edge tries is expected to show
DSR         ...  = P(true Sharpe > SR0)
```

On 2026-11-28 it read: 22 trials recorded (15 distinct specs), **effective N 3.00** — the
variants cluster, so they count as about three independent tries, not 22 — a Sharpe of +0.731
against SR0 +0.302, and **DSR 0.9769**. The numbers are wildcards in the check because they move
whenever the family records another trial; that is the mechanism, not a defect.
(`F404713`'s 0.9899 for the same search trial is the admission gate's *active-return* DSR, a
different statistic that `tools/admit.py` computes on private data.)

## 3. Run a search of your own — on pure noise

Twenty "strategies" whose daily returns are independent draws with zero mean: **synthetic data,
no edge by construction** (seeded, so your numbers match). Each one is recorded as a trial in
a ledger in your scratch directory, through the same `open_run` API the repository's evaluators
use:

```bash
venv/bin/python - "$WORK" <<'EOF'
import datetime as dt, math, pathlib, random, statistics, sys
sys.path.insert(0, ".")
from src.research import trials

work = pathlib.Path(sys.argv[1])
rng = random.Random(2026)
days, day = [], dt.date(2021, 1, 4)
while len(days) < 1000:                      # 1,000 weekdays, about four years
    if day.weekday() < 5:
        days.append(day.isoformat())
    day += dt.timedelta(days=1)

found = []
with trials.open_run(producer="tutorial-02", family="tutorial_noise.v1",
                     ledger_dir=work / "ledger",
                     context={"data": "SYNTHETIC pure noise, seed 2026"}) as run:
    for variant in range(20):
        daily = [rng.gauss(0.0, 0.01) for _ in days]
        sharpe = statistics.fmean(daily) / statistics.stdev(daily) * math.sqrt(252)
        with run.trial({"variant": variant}) as trial:
            trial.complete({"sharpe": round(sharpe, 4)}, returns=list(zip(days, daily)))
        found.append((sharpe, variant))

best_sharpe, best = max(found)
print(f"20 trials recorded; the best is variant {best}: annualized Sharpe {best_sharpe:.2f}")
print(f"median of the 20: {statistics.median(s for s, _ in found):+.2f}")
(work / "candidate.txt").write_text(f"{run.run_id}#{best}")
EOF
```

<!-- tutorial: expected -->
```text
20 trials recorded; the best is variant 1: annualized Sharpe 0.79
median of the 20: +0.04
```

A Sharpe of 0.79 over four years would pass many a casual screen. The median is near zero, as it
should be: there is nothing here.

## 4. Judge the winner two ways

Deflate the winner against the twenty trials actually run, then against a ledger in which the
winner is the only trial — which is what a report of "the strategy" with no search history
amounts to:

```bash
venv/bin/python - "$WORK" <<'EOF'
import pathlib, sys
sys.path.insert(0, ".")
from src.research import trials
from src.research.deflation import deflate_candidate

work = pathlib.Path(sys.argv[1])
candidate = (work / "candidate.txt").read_text()
run_id, _, index = candidate.partition("#")
winner = next(r for r in trials.iter_trials(work / "ledger")
              if r.run_id == run_id and r.trial == int(index))
series = trials.load_returns([winner], work / "ledger")[winner.key]

with trials.open_run(producer="tutorial-02", family="tutorial_noise.v1",
                     ledger_dir=work / "winner-only") as alone:
    with alone.trial({"variant": int(index)}) as trial:
        trial.complete({"note": "the same series, reported alone"},
                       returns=list(zip(series.index, series.to_numpy())))

for label, ledger, cand in (("counted search (20 trials)", work / "ledger", candidate),
                            ("winner reported alone", work / "winner-only", f"{alone.run_id}#0")):
    d = deflate_candidate(cand, ledger_dir=ledger)
    print(f"{label:<27} N {d.n_trials:4.1f}  Sharpe {d.annualized_sharpe:.2f}  "
          f"SR0 {d.annualized_sr0:.2f}  DSR {d.result.dsr:.2f}")
EOF
```

<!-- tutorial: expected -->
```text
counted search (20 trials)  N 20.0  Sharpe 0.79  SR0 0.97  DSR 0.37
winner reported alone       N  1.0  Sharpe 0.79  SR0 0.00  DSR 0.94
```

The return series is identical; only the count differs. Reported alone, the noise winner looks
like a 94% bet on a real edge. Counted, the best of twenty null strategies is *expected* to show a
Sharpe near 0.97, and this one fell short of that — DSR 0.37. The ledger is what makes the first
line computable: a search that keeps only its winner cannot be deflated after the fact.

## 5. Try to edit the record

Copy the ledger, change one trial's recorded Sharpe in the copy, and verify both:

```bash
cp -R "$WORK/ledger" "$WORK/tampered"
venv/bin/python - "$WORK" <<'EOF'
import pathlib, re, sys
sys.path.insert(0, ".")
from src.research import trials

work = pathlib.Path(sys.argv[1])
shard = next((work / "tampered").glob("TR-*.jsonl"))
text = shard.read_text()
shard.write_text(re.sub(r'"sharpe":-?[0-9.]+', '"sharpe":1.9999', text, count=1))
for name in ("ledger", "tampered"):
    report = trials.verify_ledger(work / name, require_closed=True)[0]
    print(f"{name:<9} ok={report.ok}  {'; '.join(report.errors) or 'chain intact'}")
EOF
```

<!-- tutorial: expected -->
```text
ledger    ok=True  chain intact
tampered  ok=False  row 3: hash chain broken (row edited, removed or reordered)
```

Each row carries the hash of the row before it, so changing a recorded result — or deleting an
inconvenient trial — breaks the chain from that row on. In this repository CI runs the
`--against origin/development` form on pushes to `development`, `claude/**` and `fix-**` branches
and on pull requests, so a rewrite of anything already merged fails the build.

## 6. Clean up

```bash
rm -rf "$WORK"
```

---

## What you can reuse

| Idea | Where it lives | Use it for |
|---|---|---|
| Every evaluator call is a trial, written *before* its result exists | `open_run()`, `Run.trial()`, `Trial.complete()` in [`src/research/trials.py`](../../src/research/trials.py); any directory via `ledger_dir=` | counting a search you run anywhere — a notebook, a sweep, a grid |
| Hash-chained, append-only shards | `verify_ledger()`; `tools/trial_ledger.py verify --against <ref>` in CI | making "we only tried three things" checkable |
| Deflate by the family, with clustered variants counted once | `deflate_candidate(..., ledger_dir=)` in [`src/research/deflation.py`](../../src/research/deflation.py); the effective-N estimate in [`significance.py`](../../src/research/significance.py) | judging a winner by the search that found it |
| Wiring guard: no uncounted evaluator call | `tests/test_producer_ledger_wiring.py` | keeping the count complete as code grows |

## What this does not establish

- That the DSR is the right gate for every family. Here it treats heterogeneous ideas as
  selection noise; after a measured size-and-power study, this base made familywise SPA its
  multiple-testing stage and the DSR a diagnostic
  ([`DEFLATION_RULE_QUESTION.md`](../research/DEFLATION_RULE_QUESTION.md),
  [LESSONS §5](../LESSONS.md#5-count-every-trial--and-measure-the-power-of-your-multiplicity-rule-before-trusting-it)).
- Anything about real strategies: section 3's data is synthetic noise.
- That a complete ledger makes a result true. It makes the search visible; the result still has to
  survive its frozen protocol, benchmark and objections ([`CONTRIBUTING.md`](../../CONTRIBUTING.md)).

## Where to go next

- [Tutorial 1](01-index-revision-to-corporate-action.md) — point-in-time event data.
- [Reproduction index R14–R16](../REPRODUCE.md#r14-is-the-record-of-every-trial-intact) — the
  ledger, deflation and governance checks, with what each shows.
- [`docs/METHODS.md` §6–7](../METHODS.md#6-multiple-testing) — SPA, the multiplicity charge and
  the admission gate.
