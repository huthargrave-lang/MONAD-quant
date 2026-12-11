# Overnight handoff, 2026-11-27 → 11-28 (outside-researcher pass)

*Running checkpoint, updated at each milestone. The final section is the handoff.*

## Base and branch

| | |
|---|---|
| Base | `development` = `8c4911795a1fd0572aff869b31b6af130930014b` (the reviewed 2026-10-30 merge, PR #71). Checked on GitHub at 2026-11-28 02:08 UTC: `development` has not moved. |
| Branch | `claude/fervent-heisenberg-6wcaxi` (local only; not pushed, by instruction) |
| Checkout | a fresh clone in the cloud session at `/home/user/MONAD-quant`; the owner's Mac checkout (`overnight-workqueue` with local work) was not touched |
| Remote `overnight-workqueue` | `7886f50` (2026-08-18), 232 commits behind and 14 ahead of `development`; not used as a base |

## Environment facts that bound the claims

- Python 3.13.18; a venv built from `requirements.txt` + `requirements-dev.txt` for the test suite.
- **Every public data host is refused by this session's network policy** (HTTP 403 from the
  egress proxy): `query1.finance.yahoo.com`, `fred.stlouisfed.org`, `www.sec.gov`,
  `www.nasdaq.com`, `api.stlouisfed.org`. No study that fetches market or filing data can be
  freshly replayed here, and none is claimed as replayed.
- Offline runs are isolated with `unshare -n -m` and a private tmpfs `/tmp`, from a fresh clone,
  so a passing run cannot have used the network or a stale `/tmp` cache.

## Queue

1. First runnable tutorial (IX-01 → CA-00, SGEN).
2. Reproduction index (~12 entries, tiered by input requirement).
3. Research-first framing (README, VISION, compendium opening, contributor path).
4. Verification, a second tutorial, and the most common reproducibility failure.

## Checkpoints

### C0 — 2026-11-28 ~02:15 UTC (21:15 ET)

- Branch created at the base; no commits yet.
- Verified offline from a clean clone: `tools/research_event_ledger.py build/as-of` (12 events
  as of `ndx-2023-12-r1`, 14 as of `r2`) and `tools/corporate_action_outcome_lab.py
  build/summary/outcome` (SGEN resolves to 229.0 USD per share), both on stdlib `python3`.
- A reproduction-index audit is running: 20 candidate studies, each run in its own fresh clone,
  offline, with a private `/tmp`.
- Next: write the first tutorial.

### C1 — 2026-11-28 ~02:25 UTC (21:25 ET) — tutorial 1 committed (`21cfcd6`)

- Added `docs/tutorials/01-index-revision-to-corporate-action.md`, `docs/tutorials/README.md`,
  `tests/tutorial_check.py` (runs a tutorial's bash blocks, compares marked expected output,
  fails if the checkout changes) and `tests/test_tutorials.py` (17 tests). README and the
  compendium link the tutorial from their openings.
- Verified: `python3 tests/tutorial_check.py` → `PASS … 15 blocks run, 13 outputs compared, 3
  skipped`, from a fresh clone of `21cfcd6`, under `unshare -n -m` with a private `/tmp`, on a
  Python with neither pandas nor yfinance installed — on 3.13.18 and on 3.11.18. `git status`
  clean afterwards. `venv/bin/python -m unittest tests.test_tutorials` → 17 OK.
  `ctx web --lint` → 611 nodes, 0 problems. `ops/secret_scan.py --staged` → clean.
- Skipped in the offline walkthrough by design: the clone itself, `ctx serve` (a server), and
  `corporate_action_outcome_lab.py coverage` (fetches from Yahoo).
- Next: the reproduction index, from the audit results.
- Baseline full suite at `8c49117` (before any change here), `venv/bin/python -m unittest
  discover -s tests`: **3699 tests in 579 s, 2 failures + 14 errors, 86 skipped**, all in
  `test_drift_arming_surfaces` and `test_brief_drift_surface`, all because this container lacks
  the runtime layout CI builds (`local_logs/healthcheck.json`, `git_drift.json` under a
  `$HOME/MONAD-quant` checkout; `.github/workflows/test.yml` "Create deployment-compatible CI
  runtime layout"). Environmental, pre-existing, not touched by this work.

### C2 — 2026-11-28 ~03:05 UTC (22:05 ET) — reproducibility fix `a74ad36`; index and checkers next commit

- **Audit** (workflow, 20 agents, each in its own fresh clone, `unshare -n` + private `/tmp`):
  ran the documented reproduce command of 20 representative studies. Results feed
  `docs/REPRODUCE.md` (20 entries + a "which data do you hold" start step).
- **Most common reproducibility failure, measured:** of 16 market-data study entry points run
  offline, only 3 printed `data_cache.fail_cleanly`'s exit-2 message; 12 ended in a raw
  traceback, 1 is a slow synthetic simulation (`spa_size_study`, not a failure). Fixed in
  `a74ad36` (`data_cache.run_guarded`, `call_fetch`, `require_inputs`, `FetchFailedError`,
  `MissingInputError`; 16 entry points wired); after: all 16 exit 2, no traceback.
  Guarded by `tests/test_repro_entry_points.py` (static sweep + behavioural run with fetches
  disabled in-process). Also: CA-00 `coverage` refuses to print a result when no download
  reached a row (was exit 0, "0 of 12"); `edgar_ledger.py verify` says when there is no ledger.
- **Uncommitted, next commit:** `tests/tutorial_check.py` and `tests/doc_links.py` (moved out of
  `tools/`: a new `tools/*.py` must be mapped in `context_map.json`, which is DENY, and
  `test_area_coverage` failed on it — so `21cfcd6` alone fails that one test until the move
  lands); `tests/test_front_door_links.py`; `docs/REPRODUCE.md`; `bond_ladder_study.py
  --selfcheck` checks its pure math before fetching (now runs offline); the three search CLIs exit
  2 with the store's message on an absent private snapshot; `ctx` is quiet when `| head` closes
  the pipe; `test_return_convention_lab.py` runs all 21 tests when run directly (was 17).
- **Clone depth matters.** The container's checkout was shallow (275 commits); unshallowed from
  GitHub (`git fetch --unshallow`, read-only). EPI-00 revision figures differ materially:
  P(revised within a year) 6.1% shallow vs 10.2% full; risk ranking F17-first shallow vs
  F33, F28, F17 full. The audit agent's "EPI-00's F28-outranks-F17 is reversed" was a shallow-clone
  artifact — not a defect in EPI-00.
- Checks at this point: `ctx web --lint` 611 nodes, 0 problems; `ctx health` 100/100;
  `ctx claims` and `ctx stale` byte-identical to baseline; `ctx drift` 0 problems; front-door
  links 12 files, 0 broken; tutorial 1 and the index pass `tests/tutorial_check.py`.
- Next: correct the blanket reproduction claims in README, compendium, METHODS, LESSONS.

### C3 — 2026-11-28 ~03:25 UTC (22:25 ET) — index `5c5015d`, claims `a3f6bbf`, framing next commit

- `5c5015d`: `docs/REPRODUCE.md` (20 entries + start step), checkers under `tests/`, offline
  self-check fixes. `a3f6bbf`: blanket reproduction claims corrected in README, compendium,
  METHODS, LESSONS; dated notes on six writeups (header lines edited in place, notes appended, so
  no cited line moves).
- Framing (this commit): a "Find a study by the problem it solves" map — 12 rows in the
  compendium (now its opening, ahead of the program record), 8 in README right after "Try it";
  README's "How a result gets made" moved ahead of the program and results tables (headings and
  anchors unchanged); LESSONS opens with a by-topic index; GLOSSARY gains *Archived result*,
  *As-of query*, *Consideration leg* and a corrected *Block bootstrap*; AGENT_INDEX routes outside
  readers and lists the two checkers; VISION links the map.
- Found and corrected on the way: the `edgar-ledger` branch exists on GitHub but is an orphan
  holding only its bootstrap README (`2b9f67f`), so "no ledger rows" holds while "a clone has no
  such branch" did not — R5 and the verify notice now say how to check it.
- Checks: front-door links 13 files, 0 broken; tutorial and index pass the checker; ctx drift 0;
  doc-topology, context-map, edit-policy, route-vocabulary guards OK.
- Next: item 4 — fresh-checkout quickstart, full suite in a CI-like layout, tutorial 2.

### C4 — 2026-11-28 ~03:30 UTC (22:30 ET) — framing `99dc779`, tutorial 2 `b0cce92`; verification under way

- **Tutorial 2** (`docs/tutorials/02-count-every-trial.md`): verify and deflate the committed
  ledger, then twenty SYNTHETIC noise strategies (stdlib `random`, seed 2026) recorded into a
  scratch ledger; the winner's Sharpe 0.79 deflates to DSR 0.37 against the search and 0.94 when
  reported alone; an edited row breaks the hash chain. Numbers identical under numpy 2.4.3/2.5.3.
- **Fresh-checkout quickstart, verified.** In a new clone of `b0cce92`, the venv built exactly as
  README's Setup says (`python3 -m venv venv && venv/bin/pip install -r requirements.txt -r
  requirements-dev.txt`, 8 s); then offline (`unshare -n`, private `/tmp`): both tutorials and the
  index PASS; every command in README's "offline" Reproduce group exits 0 with the printed output;
  the three "live fetch" commands exit 2 with "no usable price data" and leave `/tmp` empty; the
  gap study stops at its input check (exit 1, clean message). `git status` clean.
- **Contributor obstacle found and documented:** eleven test modules commit in throwaway repos and
  inherit the global git config. With commit signing required and a signer that cannot run, 56
  tests error (17 in the EDGAR and epistemic modules, 39 in nine others); with
  `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=commit.gpgsign GIT_CONFIG_VALUE_0=false` all pass.
  CONTRIBUTING now says so. (Not changed in the tests themselves — eleven modules; a shared helper
  is the better fix and is listed below.)
- **Corrections:** F179's GDXU caveat misattributed the 0.46% stop to an optimistic sweep
  (`config.py:277` says realistic); dated correction appended. SCHEMA.md's three section links
  pointed at anchors the emoji headings no longer produce; one wrong relative path in
  `CA_ANNOUNCE_cohort_seed.md`. Whole-repo link census: 274 Markdown files, 13 broken links before
  these fixes, 9 after (4 point at the never-committed gap-study CSVs, 5 at session UUIDs in
  `IDEAS_FRONTIER.md` — left as they are).
- **Environment note:** `/root/MONAD-quant` existed as a directory of health-check logs written by
  the baseline test run (no checkout lives at `$HOME/MONAD-quant` in this container); moved aside
  to `/root/MONAD-quant.testdebris-20261128-0215` (nothing deleted) so the CI-like layout
  (`$HOME/MONAD-quant` → the test clone) could be built.
- Running: the full suite in that CI-like clone, and an independent four-lens review of
  `8c49117..HEAD` with a skeptic per finding.

### C5 — 2026-11-28 03:32 UTC (22:32 ET) — tutorial 3, review fixes, full suite green

- **Full suite in a CI-like fresh clone of `b0cce92`** (venv per README, `$HOME/MONAD-quant` →
  the clone, `local_logs/`, `ops/git_drift.sh`, full history): **3,743 tests, OK, 85 skipped**,
  629 s. The 16 environmental failures of the baseline do not occur in that layout.
- `efa457c` **Tutorial 3** (`docs/tutorials/03-execution-assumptions.md`, stdlib): break-even
  win rates of three configured 2:1 brackets (33.3% each at zero cost; 34.4/41.7/47.2% at 5 bp),
  the sweep's median-price cost against the archived paper run (11.1% under over the 65 trades,
  40 under-charged), and the stop-versus-gap caveat read from `F50`/`F47`. Every figure matches
  the record; run offline on Python 3.11.18 and 3.13.
- **Independent review** (workflow: four lenses — facts, code, policy, reader — each finding
  re-checked by a skeptic). The facts lens's ten findings were each confirmed by hand and fixed
  in `867ca02` (README setup tiers; index R5, R6, R9, R15; tutorial 1 wording; LESSONS §6 note;
  REPRO-00 counts; CONTRIBUTING count). Other lenses still running at this checkpoint.
- Also: `1e103b3` (skipped index blocks must label their input, with a test), `cc0a9af`
  (compendium names all three tutorials), `7a0b004` (reference-engine page: `ctx web --live` is
  the verdict on a clone). All twelve commit subjects route (`h38` OK).
- Census for the next task: only 54 of 194 study writeups carry a machine-readable
  `**Reproduce:**` header line.

### C6 — 2026-11-28 04:00 UTC (23:00 ET) — reproduction appendix, review fixes, cites re-pointed

- `6690f28`: an appendix in `docs/REPRODUCE.md` classifies all 54 writeups that carry a
  `**Reproduce:**` line by tool (20 tools) and input tier, with a test that fails when a new
  Reproduce line is not classified. `9f74c05`: CA-00, the research event ledger and the SEC
  state lab exit 2 with the build command when read before `build` (was a sqlite traceback).
- `86a863c`: `tests/_git_isolation.py`, imported by the twelve test modules that commit in
  throwaway repositories, turns commit signing off for their git processes only. With a global
  `commit.gpgsign = true` and a signer that cannot run: 56 errors before, 0 after.
- `9b3f703` (code-lens review fixes): `call_fetch` now reports only unreachable-data failures
  (`OSError` or an exception raised from the `yfinance` package) as "could not be reached";
  a code or schema defect inside a fetch propagates as a traceback again. `mr_daily_lab` (every
  subcommand) and `gold_oos` are guarded at their entry. The CA-00 coverage guard probes a
  control symbol (SPY) before calling 0 rows "provider unreachable". The tutorial checker runs
  each script under `set -euo pipefail`, which surfaced a `| head` BrokenPipe race (now `sed -n`).
- `6388db3` (policy-lens finding): nine line citations in `docs/METHODS.md` and
  `docs/GLOSSARY.md` pointed at README/VISION/compendium lines that the new openings moved;
  each re-pointed number was checked to hold the same text its old number held at `8c49117`.
  Dated records and research-web node text keep their original cites (listed in the handoff).
- Review status: facts (10 findings, fixed, all ten skeptic-confirmed as fixed at HEAD), code
  (7, fixed), policy (fixed); the reader lens is still running.
- Next: tutorial 4, benchmark choice — the only one of the four practices (point-in-time data,
  benchmark design, execution assumptions, counting trials) with no tutorial.

### C7 — 2026-11-28 04:20 UTC (23:20 ET) — tutorial 4, index R21, review closed

- `d4ac7b1` **Tutorial 4, choose the benchmark** (`docs/tutorials/04-choose-the-benchmark.md`):
  the committed daily return series of `F404704`'s 27-rule ETF-timing grid and its static 60/40
  reference (trial ledger, runs `…9336581d` and `…9e4bbccf`), re-judged three ways. Against
  zero the benchmark itself deflates to DSR 0.9996 (the trend filter 0.87 after 43 trials).
  Against the 60/40 the 200-day trend filter is −1.80%/yr, active Sharpe −0.23, −0.78
  correlated with the benchmark; ahead in 4 of 20 years; through the 60/40's 2007–09 drawdown
  (−32.2%) it lost 1.5%. Across the family: best active Sharpe +0.02, SPA p 0.90 at blocks
  20/63/126, active DSR 0.0003 with N 39 = 9 + 30 prior — every figure equal to the node. The
  vol-matched verdict needs the snapshot's cash series and is labelled archived. Index **R21**
  added (recomputation, committed). Verified from a fresh clone under `unshare -n` with a
  private `/tmp`: tutorial 4 PASS (6 run, 4 compared); index PASS (20 run, 18 compared);
  `git status` clean.
- **Review closed.** 33 agents; 29 findings, 24 refuted by their skeptics (nearly all as already
  fixed at HEAD), 5 confirmed, all fixed:
  - `a1dd3c2`: `tests/_git_isolation.py` skipped itself whenever `GIT_CONFIG_COUNT` was already
    set — as it is in this container (3 entries) — so signing stayed on and
    `tests.test_trial_ledger` alone had 14 errors with the signer hidden. **This corrects C4/C6:**
    the "56 errors before, 0 after" measurement held only for an environment without
    `GIT_CONFIG_COUNT`. Now the overrides are appended; with the signer hidden and the
    environment intact, the 13 importing modules run 382 tests OK.
  - `2a05166`: README's "each row links to a re-runnable study" replaced by a pointer to the index;
    the offline block runs the tutorials with the venv (tutorials 2 and 4 need numpy and pandas);
    `tutorial_check.py` no longer stops at the first failing file; the gap study's inputs get a new
    **Not obtainable** input label (R6, README) and its own message no longer calls the
    never-committed CSVs "committed fixtures"; tutorial 1's identity-quality sentence corrected
    (SPLK reads `symbol_scoped_acquired_2024`).
- Review clones were left under `/home/user/repro-audit/` (outside the checkout; disposable).
- Next: final full suite in a CI-like clone at HEAD, then the remaining-issues list.

### C8 — 2026-11-28 05:20 UTC (00:20 ET) — second review closed, fifteen more entry points guarded

- **Full suite at `8b56ee1`** in a CI-like fresh clone (`/root/verify/ci-8b56ee1`, venv per README,
  `$HOME/MONAD-quant` → the clone, `local_logs/`, `ops/git_drift.sh`, full history): **3,758
  tests OK, 85 skipped**, 678 s.
- `afc20d4` the research site's start-here sentence names all four tutorials; `9904b03` glossary
  entry *Vol-matched active series*.
- **Second-tier reproducibility fix** (`c3c76a2`), found by classifying every unindexed writeup
  (8 agents, each documented command run offline in its own clone): eight study tools raised a raw
  `SnapshotError` for an absent private data set; six SEC labs opened never-committed EDGAR caches
  (`FileNotFoundError`/`ValueError`); `commodity_atlas` hit an `IndexError` on an empty download;
  and `atm_424b5_lab --financing-pressure` exited 0 with zero priced episodes, written by default
  over its committed artifact. All now exit 2 with the reason, and the ATM run refuses before it
  writes. The behavioural guard runs every case with its paths under a temporary directory and
  checks nothing was written and the checkout is unchanged. REPRO-00 has a dated note.
- **Second review** (3 lenses, 21 findings; the 9 verified by a skeptic all confirmed; the other
  12 checked by hand: 1 wrong, the rest real or duplicates). Fixed in `c469378` and `9b138c2`:
  - **Corrects C7:** the vol-matched verdict is *not* archived. The committed turn-of-month rule
    (`tom -1/3`, cash off-days) holds only cash on 3,699 of 4,861 sessions, so its return there is
    the cash leg exactly; tutorial 4 step 5 now recovers it and reproduces `F404704`'s +0.14, SPA p
    0.74/0.72/0.68, labelled as the record labels it: a diagnostic chosen after the results.
  - Tutorial 4 called a DSR of 0.8698 a pass; the base's floor is 0.95. Its 2020 sentence, step 4's
    comparison and header claim were also wrong; all corrected.
  - `tests/_git_isolation.py` accepted counts git refuses and looped on a huge count (with
    `GIT_CONFIG_COUNT=99999999999` it grew past 3 GB; my own check that the new tests fail on the
    old code hit the session's memory limit this way). It now parses like git and leaves any
    refused environment untouched. `tutorial_check.py` now survives a file that does not parse
    or times out.
  - R6's appendix row and README now label the gap study's inputs not obtainable.
  - **Corrects C6:** "all 54 writeups with a Reproduce line" holds for the test's pattern; a
    looser one finds 56, and `CA_ANNOUNCE_cohort_evaluation.md` (header form the pattern misses)
    was not in the index. It is among the 127 being classified.
  - Refuted by hand: "the isolation docstring says twelve modules, thirteen do" — twelve test
    modules import it; the thirteenth file is its own test.
- Running: an adversarial re-check of all 127 classification rows (8 agents); then Appendix B.

### C9 — 2026-11-28 05:55 UTC (00:55 ET) — every writeup classified; a ledger-only re-judging command

- **Full suite at `1880eec`** in a fresh CI-like clone: **3,765 tests OK, 85 skipped**, 731 s; the
  two clean-tree behavioural cases ran (not skipped).
- `5b2be8c` **Appendix B** of the reproduction index: the 127 writeups that had neither a
  Reproduce line nor an entry, by kind, each with its own status, tool, inputs, offline result
  and a note. One agent per batch classified and ran each row; a second, told to overturn it,
  re-ran it and corrected 35. Twenty rows whose tools changed in `c3c76a2` were re-run at the new
  HEAD by hand. Totals: inputs committed 48, private snapshot 21, not obtainable 25, public
  network 7, nothing to run 26; offline 44 run, 53 stop at an input check, 1 exits 0 having done
  nothing (`screener_lab refresh`, recorded, not changed: its snapshot feeds the public site), 2
  servers not started; 36 printed figures match their writeup, 8 have moved. A test now fails if
  a writeup under `docs/research/` appears nowhere in the index (`afba0c3`: CONTRIBUTING step 5).
- `af7257b` **What each private data set unlocks**: all 31 private data sets with source, size,
  window, the counted trials and families citing each, the nodes and writeups naming it, and how
  many citing trials have a committed return series that loads (260 of 267). Tested against the
  inventory.
- `7398512` F241's writeup gains a dated note that `F404720` superseded it (the web already said so).
- `e884e6d` **`tools/trial_ledger.py relative`**: judges recorded search trials against a recorded
  benchmark trial from the committed ledger alone (active series, familywise SPA, active DSR).
  On F404704's grid it prints the recorded figures; R21 now runs it. Tests pin the verdict, an
  unknown benchmark and a misaligned member.
- Running: a third independent review (code, facts, reader) of `c3c76a2^..HEAD`, and a workflow
  that runs `relative` on ~24 more daily-family findings against their recorded figures.

### C10 — 2026-11-28 06:45 UTC (01:45 ET) — 23 of 25 daily verdicts recompute from the ledger; third review closed

- `d60701b` **Index R22**: `tools/trial_ledger.py relative` run on 25 recorded daily-search
  findings (benchmark, members and prior chosen as each recorded run did; one agent per three
  findings worked them out, every command re-run by hand offline). 21 reproduce as recorded, two
  more (H404701's) with `--candidate`; the two vol-matched product verdicts (`F404737`, `F404738`)
  need a cash leg the tool does not use. Observation for the owner, not changed: with one member
  SR0 is 0 whatever prior is declared, so the declared prior never moves a single-member DSR
  (the recorded DSRs were computed the same way).
- **Third review** (9 agents; 21 findings: 6 skeptic-confirmed, 15 checked by hand, all real or
  duplicates). Fixed in `961aed9`, `405681d`, `485b36f`, `00ecca3`:
  - `run_guarded` caught every `SnapshotError`, including defect checks; now only the new
    `SnapshotUnavailableError` (absent or altered data set, missing manifest), defined at the
    end of `data_store.py` so no cited line moves.
  - `atm_424b5_lab --financing-pressure` still wrote 0 or 1 priced episodes over its committed
    76 when SPY and one ticker came back; it now refuses when nothing is priced and will not
    replace an existing output with fewer episodes unless `--allow-fewer-episodes`.
  - `commodity_atlas` needs its control symbols; four tools imported `data_cache` in a way that
    fails under `python -P` (a new test runs every such entry point with `-P --help`); the
    behavioural harness now also catches loader caches and ignored-path writes.
  - `relative` reads each run's declared prior from its `run_open` row (24 of R22's 25 agree with
    the record; `F404708` charged H404701's registered 4, not the tax-loss run's 7) and flags
    families judged on the vol-matched series.
  - Index: the data-set table reports series held (not requested), full sources and citing runs;
    eighteen D6 audit rows are labelled by what reproduces them; labels and counts made consistent;
    README and LESSONS count 194 writeups.
- Running: full suite at `00ecca3` in a fresh CI-like clone.

### C11 — 2026-11-28 07:35 UTC (02:35 ET) — fourth review round closed

- **Full suite at `00ecca3`** in a fresh CI-like clone: **3,778 tests OK, 85 skipped**, 814 s.
- A focused code review of `relative`, the unavailable-data narrowing and the ATM guard (one
  agent, eight defects, each reproduced) and a repeat of the third review (9 agents, 15 findings:
  5 confirmed, 1 refuted, 9 checked by hand) were fixed in `9a57052`, `ddb252d`, `fbe2972`:
  - `relative` refuses members at another cost multiple or on other data (a 2x benchmark against
    a 1x member had put F366204's SPA under 0.05), keeps the latest run per spec, never lets the
    benchmark join as a member, refuses another family's benchmark and a zero-variance best. All
    25 R22 commands print exactly what they printed before.
  - A truncated or garbled store file, an altered or absent CEF-ETF inputs file and an empty
    vendor reply are unavailable data (exit 2); the ATM run also refuses a refetch that observes
    fewer sessions at any horizon.
  - **R22 now recomputes 24 of 25 verdicts**: the two vol-matched ones (`F404737`, `F404738`)
    reproduce exactly once the cash leg is recovered from the ETF-timing search's turn-of-month
    rule and carried to their sessions (a checked block); `F404729`'s gate statistic is not printed.
  - Index: six of the gap program's audits (studies #44–#50) are labelled committed (functions
    called offline; 543/297 and 76 checked against their writeups); the data-set table finds
    writeups through `TR-<timestamp>` citations and appendix B rows; labels, sources and totals
    corrected (Sovereign Ledger handoff is public network; CEFConnect closes only corroborate).
  - Guards: the classification test ignores the data-set table; the behavioural harness snapshots
    every file in the checkout and routes temporary files into the case directory (a mutation that
    writes into an ignored directory now fails it).
- Running: a fifth review round on `9a57052^..HEAD`. Then final verification and the handoff.

### C12 — 2026-11-28 08:25 UTC (03:25 ET) — fifth review round closed

- A fifth review of `9a57052^..HEAD` was fixed in `70406b7`:
  - `relative` refuses a benchmark that is not a trial of a recorded `*_reference.vN` family (an
    hourly grid point had been accepted as another's benchmark) and refuses the benchmark
    family's own runs given as members; it groups repeated points by family, label and terms,
    names later runs of the same points that were not given, and prints the superseded-candidate
    hint only when the candidate was superseded. A near-constant active series counts as having
    no variance. All 25 R22 commands keep their verdict lines; six now add the later-runs NOTE.
  - `data_inventory` counts the distinct trials citing private data sets (219) alongside the
    citations (267); the index's expected output and prose follow.
  - Index: the F404706 example shows the NOTE and explains it; the data-set table names the R22
    finding each set recomputes; appendix B names the eight writeups whose figures differ.
  - New tests for each refusal, for `_no_active_variance`, and for a garbled or truncated store
    file and an empty vendor reply through `data_store.read` and `daily_data.yahoo_raw`; the
    classification check reads only the entries and appendices.
- Checks: `tutorial_check docs/REPRODUCE.md` passes (23 blocks run, 21 compared, 7 skipped);
  the `relative` tests (14) and the modules that read the index and the inventory (`test_repro_entry_points`, `test_tutorials`, `test_data_inventory`, `test_front_door_links`: 92) pass; `ctx drift` 0 problems; links clean.
- Next: an R22 test that runs all 25 recomputations against the index's table, then final
  verification at 7:30 ET.

### C13 — 2026-11-28 09:50 UTC (04:50 ET) — sixth review round closed

- **Full suite at `3138651`** in fresh CI-like clones: **3,794 tests OK, 85 skipped** on Python
  3.11 (CI's interpreter, a venv built from CI's own install list) in 1,082 s, and the same on
  Python 3.13 once the clone ran CI's `ops/git_drift.sh` step (the first 3.13 run lacked it, and
  `test_brief_drift_surface` needs its output). Every changed Python file and the 19 programs
  embedded in the tutorials and the index also parse under 3.11.
- A sixth review (3 reviewers, 16 verifiers) of `70406b7^..3138651`: 11 findings confirmed and
  fixed in `26a8083` and `a7f0771`, 3 refuted (the eight-mismatch list is the classifier's own;
  the unchecked priors and breakdown were coverage gaps, now checked anyway).
  - `relative` judges members only against the benchmark run they were judged with, read from
    each run's `run_open` role: a leave-one-out benchmark had been accepted for F366204's tilt
    (SPA 0.01–0.02 against the recorded 0.05–0.06). A member flat against the benchmark is left
    out of every statistic, not only when best (one had driven SR0 to ~1e13); "flat" is now
    relative to the benchmark's volatility, so float-noise members are caught too.
  - R22's recipe prints both vol-matched families under their labels; its test now also holds the
    Family column, cited four-decimal p-values, both vol-matched cells, the prose's labelled figures, the
    Shows breakdown, the SR0 list and each command's prior. Twelve mutations each fail it.
  - README (F81 and F102 do not run offline), R6 (`--audits` runs 17 of the 24 offline audits),
    appendix B (nineteen `D6_*` rows; 219 trials, 267 citations), `data_inventory` (an iterator
    of trials gave 0 distinct citing trials).
- Checks: the touched modules (`test_trial_ledger`, `test_repro_entry_points`, `test_tutorials`,
  `test_data_inventory`, `test_front_door_links`, `test_reproduce_recomputations`): 165 OK;
  `tutorial_check docs/REPRODUCE.md` passes; links clean.
- Next: a seventh, narrower review of `26a8083..a7f0771`, then final verification from 06:30 ET.

### C14 — 2026-11-28 ~11:30 UTC (06:30 ET) — seventh review round closed, final verification run

- A seventh review (2 reviewers, 7 verifiers) of `26a8083..a7f0771`: 6 findings confirmed and fixed
  in `958c335` and `6f43e77`, 1 refuted.
  - `relative` now pairs only *diagnostic* runs by role. `tools/domain_search.py latest()` itself
    judges searches against exact beta-exposure replays and reuses a reference run's 2x benchmark
    for a cost stress; both reproduce the recorded verdicts and are accepted again. A leave-one-out
    or weights diagnostic still pairs only with its own benchmark. Without `--prior`, the declared
    prior is read from every run given (an all-flat run's prior had been dropped).
  - R22's test runs the vol-matched recipe in any clone, checks each cited p-value at the block and
    of the kind its cell names, and holds the findings the Shows paragraph names; `F404712` (block
    63 is 0.9678 against a recorded 0.98) and `F404733` (block 20 is 0.4150, printed 0.41) are named
    as edge cases. Eighteen mutations of the index each fail it.
- An eighth review of `958c335..6f43e77` was started and did not run (a usage limit stopped both
  reviewers); those two commits have had no independent review.

## Handoff — written 2026-12-11 20:35 UTC (15:35 ET)

**This handoff is late.** The session stopped after the final verification on 2026-11-28 (about
11:30 UTC, 06:30 ET) and resumed on 2026-12-11. No work was done in between. The owner has since
authorized the push.

### Branch and worktree

- `claude/fervent-heisenberg-6wcaxi`, 57 commits on `development` @ `8c49117` (which has not moved),
  in `/home/user/MONAD-quant`. Verified HEAD `6f43e77`; this section is the only later change.
  Pushed to `origin` on the owner's go-ahead; no pull request has been opened.
- Working tree clean. Nothing restricted, private or generated is committed (secret scan on every
  commit; `local_research_data/`, `*.db` and logs stay ignored). No `live/`, `config.py`,
  `config_modules/` or `context_map.json` edit; no research verdict or frozen protocol changed.
- Disposable verification clones outside the repo: `/root/verify/` (CI-like clones, logs, a Python
  3.11 venv) and `/home/user/repro-audit/`; `/root/MONAD-quant` links to the last CI-like clone.

### What an outside researcher can now do

1. **Find a study by the problem it solves:** the problem maps in the README and the compendium,
   LESSONS by topic, and glossary terms for each method.
2. **Run four tutorials offline from a clean checkout:** a point-in-time index revision traced to a
   corporate-action outcome; counting every trial (verify and deflate the ledger); execution
   assumptions (a bracket's break-even win rate after costs); choosing the benchmark. Every block's
   output is pinned and checked by `tests/test_tutorials.py`.
3. **Trace conclusions to evidence:** `docs/REPRODUCE.md` has 22 entries (R1–R22), each saying what
   it needs, shows and does not show, and classifies all 194 study writeups. `tools/trial_ledger.py
   relative` re-judges a recorded search against its benchmark from the committed ledger alone;
   24 of 25 recorded daily verdicts recompute (R22), and a test re-runs all 25 on every run.
4. **Tell which results they can reproduce with their data:** each entry is labelled committed,
   private, public network, synthetic or not obtainable; a table maps the 31 private data sets to
   the 219 trials, families, entries, findings and writeups they unlock; `tools/data_inventory.py`
   says which are present; 31 entry points exit 2 with the reason and remedy when data is missing
   or altered, instead of a traceback.

### What was verified, at `6f43e77`

- **Full suite**, fresh CI-like clone with CI's own layout and install list, **Python 3.11** (CI's
  interpreter): **3,805 tests OK, 85 skipped**, 1,701 s. Python 3.13 was last run in full at
  `3138651` (3,794 OK, 85 skipped); the 3.13 run at `6f43e77` did not happen.
- **Offline fresh clone** (`unshare -n`, empty private `/tmp`): tutorials 1–4 and
  `docs/REPRODUCE.md` pass `tests/tutorial_check.py` (15/8/3/7 and 23 blocks run), checkout unchanged.
- `ctx web --lint` 0 problems; `ctx health` 100/100; `ctx drift` 0 problems (2 unknowns: the
  ignored experiments ledger and per-user memory); front-door links and the h38 commit-subject
  audit pass.
- Seven review rounds, each finding reproduced before it was fixed; refuted findings are recorded
  in the checkpoints above.

### Decisions made

- No verdict or protocol changed: F241's superseded headline got a dated note, its text untouched.
- Cited line numbers kept true: edits to README, VISION, compendium and METHODS stay within their
  lines; new code goes below cited lines; dated records that cite since-moved lines were left as
  history.
- Vol-matched comparisons (tutorial 4 step 5, R22's `F404737`/`F404738`) recover the cash leg from
  the ledger's turn-of-month trial and are labelled post-hoc diagnostics.
- The R22 test always runs (about 45 s on four workers): a guard its environment can disable is a
  limitation, not a test (CI's own note).
- `screener_lab refresh` still exits 0 offline with an all-OFF snapshot: it feeds the public site.

### Owner items

1. Open a pull request into `development` if wanted (the branch is pushed; CI will run on it).
2. The two latest commits (`958c335`, `6f43e77`) had no independent review (round eight did not run).
3. Forward-watch logs for H366200/H366201 were last committed 2026-10-10, with no `window_open` line.
4. Where a family forms one cluster, SR0 is 0 and the declared prior never moves the DSR (R22 names
   the 13 rows); the recorded DSRs share this.
5. `ctx health` exits 0 even when it reports problems; gating CI on it is a policy choice.
6. Dated records cite lines that have since moved (`RESEARCH_WEB.md:2008`,
   `reeval/decisions.jsonl:63`, the 2026-10-30 factcheck docs).
7. `relative` does not print `F404729`'s v2 gate statistic (`p_gate`).

### The single best remaining task

**Fresh-replay the index against today's vendor data, in a session whose network allows the
public data hosts** (`query1.finance.yahoo.com`, `fred.stlouisfed.org`, `www.sec.gov`, all refused
here). Every "Verified here" line in `docs/REPRODUCE.md` is an offline check: committed inputs, or
a clean refusal when they are absent. That answers "can I re-run it?" but not the next question an
outside researcher asks, "does it survive *my* download?". For each entry labelled public network,
and each private-tier study whose tool refetches when its snapshot is absent, run its command in a
fresh clone, compare the result with the recorded figure, and add a dated fresh-replay line
(agrees, or differs by how much, noting the vendor's revision).
