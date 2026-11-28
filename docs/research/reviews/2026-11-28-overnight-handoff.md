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

### C0 — 2026-11-28 02:15 UTC (21:15 ET)

- Branch created at the base; no commits yet.
- Verified offline from a clean clone: `tools/research_event_ledger.py build/as-of` (12 events
  as of `ndx-2023-12-r1`, 14 as of `r2`) and `tools/corporate_action_outcome_lab.py
  build/summary/outcome` (SGEN resolves to 229.0 USD per share), both on stdlib `python3`.
- A reproduction-index audit is running: 20 candidate studies, each run in its own fresh clone,
  offline, with a private `/tmp`.
- Next: write the first tutorial.

### C1 — 2026-11-28 02:25 UTC (21:25 ET) — tutorial 1 committed (`21cfcd6`)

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

### C2 — 2026-11-28 03:05 UTC (22:05 ET) — reproducibility fix `a74ad36`; index and checkers next commit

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

### C3 — 2026-11-28 03:25 UTC (22:25 ET) — index `5c5015d`, claims `a3f6bbf`, framing next commit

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
