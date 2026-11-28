# Reproduction index

*Which results in this base can you re-run, with which data, and what does a successful run
actually show?*

The compendium lists 200+ studies and the research web 600+ nodes. Not all of them can be
re-run from a clone, and "it ran" means different things for different studies. This index
answers three questions for a representative set of entries — what each one's command needs,
what it prints, and what that proves — and records what was verified, when, and how. The
[appendix](#appendix-every-study-writeup-with-a-reproduce-line) classifies every one of the 54
writeups whose header carries a Reproduce command.

**Verified for this edition:** 2026-11-28, from a fresh clone, with networking disabled
(`unshare -n`) and an empty private `/tmp`, on Python 3.13.18 (stdlib-only entries also on
3.11.18); git-history figures (R20) from a full, unshallowed clone. Public data hosts (Yahoo, FRED, SEC, Nasdaq) were unreachable from that environment,
so **no entry below was freshly replayed from a vendor or government source**; those rows say
so. Every command block is re-run by `tests/test_tutorials.py` on every test run, so its
expected output stays true or the suite fails — except blocks whose command ends in a
`# public network`, `# private snapshot` or `# not obtainable` comment, which need inputs a clean clone lacks.

## What the labels mean

**Kind of result** — what a successful run demonstrates:

| Label | A successful run shows | It does not show |
|---|---|---|
| **Fixture demonstration** | the tool, run on a small committed fixture, produces the recorded labels and figures | that the fixture's facts were re-read from their sources |
| **Integrity check** | committed records are intact: hash chains verify, history is append-only, the graph lints clean | that the records' claims are true |
| **Recomputation** | a figure follows from committed constants or committed derived data | the underlying measurement; only its arithmetic |
| **Fresh replay** | the result re-measured from source data | — but it needs inputs the clone does not hold, and a vendor revision can change the answer |
| **Archived result** | — the inputs that produced it are not available from the repository; the committed artifacts, hashes and writeup are the record | |
| **Protocol** | a frozen design with its pass criterion; there is no result yet | |

**Inputs** — what the command reads:

| Label | Meaning |
|---|---|
| **Committed** | everything is in the clone; no network, no keys |
| **Public network** | a live fetch from a named public host; no snapshot is kept, so a later fetch can differ |
| **Private snapshot** | exact content-addressed bytes in the git-ignored `local_research_data/` store (or a sha-pinned cache), obtainable only from a collaborator's export (`tools/data_inventory.py import`); a rebuild that hashes differently cannot replay the result ([`research/data/README.md` §4](research/data/README.md#4-getting-the-private-store)) |
| **Not obtainable** | the inputs existed only where the study ran (files never committed, temporary caches); the repository may record some of their hashes, but neither it nor any store export holds the bytes, so the result is archived |

**Setup.** Entries marked *stdlib* need only Python 3.11+. The others need the research
environment: `python3 -m venv venv && venv/bin/pip install -r requirements.txt -r requirements-dev.txt`.
Every block runs from the repository root; set a scratch directory first:

```bash
WORK="$(mktemp -d)"
```

## Start here: which data sets does your checkout hold?

Every frozen data set is named by the sha-256 of its bytes, and the inventory says which ones
are committed and which are private, absent, or present in your local store
([`research/data/README.md`](research/data/README.md)). Run it first: it tells you which of the
private-snapshot entries below you could replay. Stdlib.

```bash
python3 tools/data_inventory.py | tail -2
```

<!-- tutorial: expected -->
```text
... data sets, ... MB committed; restricted and public: 0 (0.0 MB), cited by 0 trials
private: ... data sets cited by ... trials; ... in the local store (...), ... absent
```

On 2026-11-28 a clean clone reported **38 data sets: 7 committed and public, 31 private and
absent, cited by 267 trials**. The pinned invariant is `restricted and public: 0` — no vendor
bytes without a redistribution right sit in the public tree (`tests/test_private_store.py`
asserts it). `python3 tools/data_inventory.py verify` checks every present file against its
name; on a clean clone it lists each absent private file with its restore command and exits 1.

## Summary

Entry numbers are stable, so links to them keep working: a new entry takes the next number
and is filed under its topic.

| # | Reader's question | Study | Kind | Inputs | Verified 2026-11-28 |
|---|---|---|---|---|---|
| [R1](#r1-what-did-an-index-announcement-say-on-each-day) | What did an index announcement say on each day? | IX-01 | Fixture demonstration | Committed | ran, matches |
| [R2](#r2-what-did-holders-of-a-vanished-stock-receive) | What did holders of a vanished stock receive? | CA-00 | Fixture demonstration; coverage is archived | Committed; coverage needs public network | outcome ran, matches; coverage not replayable |
| [R3](#r3-when-did-each-corporate-action-fact-become-knowable) | When did each corporate-action fact become knowable? | CA-01 | Fixture demonstration | Committed | ran, matches |
| [R4](#r4-do-index-additions-and-deletions-move-prices-predictably) | Do index additions and deletions move prices predictably? | IX-00 | Recomputation (pooling); batch figures need a fresh replay | Public network | guards and pooling ran; batches not replayable |
| [R5](#r5-can-sec-acceptance-times-be-turned-into-tradable-times-without-sec-access) | Can SEC acceptance times be turned into tradable times without SEC access? | EDGAR ledger | Fixture demonstration (code only; no ledger rows exist) | Committed | 71 tests ran |
| [R6](#r6-how-much-overnight-loss-does-an-exact-stop-backtest-hide) | How much overnight loss does an exact-stop backtest hide? | Studies #16–69 | Archived result | Not obtainable | fails cleanly at its input check |
| [R7](#r7-what-win-rate-does-a-bracket-need-to-break-even-after-costs) | What win rate does a bracket need to break even after costs? | F179 | Recomputation | Committed (stdlib) | ran, matches |
| [R8](#r8-does-one-fixed-cost-per-backtest-get-a-dip-buyers-trading-costs-right) | Does one fixed cost per backtest get a dip-buyer's costs right? | F242 / F245 | Recomputation | Committed (stdlib) | ran; matches F245's corrected figures, not F242's |
| [R9](#r9-does-an-active-daily-mean-reversion-engine-beat-a-static-6040) | Does an active daily mean-reversion engine beat a static 60/40? | Study #2 (D6) | Fresh replay | Public network | not replayable here; exits 2 cleanly |
| [R10](#r10-does-a-held-to-maturity-bond-ladder-really-have-no-drawdown) | Does a held-to-maturity bond ladder really have no drawdown? | Study #12 | Fresh replay; `--selfcheck` is a fixture demonstration | Public network; self-check committed | self-check ran; study not replayable |
| [R11](#r11-do-the-static-mix-conclusions-survive-the-other-stockbond-correlation-regime) | Do the static-mix conclusions survive the other stock–bond correlation regime? | Study #13 | Fresh replay | Public network | not replayable here; exits 2 cleanly |
| [R12](#r12-how-wide-is-the-uncertainty-around-a-backtests-headline-numbers) | How wide is the uncertainty around a backtest's headline numbers? | `src/backtest/uncertainty.py` | Synthetic demonstration | Committed | ran, deterministic |
| [R13](#r13-do-log--and-simple-return-sharpe-ratios-differ-enough-to-matter) | Do log- and simple-return Sharpe ratios differ enough to matter? | F147 / F153 | Recomputation | Committed (stdlib) | ran; one count differs from the node |
| [R21](#r21-does-any-daily-timing-rule-beat-a-static-6040) | Does any daily timing rule beat a static 60/40? | F404704 | Recomputation, including the post-hoc vol-matched diagnostic from a recovered cash leg | Committed (derived return series; prices private) | ran, matches |
| [R14](#r14-is-the-record-of-every-trial-intact) | Is the record of every trial intact? | Trial ledger | Integrity check | Committed (stdlib) | ran, 0 invalid |
| [R15](#r15-what-is-a-recorded-result-worth-after-deflating-by-its-familys-search) | What is a recorded result worth after deflating by its family's search? | Trial ledger | Recomputation | Committed | ran |
| [R16](#r16-what-is-registered-objected-to-and-admitted) | What is registered, objected to and admitted? | Governance records | Integrity check | Committed | ran, matches |
| [R17](#r17-does-the-cef-discount-search-report-replay) | Does the CEF-discount search report replay? | H404702 | Recomputation, but needs private bytes | Private snapshot | exits 2 with the restore command |
| [R18](#r18-is-the-evidence-graph-consistent-and-what-does-it-currently-conclude) | Is the evidence graph consistent, and what does it currently conclude? | Context Kit | Integrity check | Committed (stdlib) | ran, 0 problems |
| [R19](#r19-can-the-kit-run-on-a-research-web-that-is-not-this-one) | Can the kit run on a research web that is not this one? | `examples/minimal-research-web/` | Fixture demonstration | Committed (stdlib) | ran, matches its README verbatim |
| [R20](#r20-how-much-of-the-corpus-traces-to-its-evidence-and-how-often-are-claims-revised) | How much of the corpus traces to its evidence, and how often are claims revised? | EPI-00, NUM-00 | Integrity check of the current web | Committed (stdlib) | ran; figures are of today's web, not the writeups' |

---

## Point-in-time events and corporate actions

### R1. What did an index announcement say on each day?

**Study:** [IX-01](research/IX01_nasdaq_2023_revision_ledger.md) · nodes `E101`, `F112`, `D13` ·
walkthrough: [tutorial 1](tutorials/01-index-revision-to-corporate-action.md).
**Kind / inputs:** fixture demonstration · committed
([`ix00_ndx_2023_revision_fixture.json`](research/data/ix00_ndx_2023_revision_fixture.json)) · stdlib.

```bash
python3 tools/research_event_ledger.py build --db "$WORK/events.sqlite3" > /dev/null
for REV in ndx-2023-12-r1 ndx-2023-12-r2; do
  python3 tools/research_event_ledger.py as-of --db "$WORK/events.sqlite3" --revision "$REV" \
    | python3 -c 'import json, sys; s = json.load(sys.stdin); print(s["as_of_revision_id"], len(s["events"]), "events, tradable", s["first_tradable_at"])'
done
```

<!-- tutorial: expected -->
```text
ndx-2023-12-r1 12 events, tradable 2023-12-11T09:30:00-05:00
ndx-2023-12-r2 14 events, tradable 2023-12-13T09:30:00-05:00
```

**Shows:** the ledger keeps both knowledge states and their tradable clocks. **Does not show:**
that Nasdaq's press releases say what the fixture says — that is a reading of two public
documents linked from the study, not re-fetched here.

### R2. What did holders of a vanished stock receive?

**Study:** [CA-00](research/CA00_corporate_action_outcome_lab.md) and
[its terminal-value and coverage record](research/CA00_terminal_value_and_coverage.md) · nodes
`E102`, `F113`, `F115`, `D14`.
**Kind / inputs:** the outcome labels are a fixture demonstration on committed SEC-derived facts
([`ca00_corporate_action_fixture.json`](research/data/ca00_corporate_action_fixture.json)),
stdlib. The free-provider coverage figure (`F113`: 7 of 12 price roles) is an **archived
result**: it came from two live Yahoo queries on 2026-07-24, no price bytes were kept, and only
the decision record [`ca00_free_provider_coverage.json`](research/data/ca00_free_provider_coverage.json)
is committed.

```bash
python3 tools/corporate_action_outcome_lab.py outcome --id cash-merger:SGEN:2023-12-14 \
  | python3 -c 'import json, sys; r = json.load(sys.stdin); print(r["status"], r["terminal_value_usd_per_subject_share"])'
python3 -c 'import json; a = json.load(open("docs/research/data/ca00_free_provider_coverage.json")); print("archived coverage:", a["resolved_price_roles"], "of", a["required_price_roles"], "roles;", a["actions_complete"], "of", a["actions_total"], "actions")'
python3 -m unittest tests.test_f115_f113_terminal_value_and_coverage 2>&1 | tail -1
```

<!-- tutorial: expected -->
```text
resolved 229.0
archived coverage: 7 of 12 roles; 3 of 8 actions
OK
```

**Shows:** SGEN's terminal value follows from the fixture's cash leg; the zero-value rule and
the 7/12 and 3/8 totals are consistent with the committed decision rows (the guard test
re-derives them). **Does not show:** the coverage itself. Re-measuring it needs Yahoo and the
`yfinance` package, and the answer depends on the day:

<!-- tutorial: skip -->
```bash
venv/bin/python tools/corporate_action_outcome_lab.py coverage --summary-only   # public network
```

> **Fixed 2026-11-28.** Without network access this command used to exit 0 and report 0 of 12
> roles resolved — indistinguishable from "the provider has none of these". It now exits 2 and
> prints no coverage result when no download attempt returned a row
> (`tests/test_repro_entry_points.py`).

### R3. When did each corporate-action fact become knowable?

**Study:** [CA-01](research/CA01_sec_form25_state_machine.md) and
[the clock-separation record](research/CA01_state_vector_clock_separation.md) · nodes `E103`,
`F114`, `D15`.
**Kind / inputs:** fixture demonstration · committed
([`ca01_sec_state_machine_fixture.json`](research/data/ca01_sec_state_machine_fixture.json):
three action chains, SEC acceptance times transcribed, no filings fetched) · stdlib.

```bash
python3 tools/sec_corporate_action_state_lab.py build --db "$WORK/sec-states.sqlite3" \
  | python3 -c 'import json, sys; b = json.load(sys.stdin); print(b["chain_count"], "chains,", b["assertion_count"], "assertions,", b["post_effective_observation_count"], "observed after their effective date, longest lag", b["max_calendar_day_confirmation_lag"], "days")'
python3 tools/sec_corporate_action_state_lab.py snapshot --id 'cash-merger:TWTR:2022-10-27' --as-of '2022-10-28T09:00:00-04:00' \
  | python3 -c 'import json, sys; s = json.load(sys.stdin); print("effective:", {k: v["state_value"] for k, v in sorted(s["effective_state_vector"].items())}); print("known:", s["knowledge_vector"]["listing"]["state_value"])'
```

<!-- tutorial: expected -->
```text
3 chains, 27 assertions, 7 observed after their effective date, longest lag 68 days
effective: {'reporting': 'form25_nse_filed', 'security_rights': 'cash_claim_54_20_usd', 'transaction': 'completed'}
known: removal_scheduled
```

**Shows:** the figures in the writeup (3 chains, 27 assertions, 7 post-effective observations,
a 68-day longest lag) follow from the fixture, and a scheduled future state (`removal_scheduled`)
is known without being treated as effective. **Does not show:** the acceptance timestamps
against EDGAR itself.

### R4. Do index additions and deletions move prices predictably?

**Study:** [IX-00](research/IX00_index_membership_event_lab.md),
[cross-batch reconciliation](research/IX00_f109_cross_batch_reconciliation.md),
[recent complete panel](research/IX00_ndx_recent_complete_panel.md) · nodes `E97`–`E100`,
`F108`–`F111`.
**Kind / inputs:** the batch-level event returns need a **fresh replay** from Yahoo (public
network; every mode of `tools/index_membership_event_pilot.py` fetches, and per `F110` even two
same-day refreshes give different input bytes). What reproduces offline is a **recomputation**:
the guard tests bind the web's figures to the committed per-batch artifacts and re-derive the
pooled panel. Needs the research environment.

```bash
venv/bin/python -m unittest tests.test_f109_cross_batch_reconciliation tests.test_f111_ndx_panel_figures tests.test_e100_figures_and_measurement_floor tests.test_f110_hash_discipline tests.test_index_membership_event_pilot 2>&1 | tail -1
```

<!-- tutorial: expected -->
```text
OK
```

<!-- tutorial: skip -->
```bash
venv/bin/python tools/index_membership_event_pilot.py --batch ndx-2024-12   # public network
```

**Shows:** the pooled figures (for example the −0.3752 pp addition-minus-deletion difference,
first open to implementation close) follow from the committed batch summaries. **Does not
show:** the batch measurements. Offline, the pilot prints yfinance's misleading "possibly
delisted" lines and then exits 2 with "no usable price data — price download returned no rows"
(until 2026-11-28, a `RuntimeError` traceback). No committed tool generates the pooled panel
file itself; the pooling is re-derived in the tests.

### R5. Can SEC acceptance times be turned into tradable times without SEC access?

**Study:** [`docs/EDGAR_LEDGER.md`](EDGAR_LEDGER.md),
[the D-2 decision record](research/EDGAR_LEDGER_QUESTION.md) · nodes `D297802`, `F297802`.
**Kind / inputs:** fixture demonstration of the code path: the production SGML parser and
`tradable_time` run over the committed FD-00 clock fixtures plus synthetic SEC formats and
local git repositories · committed · stdlib, plus `git`.

```bash
GIT_CONFIG_GLOBAL=/dev/null python3 -m unittest tests.test_edgar_ledger tests.test_edgar_ledger_workflow 2>&1 | tail -3
```

<!-- tutorial: expected -->
```text
Ran 71 tests in ...s

OK
```

**Shows:** `F297802`'s "71 tests, zero network" (61 + 10). `GIT_CONFIG_GLOBAL=/dev/null` keeps a
reader's own git settings (commit signing, for example) out of the eight tests that make
commits. **Does not show:** any ledger content — **no ledger rows exist yet**. The ledger lives on
a separate, orphan `edgar-ledger` branch filled by a GitHub Actions job; on 2026-11-28 that branch
held only its bootstrap README (`2b9f67f`, 2026-10-30: "no data row until a probe passes"). A
default clone includes `origin/edgar-ledger`; a single-branch or shallow clone does not (`git fetch
origin edgar-ledger`). The tools live on `development`, so to check a populated ledger, check the
branch out elsewhere and pass `--ledger <that checkout>/data/edgar_ledger`. Without one, `tools/edgar_ledger.py verify` checks
nothing — since 2026-11-28 it says so on stderr instead of letting "0 problem(s)" read as a pass.

---

## Execution risk

### R6. How much overnight loss does an exact-stop backtest hide?

**Study:** [study #16, overnight gap risk](research/D6_overnight_gap_risk_study.md) and the
execution-risk program (#16–69) whose writeups run `tools/overnight_gap_risk_study.py` · nodes
`E40`, `F47`, `F50`, `F53`; [`docs/LESSONS.md` §6](LESSONS.md#6-a-tight-stop-does-not-bound-overnight-risk-in-a-leveraged-etf-gap-tails-scale-with-leverage).
**Kind / inputs:** **archived result** · not obtainable. The tool needs four derived CSVs that
were never committed (a blanket `*.csv` ignore rule blocked them) *and* six sha-pinned Yahoo
caches under `/tmp` captured 2026-07-23 (listed in
[`overnight_gap_input_manifest_2026.json`](research/data/overnight_gap_input_manifest_2026.json),
`raw_bytes_committed: false`). No private-store export holds them either. Committing the four
CSVs alone would not make it run.

<!-- tutorial: skip -->
```bash
venv/bin/python tools/overnight_gap_risk_study.py --selfcheck --json "$WORK/gap-program.json"   # not obtainable
```

Offline it stops in under a second with a clean message — `missing 4 required research
artifact(s): …` — and writes nothing. Without `--selfcheck` it skips that check, tries Yahoo,
and exits 2 with "no usable price data" (until 2026-11-28, a traceback). **What a clone can check:** `--audits` runs 17 of the 18 source
tripwires that compare quoted engine code with the live source; that is a code-citation check,
not a replay of any market-data figure. The headline figures (total return at fixed 10% sizing of −5.17%
with exact-stop fills versus −10.15% with gap-aware fills; 34 of 127 overnight holds opening
through the stop) stand on the
writeup and the web, not on a run a reader can repeat.

### R7. What win rate does a bracket need to break even after costs?

**Study:** [F179 break-even table](research/F179_breakeven_table.md) · nodes `F179`, `F220`,
`F17`.
**Kind / inputs:** recomputation · committed (`config.ASSETS` band constants) · stdlib.
Walkthrough: [tutorial 3](tutorials/03-execution-assumptions.md), section 1.

```bash
python3 -m unittest tests.test_f179_breakeven_table 2>&1 | tail -1
python3 -c '
import config
band = config.ASSETS["QQQ_HOURLY"]
t, s = band["target_gain_pct"], band["stop_loss_pct"]
for bp in (0, 2, 5):
    c = bp / 10000
    print(f"QQQ_HOURLY at {bp} bp round trip: break-even win rate {(s + c) / ((t - c) + (s + c)):.1%}")
'
```

<!-- tutorial: expected -->
```text
OK
QQQ_HOURLY at 0 bp round trip: break-even win rate 33.3%
QQQ_HOURLY at 2 bp round trip: break-even win rate 38.9%
QQQ_HOURLY at 5 bp round trip: break-even win rate 47.2%
```

**Shows:** the table's cells follow from the configured bands (the writeup's QQQ_HOURLY row
reads 33.3% / 38.9% / 47.2%). **Does not show:** realised win rates — the writeup's scope
section says so.

### R8. Does one fixed cost per backtest get a dip-buyer's trading costs right?

**Study:** [F242 cost model](research/F242_cost_model_point_estimate.md), with its numeric
correction in [F245 § "A correction to F242"](research/F245_bracket_nonfill_root_cause.md) ·
nodes `F242`, `F245`, `H24`, `H25`.
**Kind / inputs:** recomputation from committed derived data — the archived paper run's
`signal_history.jsonl` (543 TQQQ bars) and `trades.jsonl` (65 trades) under
`data/live_runs/archive_2026-06-18_pre_clean_run/` · committed · stdlib. Walkthrough:
[tutorial 3](tutorials/03-execution-assumptions.md), section 2.

```bash
python3 -m unittest tests.test_f242_cost_model_point_estimate 2>&1 | tail -1
```

<!-- tutorial: expected -->
```text
OK
```

**Shows:** the median-price cost scalar understates the cost of the trades this strategy
actually takes, because a dip-buyer enters below the window median. Every figure in the writeup
recomputes exactly **except two that F245 corrected**: the trade-level understatement is
**11.1%** (the F242 writeup and node still say 10.7%) and the trade entry median is **$61.76**
(not $61.87); the guard pins the corrected 11.1%. **Does not show:** that `sweep.py` still uses
the median-point model — the guard rebuilds that model from `src/optimization/sweep_costs.py`
rather than reading `sweep.py`.

---

## Portfolio and backtest methodology

### R9. Does an active daily mean-reversion engine beat a static 60/40?

**Study:** [study #2, active vs 60/40](research/D6_active_vs_6040_study.md), building on
[study #1](research/D6_power_equivalence_study.md) · nodes `E26`, `F35`, `E25`, `F34`, `D6`;
[`docs/LESSONS.md` §2](LESSONS.md#2-a-real-signal-is-not-a-tradable-edge-the-benchmark-that-kills-most-timing-is-a-trivial-static-blend).
**Kind / inputs:** fresh replay · public network. Two Yahoo adjusted-close panels
(17 tickers from 2014; five from 2000) are fetched into `/tmp` caches; neither is committed and
no sha manifest pins them, so a run today re-measures rather than replays (`F139` makes the same
point for the whole daily-MR arc).

<!-- tutorial: skip -->
```bash
venv/bin/python tools/power_study_6040.py   # public network: query1.finance.yahoo.com
```

**Recorded:** ΔSharpe (active − 60/40) −0.17 over 2014–2026 and −0.26 over 2002–2026 (the long
window, sliced to IEF's inception), 95% CIs
[−0.56, +0.24] and [−0.58, +0.05]. **Verified here:** not replayable (Yahoo unreachable). The
writeup's "every reported number reproduces byte-identically" holds only for identical cache
bytes; `docs/METHODS.md` §10 records these figures drifting between capture and a later re-run
(0.86 → 0.84, 0.69 → 0.68). Offline, `tools/mr_daily_lab.py gonogo` and `tools/power_study.py`
stop with a clean "no usable price data" message and leave no stub in `/tmp` (the REPRO-00
guard); `power_study_6040.py` itself stopped with a raw `EmptyFetchError` traceback until
2026-11-28, and now does the same (exit 2).

### R10. Does a held-to-maturity bond ladder really have no drawdown?

**Study:** [study #12, bond ladder](research/D6_bond_ladder_study.md) · nodes `E36`, `F45`;
[`docs/LESSONS.md` §11](LESSONS.md#11-high-yield-is-not-low-drawdown-and-a-held-to-maturity-ladders-0-drawdown-is-definitional).
**Kind / inputs:** the study is a **fresh replay** · public network (Yahoo constant-maturity
yields `^IRX`/`^FVX`/`^TNX`/`^TYX` fetched with `period="max"`, 19 ETFs, and FRED `CPIAUCSL`;
none of the three caches is committed or pinned). `--selfcheck` is a fixture demonstration of
the zero-coupon identities the ladder math rests on, and needs no data.

```bash
venv/bin/python tools/bond_ladder_study.py --selfcheck
```

<!-- tutorial: expected -->
```text
[selfcheck OK] zero held to maturity returns entry yield exactly; price falls when yield rises.
```

<!-- tutorial: skip -->
```bash
venv/bin/python tools/bond_ladder_study.py   # public network: Yahoo and FRED
```

**Shows:** the bond math (a zero held to maturity returns its entry yield; price falls when the
yield rises). **Does not show:** any study figure — the ladder's −13.69% mark-to-market drawdown,
the −14.05% duration-matched control or the −19.1% real loss. Until 2026-11-28 `--selfcheck`
fetched the yields before checking the flag, so it too needed Yahoo; it no longer does. Because
the yields are fetched with no end date, a replay today covers a longer span than the recorded
run and can differ.

### R11. Do the static-mix conclusions survive the other stock–bond correlation regime?

**Study:** [study #13, correlation regime](research/D6_correlation_regime_study.md) · node `F46`;
[`docs/LESSONS.md` §10](LESSONS.md#10-historical-6040-statistics-are-a-regime-forward-they-are-weaker-and-the-ballast-is-an-irreducible-regime-bet).
**Kind / inputs:** fresh replay · public network: Yahoo (`^GSPC`, `SPY`, `IEF`, yield indices,
`TIP`), FRED (`CPIAUCSL`, `DFII10`) and the Shiller data set from `raw.githubusercontent.com`.

<!-- tutorial: skip -->
```bash
venv/bin/python tools/correlation_regime_study.py --selfcheck   # public network
```

**Verified here:** not replayable; offline it exits 2 with "no usable price data" (until
2026-11-28, a `ConnectionError` traceback). **Note:** `--selfcheck` validates only the data
build — the synthetic equity, bond and CPI series must correlate above 0.97, 0.90 and 0.95 with
SPY, IEF and Shiller CPI — and returns before any study cut, so it reproduces none of `F46`'s
figures; only the full run computes them.

### R12. How wide is the uncertainty around a backtest's headline numbers?

**Study:** the shared module [`src/backtest/uncertainty.py`](../src/backtest/uncertainty.py)
(node `E24`); [`docs/METHODS.md` §5](METHODS.md#5-uncertainty).
**Kind / inputs:** synthetic demonstration · committed · needs numpy and pandas.

```bash
venv/bin/python -m src.backtest.uncertainty
```

<!-- tutorial: expected -->
```text
Uncertainty bands (95% CI, n=83 trades):
  Sharpe ............ 0.967  [0.429, 1.752]
  Total return ...... +51.69%  [+16.69%, +118.27%]
  Win rate .......... 49.4%  [38.8%, 60.1%]
  Final equity ...... $151,687  [$103,717, $226,405]
  Max drawdown ...... -7.82%  [-20.34%, -5.55%]
  P(end below start)  1.7%
```

**Shows:** the module's four bands — single-series block bootstraps of Sharpe and total return,
a Jeffreys posterior on win rate, and a Monte-Carlo equity band — on a hard-coded synthetic
83-trade stream (seeded, so the output is exact). **Does not show:** any research figure, or the
*paired* difference bootstrap behind the studies' ΔSharpe confidence intervals. That design
(the same block starts for both legs, block 20, B = 5000, seed 0) is
`paired_sharpe_diff_boot()` in [`tools/power_study.py`](../tools/power_study.py); the shared
module has no two-leg function and defaults to B = 2000.

### R13. Do log- and simple-return Sharpe ratios differ enough to matter?

**Study:** the return-convention lab (nodes `E116`, `F147`, `F153`;
[`docs/LESSONS.md` §9](LESSONS.md#9-two-metric-conventions-in-one-corpus-silently-make-its-numbers-incommensurable)).
**Kind / inputs:** recomputation · committed (the lab quotes the committed D6 tables; `verify`
draws seeded random covariances) · stdlib.

```bash
python3 tools/return_convention_lab.py verify | tail -1
python3 tools/return_convention_lab.py implied | tail -1
python3 tools/return_convention_lab.py sites | grep -E "^  (correct|other-scope|wrong)"
```

<!-- tutorial: expected -->
```text
VERDICT: bound HOLDS
a disclosed gap of ~0.01 would require a portfolio volatility of 2.00%
  correct     : 3   the corpus states the gap accurately, and FIRST
  other-scope : 2   about the OUTER blending step, not the leg-level gap
  wrong       : 5   one sentence, copy-pasted verbatim
```

**Shows:** the identity's floor (+0.057 at the portfolio's implied 11.30% volatility; the
corpus's disclosed "~0.01" would need a 2% volatility portfolio) and the bound's numerical check
(20,000 trials, tightest ratio 1.000038). **Does not show:** the 0.70 (log) and 0.82 (simple)
60/40 Sharpes themselves — they are constants quoted from two D6 tables whose pipelines need
Yahoo. **A count to reconcile:** `sites` classifies 5 wrong sites, while `F147` (and the tool's
own closing sentence) says the sentence was copied six times; the sixth copy,
`D6_voltarget_riskparity_study.md:90`, is named in `F147` but missing from the lab's site list.
Recorded in the 2026-11-28 handoff, not changed here.

### R21. Does any daily timing rule beat a static 60/40?

**Study:** [daily strategies through the accountable workflow](research/DAILY_STRATEGIES.md),
its first family · node `F404704` (supports `D6`, `F34`); walked through step by step in
[tutorial 4](tutorials/04-choose-the-benchmark.md).
**Kind / inputs:** recomputation · committed. The daily return series of the 27 frozen rules and
of the static 60/40 reference, net of costs, are committed with the trial ledger
(`research/trials/artifacts/`). The prices they were computed from are the private snapshot
`DS-32c992fb…`; only its manifest is committed. Needs numpy and pandas; about ten seconds.

```bash
venv/bin/python - <<'EOF'
import sys
sys.path.insert(0, ".")
from src.research import trials, allocation_stats as stats
from src.research.daily_trials import stored_returns

BENCHMARK, SEARCH = "TR-20261006T005053Z-9336581d", "TR-20261006T005054Z-9e4bbccf"   # 60/40, frozen grid
records = [r for r in trials.iter_trials() if r.run_id in (BENCHMARK, SEARCH)]
loaded = {key: stored_returns(s) for key, s in trials.load_returns(records).items()}
bench = loaded[BENCHMARK + "#0"]
active = {r.key: stats.active_series(loaded[r.key], bench) for r in records if r.run_id == SEARCH}
best = max(active, key=lambda key: stats.annualized_sharpe(active[key]))
print(f"{len(active)} rules; best active Sharpe {stats.annualized_sharpe(active[best]):+.2f} ({best})")
print("SPA family p at mean blocks 20, 63, 126:",
      ", ".join(f"{t['spa_pvalue']:.2f}" for t in stats.familywise(active, best)))
d = stats.deflate_active(active, best, calendar=bench.index, prior_trials=30)
print(f"active DSR {d.dsr:.4f}, N {d.n_trials:.0f} = {d.n_effective:.0f} effective + {d.prior_trials} prior")
EOF
```

<!-- tutorial: expected -->
```text
27 rules; best active Sharpe +0.02 (TR-20261006T005054Z-9e4bbccf#13)
SPA family p at mean blocks 20, 63, 126: 0.90, 0.90, 0.90
active DSR 0.0003, N 39 = 9 effective + 30 prior
```

**Shows:** `F404704`'s verdict statistics follow from the committed series. The best of the 27
rules against the 60/40 (trial #13, six-month dual momentum with IEF as the safe asset) has an
active Sharpe of +0.02. Hansen's SPA family p is 0.90 at all three block lengths. The active DSR
is 0.0003, with N 39: 9 effective series plus the 30 prior trials declared for that run (the
domain declares 51 today, `src/research/daily_domains.py`). **Does not show:** that the series
are right, since re-running the rules and the look-ahead check at 12 cuts needs the snapshot.
On a clean clone, `tools/daily_search.py --report-only --snapshot <full sha>` exits 2 with the
restore command. **The vol-matched figure** (+0.14 for the 200-day trend filter, SPA p
0.68–0.74), which `F404704` records as a diagnostic chosen after the results, not a test, needs a
cash series that is not committed on its own. [Tutorial 4](tutorials/04-choose-the-benchmark.md)
step 5 recovers it from the committed turn-of-month rule's cash-only sessions (exact on 3,699 of
4,861, carried forward on the rest) and matches the node to its two decimals. **Verified here:**
ran offline, matches the node; the vol-matched recomputation found by the 2026-11-28 second
review, which corrected this entry's first wording ("needs the snapshot's cash series").

---

## Trial ledger and governance

### R14. Is the record of every trial intact?

**Study:** [the trial ledger](research/trials/README.md) · [`docs/METHODS.md` §10](METHODS.md#10-reproducibility-and-its-limits);
[`docs/LESSONS.md` §5](LESSONS.md#5-count-every-trial--and-measure-the-power-of-your-multiplicity-rule-before-trusting-it).
**Kind / inputs:** integrity check · committed (140 hash-chained shards and their return
bundles; `--against` reads git history) · stdlib. This is the check CI runs.

```bash
python3 tools/trial_ledger.py verify --require-closed --against origin/development
python3 tools/trial_ledger.py stats --json \
  | python3 -c 'import json, sys; c = json.load(sys.stdin); print(len(c), "families,", sum(f["intents"] for f in c.values()), "trials attempted")'
```

<!-- tutorial: expected -->
```text
... shard(s) checked, 0 invalid; append-only vs origin/development: 0 violation(s)
... families, ... trials attempted
```

On 2026-11-28: **140 shards, 66 families, 956 trials attempted** (954 completed, 1 error, 1
abandoned), matching the README's 2026-10-29 snapshot; nothing has been appended since
2026-10-09. The counts are wildcards in the check because they grow; the zeros are pinned.
**Shows:** every attempt — winners, losers, errors — is recorded, chained, and unedited since it
reached `development`. **Does not show:** that any trial's result is right.

### R15. What is a recorded result worth after deflating by its family's search?

**Study:** [the trial ledger](research/trials/README.md), the deflated Sharpe in
[`docs/METHODS.md` §6](METHODS.md#6-multiple-testing) · nodes `H404702`, `F404713`.
**Kind / inputs:** recomputation from the committed return bundles · committed · needs numpy and
pandas. Walkthrough, with a synthetic search of your own: [tutorial 2](tutorials/02-count-every-trial.md).

```bash
venv/bin/python tools/trial_ledger.py deflate 'TR-20261006T034817Z-5245a64f#3' | sed -n 1,2p
```

<!-- tutorial: expected -->
```text
candidate   TR-20261006T034817Z-5245a64f#3
family      cef_discount.v1
```

On 2026-11-28 the full output read: 22 trials recorded in `cef_discount.v1` (15 distinct),
effective N 3.00, annualized Sharpe +0.731 over 5,938 days against an SR0 of +0.302 — what the
best of three zero-edge tries is expected to show — so **DSR 0.9769**. It changes whenever the
family records another trial; that is the point. **Note:** this is the raw-return DSR over the
family. The admission gate's figure for the same search trial (`F404713`, active DSR 0.9899)
is a different statistic computed by `tools/admit.py`, which replays the candidate on private
data.

### R16. What is registered, objected to and admitted?

**Study:** [pre-registrations](research/prereg/README.md), objections under
`research/refutations/`, the scorecard in [`docs/METHODS.md` §7](METHODS.md#7-pre-registration-and-admission).
**Kind / inputs:** integrity check · committed · needs pandas.

```bash
venv/bin/python tools/edge_scorecard.py | sed -n 1,3p
venv/bin/python tools/prereg.py verify --against origin/development
```

<!-- tutorial: expected -->
```text
trials recorded      ... across ... families
hypotheses           ... registered, ... admitted ...
objections           ... open, ... upheld
0 problem(s)
```

On 2026-11-28: 956 trials across 66 families; **4 hypotheses registered, 0 admitted** (all four
read "NOT EVALUATED" because no verdict records exist yet); 0 open objections, 3 upheld. Every
registration loads and none has been edited since it reached `development`. The read-only
commands are `edge_scorecard.py`, `prereg.py show <H>` and `prereg.py verify`; `prereg.py
register --commit` and `refute.py object` *write* records and reproduce nothing.

### R17. Does the CEF-discount search report replay?

**Study:** [CEF discount pilot](research/CEF_DISCOUNT_pilot.md),
[product protocol](research/CEF_PRODUCT_PROTOCOL.md) · nodes `H404702`, `F404713`.
**Kind / inputs:** a recomputation from the committed ledger *plus* two private snapshots — the
Yahoo price set `DS-18cef162…` and the CEFConnect NAV panel `CEFNAV-fd7099e2…` (full shas in
their committed manifests under `research/data/`) · private snapshot.

<!-- tutorial: skip -->
```bash
venv/bin/python tools/domain_search.py cef_discount --report-only \
  --snapshot 18cef1625c3c1697170f1eb87e5743d8fd702b2d3d3bdf12bb9ea30ea6383b6a \
  --panel fd7099e252ccd34aec6829b5617dface66318c8a3756808d95c4a21d6b19b35f   # private snapshot
```

**Verified here:** without the private store it exits 2 with the store's message — `no DS data
set 18cef1625c3c … restore the store with tools/data_inventory.py import <archive> or rebuild
them` (until 2026-11-28, inside a `SnapshotError` traceback). With the store imported it reads
the recorded search trial; the web records active Sharpe +1.44 and an active DSR of 0.9899 for
it. The tool needs the full 64-character shas; the 8-character prefixes in the web are not
accepted.

---

## The Context Kit

### R18. Is the evidence graph consistent, and what does it currently conclude?

**Study:** [`CONTEXT_KIT.md`](../CONTEXT_KIT.md), [`SCHEMA.md`](../SCHEMA.md),
[`docs/METHODS.md` §9](METHODS.md#9-the-evidence-graph).
**Kind / inputs:** integrity check · committed (`RESEARCH_WEB.md`, `context_map.json`, the
source tree's AST) · stdlib.

```bash
python3 tools/ctx.py web --lint | tail -1
python3 tools/ctx.py health | head -1
python3 tools/ctx.py why D6 | head -1
```

<!-- tutorial: expected -->
```text
  ... nodes | ... superseded | 0 problem(s) | 0 advisory
CONTEXT HEALTH    100/100  [████████████████████]
why D6 — GO/NO-GO: the active engine is not justified — recommend a static allocation
```

On 2026-11-28: 611 nodes, 19 superseded, 0 problems. **Shows:** no dangling links, no live node
relying on a superseded one, every first-party module mapped to an area. **Does not show:**
that the claims are correct — the lint polices consistency, not truth. `ctx web --live` lists the
current, non-superseded conclusions. `ctx perf` reads the paper trader's git-ignored database and
on a clone prints only "live performance is UNAVAILABLE"; it is not a source of the verdict.

### R19. Can the kit run on a research web that is not this one?

**Study:** [`examples/minimal-research-web/`](../examples/minimal-research-web/README.md) — a
seven-node software-benchmarking web with one supersession.
**Kind / inputs:** fixture demonstration · committed · stdlib.

```bash
python3 tools/ctx.py --repo examples/minimal-research-web web --lint | tail -1
python3 tools/ctx.py --repo examples/minimal-research-web why F1 | head -2
```

<!-- tutorial: expected -->
```text
  7 nodes | 1 superseded | 0 problem(s) | 0 advisory
why F1 — [SUPERSEDED by F3] Link-time optimisation cuts JSON serialisation time by 14%  [superseded]
  SUPERSEDED by F3 (data-fixed)
```

Every command in the example's README reproduced verbatim on 2026-11-28, including the "try
it" edit that makes the lint fail (exit 2) on a decision relying on a superseded finding.

---

## Epistemics of the corpus

### R20. How much of the corpus traces to its evidence, and how often are claims revised?

**Study:** [EPI-00](research/EPI00_epistemic_audit.md),
[NUM-00](research/NUM00_numeric_provenance.md) · nodes `E112` and related.
**Kind / inputs:** integrity check over the current web and its git history · committed ·
stdlib.

```bash
python3 tools/epistemic_audit_lab.py graph | python3 -c 'import json, sys; g = json.load(sys.stdin); print("reliance cycles:", len(g["reliance_cycles"]))'
python3 tools/numeric_provenance_lab.py census | sed -n 1p
```

<!-- tutorial: expected -->
```text
reliance cycles: 0
figures across ... nodes / ... docs: ...
```

**Read the dates, and use a full clone.** Both labs measure the web *as checked out*, so they do
not return the writeups' figures: EPI-00 was measured on 336 nodes; on 2026-11-28 the web has 611.
The revision and risk figures also read git history, so **they depend on clone depth**. On a full
clone (1,011 commits) on 2026-11-28: revision hazard 2.95e-4 per node-day [1.72e-4, 4.73e-4],
P(revised within a year) 10.2% [6.1%, 15.9%], reliance graph acyclic, and the most load-bearing
nodes by risk score F33, F28, F17 — so EPI-00's "F28 outranks F17" still holds. The same commands
on a shallow 275-commit clone gave 6.1% and ranked F17 first; the lab stamps a SHALLOW CLONE
warning in its report for this reason (`git fetch --unshallow` fixes it). NUM-00's census, which
reads only the committed tree, covers 5,918 figures across 597 nodes, of which 238 nodes (40%)
quote figures that reach no study document.

---

## Appendix: every study writeup with a Reproduce line

Of the 194 writeups under `docs/research/`, 54 open with a machine-readable `**Reproduce:**`
line. Each is listed here by the tool it names, with what that tool needs and what it did
offline from a clean clone on 2026-11-28 ("exits 2" means it printed "no usable price data" and
the reason, wrote no cache, and needs the named source to run). `tests/test_tutorials.py`
fails if a writeup gains a Reproduce line that this table does not cover. Writeups without such
a line — protocols, decision records, memos, and studies that give their command in the body —
are not classified here.

| Tool | Writeup(s) | Inputs | Offline, 2026-11-28 | Entry |
|---|---|---|---|---|
| `tools/research_event_ledger.py` | [`IX01_nasdaq_2023_revision_ledger`](research/IX01_nasdaq_2023_revision_ledger.md) | Committed | runs | [R1](#r1-what-did-an-index-announcement-say-on-each-day) |
| `tools/corporate_action_outcome_lab.py` | [`CA00_corporate_action_outcome_lab`](research/CA00_corporate_action_outcome_lab.md) | Committed; `coverage` needs Yahoo | runs; `coverage` exits 2 | [R2](#r2-what-did-holders-of-a-vanished-stock-receive) |
| `tools/sec_corporate_action_state_lab.py` | [`CA01_sec_form25_state_machine`](research/CA01_sec_form25_state_machine.md) | Committed | runs | [R3](#r3-when-did-each-corporate-action-fact-become-knowable) |
| `tools/index_membership_event_pilot.py` | [`IX00_index_membership_event_lab`](research/IX00_index_membership_event_lab.md) | Public network: Yahoo | exits 2 | [R4](#r4-do-index-additions-and-deletions-move-prices-predictably) |
| `tools/power_study.py` | [`D6_power_equivalence_study`](research/D6_power_equivalence_study.md) | Public network: Yahoo | exits 2 | — |
| `tools/power_study_6040.py` | [`D6_active_vs_6040_study`](research/D6_active_vs_6040_study.md) | Public network: Yahoo | exits 2 | [R9](#r9-does-an-active-daily-mean-reversion-engine-beat-a-static-6040) |
| `tools/static_product_study.py` | [`D6_static_product_study`](research/D6_static_product_study.md) | Public network: Yahoo | exits 2 | — |
| `tools/gold_oos_study.py` | [`D6_gold_oos_study`](research/D6_gold_oos_study.md) | Public network: Yahoo | exits 2 | — |
| `tools/vol_target_study.py` | [`D6_voltarget_riskparity_study`](research/D6_voltarget_riskparity_study.md) | Public network: Yahoo | exits 2 | — |
| `tools/weight_optimization_study.py` | [`D6_weight_optimization_study`](research/D6_weight_optimization_study.md) | Public network: Yahoo | exits 2 | — |
| `tools/forward_expectation_study.py` | [`D6_forward_expectation_study`](research/D6_forward_expectation_study.md) | Public network: Yahoo | exits 2 | — |
| `tools/crisis_overlay_study.py` | [`D6_crisis_overlay_study`](research/D6_crisis_overlay_study.md) | Public network: Yahoo | exits 2 | — |
| `tools/overlay_build_study.py` | [`D6_overlay_build_study`](research/D6_overlay_build_study.md) | Public network: Yahoo | exits 2 | — |
| `tools/income_universe_study.py` | [`D6_product_universe_study`](research/D6_product_universe_study.md) | Public network: Yahoo | exits 2 | — |
| `tools/bond_ladder_study.py` | [`D6_bond_ladder_study`](research/D6_bond_ladder_study.md) | Public network: Yahoo, FRED; `--selfcheck` committed | exits 2; `--selfcheck` runs | [R10](#r10-does-a-held-to-maturity-bond-ladder-really-have-no-drawdown) |
| `tools/correlation_regime_study.py` | [`D6_correlation_regime_study`](research/D6_correlation_regime_study.md) | Public network: Yahoo, FRED, GitHub raw (Shiller) | exits 2 | [R11](#r11-do-the-static-mix-conclusions-survive-the-other-stockbond-correlation-regime) |
| `tools/tips_sleeve_study.py` | [`D6_tips_sleeve_study`](research/D6_tips_sleeve_study.md) | Public network: Yahoo, FRED | exits 2 | — |
| `tools/ballast_blend_study.py` | [`D6_ballast_blend_study`](research/D6_ballast_blend_study.md) | Public network: Yahoo, FRED | exits 2 | — |
| `tools/live_backtest_reconciliation_study.py` | [`D6_live_backtest_reconciliation`](research/D6_live_backtest_reconciliation.md) | Private: the Pi's trade export (never committed) and two hourly caches — an archived result | exits 2 naming the inputs | — |
| `tools/overnight_gap_risk_study.py` | the 35 execution-risk writeups listed below | Not obtainable: four derived CSVs never committed and six sha-pinned `/tmp` vendor panels, in no store — an archived result | `--selfcheck`: exit 1 at its input check; otherwise exits 2 | [R6](#r6-how-much-overnight-loss-does-an-exact-stop-backtest-hide) |

**The execution-risk writeups that run `tools/overnight_gap_risk_study.py`:** [`D6_archived_incomplete_bar_materiality`](research/D6_archived_incomplete_bar_materiality.md), [`D6_calendar_gap_mitigation_study`](research/D6_calendar_gap_mitigation_study.md), [`D6_close_proxy_policy_sensitivity`](research/D6_close_proxy_policy_sensitivity.md), [`D6_closing_auction_benchmark_identity`](research/D6_closing_auction_benchmark_identity.md), [`D6_closing_auction_evidence_protocol`](research/D6_closing_auction_evidence_protocol.md), [`D6_closing_auction_runtime_readiness`](research/D6_closing_auction_runtime_readiness.md), [`D6_corporate_action_gap_audit`](research/D6_corporate_action_gap_audit.md), [`D6_corrected_execution_ledger`](research/D6_corrected_execution_ledger.md), [`D6_cross_instrument_gap_history`](research/D6_cross_instrument_gap_history.md), [`D6_entry_bar_calibration_study`](research/D6_entry_bar_calibration_study.md), [`D6_exchange_calendar_closed_cycle_audit`](research/D6_exchange_calendar_closed_cycle_audit.md), [`D6_execution_semantics_study`](research/D6_execution_semantics_study.md), [`D6_fixed_cohort_dependence_stress`](research/D6_fixed_cohort_dependence_stress.md), [`D6_flatten_intervention_outcomes`](research/D6_flatten_intervention_outcomes.md), [`D6_forward_shadow_validation_design`](research/D6_forward_shadow_validation_design.md), [`D6_gap_cluster_volatility_study`](research/D6_gap_cluster_volatility_study.md), [`D6_gap_mitigation_frontier_study`](research/D6_gap_mitigation_frontier_study.md), [`D6_historical_duplicate_writer_forensics`](research/D6_historical_duplicate_writer_forensics.md), [`D6_input_provenance_audit`](research/D6_input_provenance_audit.md), [`D6_live_bar_completion_timezone_audit`](research/D6_live_bar_completion_timezone_audit.md), [`D6_local_volatility_threshold_robustness`](research/D6_local_volatility_threshold_robustness.md), [`D6_mitigation_benefit_concentration`](research/D6_mitigation_benefit_concentration.md), [`D6_mitigation_path_decomposition`](research/D6_mitigation_path_decomposition.md), [`D6_mitigation_uncertainty_cost_study`](research/D6_mitigation_uncertainty_cost_study.md), [`D6_one_minute_entry_resolution_study`](research/D6_one_minute_entry_resolution_study.md), [`D6_overnight_gap_risk_study`](research/D6_overnight_gap_risk_study.md), [`D6_pinned_calendar_misfire_materiality`](research/D6_pinned_calendar_misfire_materiality.md), [`D6_sanitized_holiday_runtime_evidence`](research/D6_sanitized_holiday_runtime_evidence.md), [`D6_session_open_source_audit`](research/D6_session_open_source_audit.md), [`D6_simple_risk_classifier_benchmarks`](research/D6_simple_risk_classifier_benchmarks.md), [`D6_volatility_decision_time_audit`](research/D6_volatility_decision_time_audit.md), [`D6_volatility_distribution_audit`](research/D6_volatility_distribution_audit.md), [`D6_volatility_gap_severity_calibration`](research/D6_volatility_gap_severity_calibration.md), [`D6_volatility_lookback_oos_study`](research/D6_volatility_lookback_oos_study.md), [`D6_volatility_regime_stability`](research/D6_volatility_regime_stability.md).

---

## Clean up

```bash
rm -rf "$WORK"
```
