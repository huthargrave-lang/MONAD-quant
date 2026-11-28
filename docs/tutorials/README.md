# Tutorials

Runnable walkthroughs for an outside researcher's first visit. Each one starts from a clean
checkout, uses only inputs committed to the repository, writes only to a disposable directory,
and ends with what you can reuse elsewhere and what the study does *not* establish.

| # | Tutorial | Problem it solves | Needs | Time |
|---|---|---|---|---|
| 1 | [A revised index announcement, and the stock that stopped trading](01-index-revision-to-corporate-action.md) | Point-in-time event data: keep a backtest from knowing an index change before it was published, and label a deleted stock by what holders actually received (cash, successor shares, nothing) instead of dropping it | Python 3.11+, no packages, offline | ~10 min |
| 2 | [Count every trial: how a search manufactures a Sharpe ratio](02-count-every-trial.md) | Multiple testing: verify and deflate the committed record of every backtest, then run a search on synthetic noise and see its winner judged against the whole search versus alone | the research venv (numpy, pandas), offline | ~10 min |
| 3 | [Execution assumptions: what a bracket must win, and what one cost number misses](03-execution-assumptions.md) | Execution modelling: the break-even win rate of a bracket after costs, why reward-to-risk is not enough, how a median-price cost under-charges a dip-buyer's real trades, and what a stop does not bound | Python 3.11+, no packages, offline | ~5 min |
| 4 | [Choose the benchmark: one trend filter judged against zero, the 60/40, and its family](04-choose-the-benchmark.md) | Benchmark design: why a static 60/40 clears a zero bar on beta alone, the active series against it, how a drawdown advantage can rest on one crisis, a familywise test over the whole search, and the matched-risk comparison from a recovered cash series, all from return series committed with the trial ledger | the research venv (numpy, pandas), offline | ~10 min |

**Each tutorial is a test.** `tests/test_tutorials.py` runs every command block with
[`tests/tutorial_check.py`](../../tests/tutorial_check.py) and fails if a command errors, an
output differs from the expected block printed beneath it, or the run leaves the checkout
modified. Check one yourself:

```bash
python3 tests/tutorial_check.py docs/tutorials/01-index-revision-to-corporate-action.md
```

**What "reproduce" means here.** A tutorial demonstrates a method on committed fixtures or
committed derived data (tutorial 4's return series); it is not a fresh replay of an empirical
result. For which results you can re-run, and with what data, see the
[reproduction index](../REPRODUCE.md).

## Writing a tutorial

- Name it `NN-short-slug.md` so the checker and the test find it.
- Put every command in a ```` ```bash ```` block, run from the repository root. Blocks run in
  order in one shell (`set -euo pipefail`), so a variable set early (`WORK="$(mktemp -d)"`) is
  visible later and a command that fails anywhere in a pipeline fails the check. To show the
  first lines of a long output, use `sed -n 1,3p` rather than `head`, which can cut a tool off
  mid-write (`tools/ctx.py` handles that; most tools do not).
- Put the expected stdout in a ```` ```text ```` block directly after, preceded by the HTML
  comment `<!-- tutorial: expected -->`. A line that is exactly `...` matches any number of
  lines; `...` inside a line matches any text on that line. Pin at least three outputs.
- Precede a block that must not run in the check (cloning the repository, a server, anything
  that needs the network or credentials) with `<!-- tutorial: skip -->`, and say in the prose
  what it needs.
- Label any synthetic or placeholder input as such where it appears. Cite every figure to a
  committed file or a research-web node (`python3 tools/ctx.py web <ID>`).
- Add a row to the table above.
