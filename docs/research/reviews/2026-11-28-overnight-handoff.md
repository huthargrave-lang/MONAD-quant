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
- Next: write `docs/tutorials/01_point_in_time_index_revision.md`.
