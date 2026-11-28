# Reproduction index

*Which results in this base can you re-run, with which data, and what does a successful run
actually show?*

The compendium indexes 194 study writeups and the research web 611 nodes. Not all of them can be
re-run from a clone, and "it ran" means different things for different studies. This index
answers three questions for a representative set of entries — what each one's command needs,
what it prints, and what that proves — and records what was verified, when, and how. Between
them, the entries and two appendices classify all 194 writeups under `docs/research/`:
[appendix A](#appendix-every-study-writeup-with-a-reproduce-line) the 54 whose header carries an
inline Reproduce command, by tool, and [appendix B](#appendix-b-every-other-writeup) the 127 that
have neither an inline Reproduce command nor an entry, by what they are. (Two headers give their
command as a fenced block instead: `CA_ANNOUNCE_cohort_evaluation` is in appendix B, `EPI00` in
R20.)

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
| **Synthetic demonstration** | a method, run on clearly synthetic or seeded data, behaves as described | anything about real markets |
| **Integrity check** | committed records are intact: hash chains verify, history is append-only, the graph lints clean | that the records' claims are true |
| **Recomputation** | a figure follows from committed constants or committed derived data | the underlying measurement; only its arithmetic |
| **Fresh replay** | the result re-measured from source data | — but it needs inputs the clone does not hold, and a vendor revision can change the answer |
| **Archived result** | — the inputs that produced it are not available from the repository; the committed artifacts, hashes and writeup are the record. When those inputs came from a live public fetch, a re-run is a fresh replay: it re-measures | |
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
private: ... data sets cited by ... trials (... citations); ... in the local store (...), ... absent
```

On 2026-11-28 a clean clone reported **38 data sets: 7 committed and public, 31 private and
absent, cited by 219 trials**
(267 citations: a trial that reads a price snapshot and a NAV panel cites two). The pinned invariant is `restricted and public: 0` — no vendor
bytes without a redistribution right sit in the public tree (`tests/test_private_store.py`
asserts it). `python3 tools/data_inventory.py verify` checks every present file against its
name; on a clean clone it lists each absent private file with its restore command and exits 1.

### What each private data set unlocks

If a collaborator gives you an export of the private store (`tools/data_inventory.py import
<archive>`), this is what each data set lets you re-run. Each row was built from the data set's
committed manifest (its sources, the series it holds and, where fewer, how many were requested,
and its window), the trial ledger (the counted trials that cite its sha, their families, and how
many of those trials have a return series committed that loads and verifies), and a search of
this page's entries, the research web and the writeups for its sha prefix **and** for the ledger
runs that cite it (by full id or by `TR-<timestamp>`), plus the writeups whose appendix B row
names the data set. A node or writeup that cites the data only through a protocol name is
missed; "—" means nothing names the sha or a citing run. The nodes column also lists the finding
[R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) recomputes from each data set's recorded benchmark.

**Without the data set**, the families' return series are still committed with the ledger, so
their relative statistics (the active series, the familywise SPA test, the active DSR) can be
recomputed from them alone; a verdict on the vol-matched series also needs the cash leg, which
the ETF-timing search's turn-of-month rule yields and which carries to other families' sessions
(tutorial 4 step 5; R22). [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone)
does this for 25 recorded daily-search findings with `tools/trial_ledger.py relative` and that
cash leg: 24 reproduce from the ledger alone.

| Data set | Sources | Series held, window | Trials (series committed) | Counted families | Index entries | Research-web nodes | Writeups |
|---|---|---|---|---|---|---|---|
| `DS-32c992fb` | Yahoo prices; FRED DTB3 cash | 13 series, 2003–2026 | 44 (44) | `daily_alloc`, `daily_alloc_reference` | [R21](#r21-does-any-daily-timing-rule-beat-a-static-6040), [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `D297801`, `F404704`, `F404705`, `F404707`, `F404711`, `F404712`, `F404716` | [`CREDIT_SLEEVE_MIX_PROTOCOL`](research/CREDIT_SLEEVE_MIX_PROTOCOL.md), [`FORWARD_ROUTE_PROPOSAL`](research/FORWARD_ROUTE_PROPOSAL.md), [`MINER_TILT_PREPERIOD`](research/MINER_TILT_PREPERIOD.md), [`SLEEVE_BREAK_EVEN_PROTOCOL`](research/SLEEVE_BREAK_EVEN_PROTOCOL.md) |
| `CEFNAV-fd7099e2` | CEFConnect weekly price and NAV | 331 funds (360 listed), — | 43 (42) | `cef_discount`, `cef_discount_reference`, `forward_watch.H366201`, `metal_trust_discount`, `metal_trust_discount_reference` | [R15](#r15-what-is-a-recorded-result-worth-after-deflating-by-its-familys-search), [R17](#r17-does-the-cef-discount-search-report-replay), [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F366202`, `F404706`, `F404708`, `F404713`, `F404715`, `H366201`, `H404701`, `H404702` | [`BETA_TIMING_CONTROL_PROTOCOL`](research/BETA_TIMING_CONTROL_PROTOCOL.md), [`CEF_ETF_TILT_PROTOCOL`](research/CEF_ETF_TILT_PROTOCOL.md), [`CONVEXITY_CONTROL_PROTOCOL`](research/CONVEXITY_CONTROL_PROTOCOL.md), [`DATA_REDISTRIBUTION_AUDIT`](research/DATA_REDISTRIBUTION_AUDIT.md), [`H404702_CAPACITY`](research/H404702_CAPACITY.md), [`H404702_PREPERIOD_TEST`](research/H404702_PREPERIOD_TEST.md), [`METAL_TRUST_DISCOUNT_PROTOCOL`](research/METAL_TRUST_DISCOUNT_PROTOCOL.md), [`METAL_TRUST_FORWARD_WATCH`](research/METAL_TRUST_FORWARD_WATCH.md), [`SLEEVE_BREAK_EVEN_PROTOCOL`](research/SLEEVE_BREAK_EVEN_PROTOCOL.md) |
| `DS-c6ac870a` | Yahoo prices; FRED DTB3 cash; CEFConnect weekly closes (extreme-session check only) | 182 series (184 requested), 2006–2026 | 38 (37) | `cef_etf_tilt`, `cef_etf_tilt_lag`, `cef_etf_tilt_lag_reference`, `cef_etf_tilt_reference`, `cef_etf_tilt_staged`, `cef_etf_tilt_staged_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F366204` | [`BETA_TIMING_CONTROL_PROTOCOL`](research/BETA_TIMING_CONTROL_PROTOCOL.md), [`CEF_ETF_TILT_PROTOCOL`](research/CEF_ETF_TILT_PROTOCOL.md), [`CONVEXITY_CONTROL_PROTOCOL`](research/CONVEXITY_CONTROL_PROTOCOL.md), [`CREDIT_SLEEVE_MIX_PROTOCOL`](research/CREDIT_SLEEVE_MIX_PROTOCOL.md) |
| `DS-18cef162` | Yahoo prices; FRED DTB3 cash; CEFConnect weekly closes (extreme-session check only) | 331 series (333 requested), 2003–2026 | 31 (31) | `cef_discount`, `cef_discount_reference` | [R15](#r15-what-is-a-recorded-result-worth-after-deflating-by-its-familys-search), [R17](#r17-does-the-cef-discount-search-report-replay), [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404706`, `F404708`, `F404713`, `F404715`, `H404701`, `H404702` | [`BETA_TIMING_CONTROL_PROTOCOL`](research/BETA_TIMING_CONTROL_PROTOCOL.md), [`CONVEXITY_CONTROL_PROTOCOL`](research/CONVEXITY_CONTROL_PROTOCOL.md), [`DATA_REDISTRIBUTION_AUDIT`](research/DATA_REDISTRIBUTION_AUDIT.md), [`H404702_CAPACITY`](research/H404702_CAPACITY.md), [`MINER_TILT_PREPERIOD`](research/MINER_TILT_PREPERIOD.md), [`SLEEVE_BREAK_EVEN_PROTOCOL`](research/SLEEVE_BREAK_EVEN_PROTOCOL.md) |
| `DS-27a25f68` | Yahoo prices; FRED DTB3 cash | 12 series, 2006–2026 | 18 (18) | `beta_pair_product`, `beta_pair_product_reference`, `lottery_product_long`, `lottery_product_long_reference`, `lottery_product_recent`, `lottery_product_recent_reference`, `momentum_product_long`, `momentum_product_long_reference`, `momentum_product_recent`, `momentum_product_recent_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404738` | [`RISKY_PICKS_PROTOCOL`](research/RISKY_PICKS_PROTOCOL.md) |
| `DS-d038fe35` | Yahoo prices; FRED DTB3 cash | 126 series (160 requested), 2011–2026 | 11 (11) | `spinoff_drift`, `spinoff_drift_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404729` | [`DATA_REDISTRIBUTION_AUDIT`](research/DATA_REDISTRIBUTION_AUDIT.md), [`SPINOFF_PROTOCOL`](research/SPINOFF_PROTOCOL.md) |
| `DS-0205b226` | Yahoo prices; FRED DTB3 cash | 1260 series (1793 requested), 2020–2026 | 8 (8) | `earnings_premium`, `earnings_premium_reference`, `insider_cluster`, `insider_cluster_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404719`, `F404727` | [`DATA_REDISTRIBUTION_AUDIT`](research/DATA_REDISTRIBUTION_AUDIT.md), [`EARNINGS_PREMIUM_PROTOCOL`](research/EARNINGS_PREMIUM_PROTOCOL.md), [`INSIDER_CLUSTERS_PROTOCOL`](research/INSIDER_CLUSTERS_PROTOCOL.md) |
| `DS-33bafcfd` | Yahoo prices; FRED DTB3 cash | 6 series, 2015–2026 | 8 (8) | `gold_silver_ratio`, `gold_silver_ratio_reference`, `junior_miner_ratio`, `junior_miner_ratio_reference`, `placebo_ratio`, `placebo_ratio_reference`, `silver_miner_ratio`, `silver_miner_ratio_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F366201` | [`MINER_TILT_REPLICATION`](research/MINER_TILT_REPLICATION.md) |
| `DS-6edd69e3` | Yahoo prices; FRED DTB3 cash | 5 series, 2009–2026 | 7 (6) | `forward_watch.H366201`, `metal_trust_discount`, `metal_trust_discount_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F366202`, `H366201` | [`BETA_TIMING_CONTROL_PROTOCOL`](research/BETA_TIMING_CONTROL_PROTOCOL.md), [`METAL_TRUST_DISCOUNT_PROTOCOL`](research/METAL_TRUST_DISCOUNT_PROTOCOL.md), [`METAL_TRUST_FORWARD_WATCH`](research/METAL_TRUST_FORWARD_WATCH.md) |
| `DS-52eda901` | Yahoo prices; FRED DTB3 cash | 41 series, 1996–2026 | 5 (5) | `country_select`, `country_select_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404710` | [`DATA_REDISTRIBUTION_AUDIT`](research/DATA_REDISTRIBUTION_AUDIT.md) |
| `DS-9aeb5e6d` | Yahoo prices; FRED DTB3 cash | 2 series, 2005–2026 | 5 (5) | `levered_trend`, `levered_trend_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404737` | [`LEVERED_TREND_PROTOCOL`](research/LEVERED_TREND_PROTOCOL.md) |
| `DS-d063980c` | Yahoo prices; FRED DTB3 cash | 1 series, 2014–2026 | 5 (5) | `crypto_trend`, `crypto_trend_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404709` | — |
| `DS-f818af66` | Yahoo prices; FRED DTB3 cash | 5 series, 2009–2026 | 5 (4) | `forward_watch.H366201` | — | — | [`METAL_TRUST_FORWARD_WATCH`](research/METAL_TRUST_FORWARD_WATCH.md) |
| `DS-6f18a1b7` | Yahoo prices; FRED DTB3 cash | 4 series, 2015–2026 | 4 (4) | `miner_metal_ratio`, `miner_metal_ratio_reference`, `oil_trend_equities`, `oil_trend_equities_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F366200` | [`COMMODITY_LINKAGE_CONFIRMATION`](research/COMMODITY_LINKAGE_CONFIRMATION.md), [`MINER_TILT_REPLICATION`](research/MINER_TILT_REPLICATION.md) |
| `CEFNAV-2e74690e` | CEFConnect weekly price and NAV | 2 funds, — | 3 (2) | `forward_watch.H366201` | — | — | [`METAL_TRUST_FORWARD_WATCH`](research/METAL_TRUST_FORWARD_WATCH.md) |
| `DS-17251cec` | Yahoo prices; FRED DTB3 cash | 49 series, 2021–2026 | 3 (3) | `bdc_discount`, `bdc_discount_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404714` | — |
| `DS-1fc68b55` | Yahoo prices; FRED DTB3 cash | 5 series, 2012–2026 | 3 (3) | `credit_sleeve`, `credit_sleeve_reference` | — | — | [`CREDIT_SLEEVE_MIX_PROTOCOL`](research/CREDIT_SLEEVE_MIX_PROTOCOL.md), [`FALLEN_ANGEL_PROTOCOL`](research/FALLEN_ANGEL_PROTOCOL.md) |
| `DS-62945d51` | Yahoo prices; FRED DTB3 cash | 4 series, 2012–2026 | 3 (3) | `credit_sleeve`, `credit_sleeve_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404731` | [`CREDIT_SLEEVE_MIX_PROTOCOL`](research/CREDIT_SLEEVE_MIX_PROTOCOL.md), [`FALLEN_ANGEL_PROTOCOL`](research/FALLEN_ANGEL_PROTOCOL.md) |
| `DS-84167824` | Yahoo prices; FRED DTB3 cash | 3 series (4 requested), 2009–2026 | 3 (2) | `cef_product`, `cef_product_reference` | — | — | [`BETA_TIMING_CONTROL_PROTOCOL`](research/BETA_TIMING_CONTROL_PROTOCOL.md), [`CEF_PRODUCT_PROTOCOL`](research/CEF_PRODUCT_PROTOCOL.md), [`SLEEVE_BREAK_EVEN_PROTOCOL`](research/SLEEVE_BREAK_EVEN_PROTOCOL.md) |
| `DS-9731bf32` | Yahoo prices; FRED DTB3 cash | 68 series (113 requested), 2009–2026 | 3 (3) | `index_deletion`, `index_deletion_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404730` | [`DATA_REDISTRIBUTION_AUDIT`](research/DATA_REDISTRIBUTION_AUDIT.md), [`INDEX_DELETION_PROTOCOL`](research/INDEX_DELETION_PROTOCOL.md) |
| `DS-0853b44e` | Yahoo prices; FRED DTB3 cash | 3 series, 2005–2026 | 2 (2) | `microcap_product`, `microcap_product_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404736` | [`MICROCAP_PRODUCT_PROTOCOL`](research/MICROCAP_PRODUCT_PROTOCOL.md) |
| `DS-6e2f0f62` | Yahoo prices; FRED DTB3 cash | 3 series, 2017–2026 | 2 (2) | `cef_product`, `cef_product_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404732` | [`BETA_TIMING_CONTROL_PROTOCOL`](research/BETA_TIMING_CONTROL_PROTOCOL.md), [`CEF_PRODUCT_PROTOCOL`](research/CEF_PRODUCT_PROTOCOL.md) |
| `DS-7b7b5eba` | Yahoo prices; FRED DTB3 cash | 3 series, 2006–2026 | 2 (2) | `buyback_product`, `buyback_product_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404735` | [`BUYBACK_PRODUCT_PROTOCOL`](research/BUYBACK_PRODUCT_PROTOCOL.md) |
| `DS-bae9cfd9` | Yahoo prices; FRED DTB3 cash; CEFConnect weekly closes (extreme-session check only) | 172 series (332 requested), 1996–2003 | 2 (2) | `cef_discount`, `cef_discount_reference` | — | `F404717` | [`DATA_REDISTRIBUTION_AUDIT`](research/DATA_REDISTRIBUTION_AUDIT.md), [`H404702_PREPERIOD_TEST`](research/H404702_PREPERIOD_TEST.md), [`MINER_TILT_PREPERIOD`](research/MINER_TILT_PREPERIOD.md) |
| `DS-f247566b` | Yahoo prices; FRED DTB3 cash | 4 series, 2006–2026 | 2 (2) | `spinoff_product`, `spinoff_product_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404733` | [`SPINOFF_PRODUCT_PROTOCOL`](research/SPINOFF_PRODUCT_PROTOCOL.md) |
| `DS-fd08de9e` | Yahoo prices; FRED DTB3 cash | 4 series, 2009–2026 | 2 (2) | `merger_arb_product`, `merger_arb_product_reference` | [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | `F404734` | [`MERGER_ARB_PRODUCT_PROTOCOL`](research/MERGER_ARB_PRODUCT_PROTOCOL.md) |
| `FUT-ff5e7e3d` | Yahoo front-month futures | 1 series (CL=F), 2014–2026 | 2 (2) | `oil_trend_equities`, `oil_trend_equities_reference` | — | — | [`COMMODITY_LINKAGE_CONFIRMATION`](research/COMMODITY_LINKAGE_CONFIRMATION.md), [`DATA_REDISTRIBUTION_AUDIT`](research/DATA_REDISTRIBUTION_AUDIT.md) |
| `DS-44a8c3b7` | Yahoo prices; FRED DTB3 cash | 5 series, 2015–2026 | 1 (0) | `forward_watch.H366200` | — | — | — |
| `DS-6b9a09c2` | Yahoo prices; FRED DTB3 cash | 5 series, 2009–2026 | 1 (1) | `forward_watch.H366201` | — | — | [`FORWARD_ROUTE_PROPOSAL`](research/FORWARD_ROUTE_PROPOSAL.md), [`METAL_TRUST_FORWARD_WATCH`](research/METAL_TRUST_FORWARD_WATCH.md) |
| `DS-c7c04790` | Yahoo prices; FRED DTB3 cash | 5 series, 2015–2026 | 1 (1) | `forward_watch.H366200` | — | — | — |
| `DS-89c27562` | Bundesbank (Frankfurt) prices; Yahoo prices; FRED DTB3 cash | 3 series, 1983–1998 | 0 (0) | — | — | — | [`MINER_TILT_PREPERIOD`](research/MINER_TILT_PREPERIOD.md) |

## Summary

Entry numbers are stable, so links to them keep working: a new entry takes the next number
and is filed under its topic.

| # | Reader's question | Study | Kind | Inputs | Verified 2026-11-28 |
|---|---|---|---|---|---|
| [R1](#r1-what-did-an-index-announcement-say-on-each-day) | What did an index announcement say on each day? | IX-01 | Fixture demonstration | Committed | ran, matches |
| [R2](#r2-what-did-holders-of-a-vanished-stock-receive) | What did holders of a vanished stock receive? | CA-00 | Fixture demonstration; the coverage figure is archived (a re-run is a fresh replay) | Committed; coverage needs public network | outcome ran, matches; coverage not replayable |
| [R3](#r3-when-did-each-corporate-action-fact-become-knowable) | When did each corporate-action fact become knowable? | CA-01 | Fixture demonstration | Committed | ran, matches |
| [R4](#r4-do-index-additions-and-deletions-move-prices-predictably) | Do index additions and deletions move prices predictably? | IX-00 | Recomputation (pooling); batch figures need a fresh replay | Committed (guards and pooling); batches need public network | guards and pooling ran; batches not replayable |
| [R5](#r5-can-sec-acceptance-times-be-turned-into-tradable-times-without-sec-access) | Can SEC acceptance times be turned into tradable times without SEC access? | EDGAR ledger | Fixture demonstration (code only; no ledger rows exist) | Committed | 71 tests ran |
| [R6](#r6-how-much-overnight-loss-does-an-exact-stop-backtest-hide) | How much overnight loss does an exact-stop backtest hide? | Studies #16–69 | Archived result; 24 runtime audits are committed | Not obtainable (the audits: committed) | fails cleanly at its input check; the audits run |
| [R7](#r7-what-win-rate-does-a-bracket-need-to-break-even-after-costs) | What win rate does a bracket need to break even after costs? | F179 | Recomputation | Committed (stdlib) | ran, matches |
| [R8](#r8-does-one-fixed-cost-per-backtest-get-a-dip-buyers-trading-costs-right) | Does one fixed cost per backtest get a dip-buyer's costs right? | F242 / F245 | Recomputation | Committed (stdlib) | ran; matches F245's corrected figures, not F242's |
| [R9](#r9-does-an-active-daily-mean-reversion-engine-beat-a-static-6040) | Does an active daily mean-reversion engine beat a static 60/40? | Study #2 (D6) | Archived result; a re-run is a fresh replay | Public network | not replayable here; exits 2 cleanly |
| [R10](#r10-does-a-held-to-maturity-bond-ladder-really-have-no-drawdown) | Does a held-to-maturity bond ladder really have no drawdown? | Study #12 | Archived result, a re-run a fresh replay; `--selfcheck` is a synthetic demonstration | Public network; self-check committed | self-check ran; study not replayable |
| [R11](#r11-do-the-static-mix-conclusions-survive-the-other-stockbond-correlation-regime) | Do the static-mix conclusions survive the other stock–bond correlation regime? | Study #13 | Archived result; a re-run is a fresh replay | Public network | not replayable here; exits 2 cleanly |
| [R12](#r12-how-wide-is-the-uncertainty-around-a-backtests-headline-numbers) | How wide is the uncertainty around a backtest's headline numbers? | `src/backtest/uncertainty.py` | Synthetic demonstration | Committed | ran, deterministic |
| [R13](#r13-do-log--and-simple-return-sharpe-ratios-differ-enough-to-matter) | Do log- and simple-return Sharpe ratios differ enough to matter? | F147 / F153 | Recomputation | Committed (stdlib) | ran; one count differs from the node |
| [R21](#r21-does-any-daily-timing-rule-beat-a-static-6040) | Does any daily timing rule beat a static 60/40? | F404704 | Recomputation, including the post-hoc vol-matched diagnostic from a recovered cash leg | Committed (derived return series; prices private) | ran, matches |
| [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone) | Which recorded daily-search verdicts recompute from the ledger alone? | 25 daily findings | Recomputation | Committed (derived return series; prices private) | 24 of 25 reproduce (2 need the cash leg recovered as in tutorial 4); F404729's gate statistic is not printed |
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
writeup and the web, not on a run a reader can repeat. The program's audits of the paper
trader's own records are different: 24 of the program's 54 studies read only committed source
and the `data/live_runs` archive, and their figures reproduce offline from the audit function:
`--audits` runs seventeen of them (it calls only the functions that take no arguments and end in
`_audit`), and the other seven, such as `archived_incomplete_bar_materiality()`, need a direct
call. Six are listed in appendix A (studies #44, #45 and #47–#50; #46 is
not one of them) and eighteen in appendix B.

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
**Kind / inputs:** archived result; a re-run is a fresh replay · public network. Two Yahoo adjusted-close panels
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
**Kind / inputs:** the study is an **archived result**, a re-run a **fresh replay** · public network (Yahoo constant-maturity
yields `^IRX`/`^FVX`/`^TNX`/`^TYX` fetched with `period="max"`, 19 ETFs, and FRED `CPIAUCSL`;
none of the three caches is committed or pinned). `--selfcheck` is a synthetic demonstration
of the zero-coupon identities the ladder math rests on (hard-coded yields), and needs no data.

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
**Kind / inputs:** archived result; a re-run is a fresh replay · public network: Yahoo (`^GSPC`, `SPY`, `IEF`, yield indices,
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

`tools/trial_ledger.py relative` judges recorded search trials against a recorded benchmark
trial from the ledger alone: each member's active series, Hansen's SPA over all of them, and
the active DSR of the best, charged for the prior search the run declared when its grid was
frozen (read from its `run_open` row; `--prior N` overrides). For a family judged on another
series (vol-matched, or with the sign reversed) it says so first:

```bash
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T005053Z-9336581d#0' \
  TR-20261006T005054Z-9e4bbccf
```

<!-- tutorial: expected -->
```text
benchmark   TR-20261006T005053Z-9336581d#0  (daily_alloc_reference.v1)
members     27 trial(s) from 1 run(s), 4861 sessions 2007-06-08..2026-10-02
best        TR-20261006T005054Z-9e4bbccf#13  active Sharpe +0.02  (dualmom {"lookback_months":6,"safe":"IEF"})
SPA         family p 0.90 / 0.90 / 0.90 at mean blocks 20 / 63 / 126 sessions
prior       30 (recorded in TR-20261006T005054Z-9e4bbccf's run_open)
active DSR  0.0003  (SR0 0.81; N 39.0 = 9.0 effective + 30 declared prior + 0 unknown-result)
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

### R22. Which recorded daily-search verdicts recompute from the ledger alone?

**Study:** every daily search with a counted grid and a recorded benchmark in
[`research/DAILY_STRATEGIES.md`](research/DAILY_STRATEGIES.md)'s results table, 25 findings
across ETF timing, crypto trend, country selection, CEF and BDC discounts, spin-offs, index
deletions, credit sleeves, single-product tests, earnings, commodity linkage and metal trusts.
**Kind / inputs:** recomputation · committed. Each family's daily return series and its
benchmark's are committed with the trial ledger; the price snapshots they came from are private
(see [what each private data set unlocks](#what-each-private-data-set-unlocks)). Needs numpy and
pandas; about ten seconds a command.

For each finding, the benchmark trial, the members and the declared prior were chosen the way
the recorded run did: the frozen grid's points on the same snapshot and window at cost 1.0 (as
`tools/domain_search.py report()` picks them), with the prior from the run's own context or the
domain (`src/research/daily_domains.py`). One agent per three findings worked these out from
the node, the writeup and the domain code; every command below was then re-run offline, and its
output is what the table shows. Two of the commands, with the output they print:

```bash
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T041257Z-543c1d3b#0' \
  TR-20261006T041259Z-586c5c02
```

<!-- tutorial: expected -->
```text
benchmark   TR-20261006T041257Z-543c1d3b#0  (crypto_trend_reference.v1)
members     4 trial(s) from 1 run(s), 4035 sessions 2015-09-18..2026-10-04
best        TR-20261006T041259Z-586c5c02#3  active Sharpe +0.83  (crypto_trend {"ma_days":365})
SPA         family p 0.00 / 0.01 / 0.01 at mean blocks 20 / 63 / 126 sessions
prior       3 (recorded in TR-20261006T041259Z-586c5c02's run_open)
active DSR  0.9989  (SR0 0.07; N 6.0 = 3.0 effective + 3 declared prior + 0 unknown-result)
```

A registered hypothesis is judged on its registered point, not the family's best, so
`--candidate` names it (H404701, `F404706`). The NOTE names later runs of the same points that
were not given: here the admission gate's two replays of H404701 (`tools/admit.py`), which
judge it on their own terms:

```bash
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T012341Z-86834435#0' \
  TR-20261006T012346Z-0af751b2 --candidate 'TR-20261006T012346Z-0af751b2#0'
```

<!-- tutorial: expected -->
```text
benchmark   TR-20261006T012341Z-86834435#0  (cef_discount_reference.v1)
members     6 trial(s) from 1 run(s), 5725 sessions 2003-12-31..2026-10-02
NOTE        later runs of these points exist in the ledger and were not given: TR-20261006T020819Z-b1919ce8#0, TR-20261006T034523Z-d30a5503#0
candidate   TR-20261006T012346Z-0af751b2#0  active Sharpe +1.05  (cef_discount {"fraction":0.2,"signal":"level"})
SPA         family p 0.00 / 0.00 / 0.00 at mean blocks 20 / 63 / 126 sessions; candidate p 0.0000 / 0.0000 / 0.0000
prior       4 (recorded in TR-20261006T012346Z-0af751b2's run_open)
active DSR  1.0000  (SR0 0.23; N 8.0 = 4.0 effective + 4 declared prior + 0 unknown-result)
```

| Finding | Family | Printed: active Sharpe; SPA family p (blocks 20 / 63 / 126); active DSR | Recorded | Reproduces? |
|---|---|---|---|---|
| `F404705` | `daily_alloc` | best +0.13; SPA 0.88 / 0.86 / 0.86; DSR 0.0009 (SR0 0.83) | "Best: FOMC announcement-day tilt, active Sharpe +0.13 over the 60/40"; "Familywise SPA_c over all 31 daily trials: p 0.86-0.88 at mean blocks 20/63/126."; "Active DSR 0.0009 (N 48 = 12 effective + 36 declared prior)."; "Sell-in-May: +0.07/+0.08" | yes |
| `F404707` | `daily_alloc` | best +0.13; SPA 0.93 / 0.89 / 0.91; DSR 0.0021 (SR0 0.77) | "Long tenors (10/20/30y): active Sharpe -0.17"; "All coupons: -0.44."; "Familywise SPA over all 35 ETF trials: p 0.89-0.93. Null." | yes |
| `F404711` | `daily_alloc` | best +0.13; SPA 0.96 / 0.94 / 0.95; DSR 0.0038 (SR0 0.73) | "4-week: active Sharpe +0.07 (vol-matched -0.18; eras +0.14 / +0.36 / -0.56)."; "13-week: -0.16 (vol-matched -0.48)."; "SPA over all 37 ETF trials: p 0.94-0.96." | yes |
| `F404712` | `daily_alloc` | best +0.13; SPA 0.98 / 0.97 / 0.98; DSR 0.0094 (SR0 0.65) | "lunar 3d: -0.07 (-0.14)." "lunar 7d: -0.13 (-0.23)." "geomagnetic Ap>=30: -0.16 (+0.01)." "geomagnetic Ap>=50: -0.46 (-0.40)." "Familywise SPA over all 41 ETF trials: p 0.98." (the node gives no best-member active Sharpe and no DSR) | yes (block 20 is 0.9784 and block 126 is 0.9766, the recorded 0.98; block 63 is 0.9678, printed 0.97) |
| `F404709` | `crypto_trend` | best +0.83; SPA 0.00 / 0.01 / 0.01; DSR 0.9989 (SR0 0.07) | "active Sharpe +0.72 to +0.83; SPA family p 0.003-0.010; active DSR 0.999." | yes (to 4 decimals the family p is 0.0026 / 0.0058 / 0.0088; the recorded upper end, 0.010, is block 126's candidate p, 0.0098) |
| `F404710` | `country_select` | best +0.20; SPA 0.44 / 0.46 / 0.50; DSR 0.1919 (SR0 0.36) | "momentum 6m: +0.20 (+0.17)"; "momentum 12m: +0.07."; "1-month reversal: -0.18."; "low volatility: -0.25."; "SPA family p 0.44-0.50. Active DSR 0.19 (N 13)." | yes |
| `F404706` | `cef_discount` | candidate +1.05; SPA 0.00 / 0.00 / 0.00 (candidate 0.0000 / 0.0000 / 0.0000); DSR 1.0000 (SR0 0.23) | "active DSR 1.0000 (active Sharpe +1.05 vs SR0 0.23, N 8)"; "Hansen SPA_c adjusted p < 0.0001 at mean blocks 20/63/126"; "beat the equal-weight CEF universe by +4.7%/yr net" | yes, with `--candidate` (the registered H404701 point; the family's top member is another) |
| `F404708` | `cef_discount` | candidate +1.05; SPA 0.00 / 0.00 / 0.00 (candidate 0.0002 / 0.0000 / 0.0000); DSR 0.9367 (SR0 0.73) | "Result: active Sharpe +0.08 for both"; "SR0 rose from 0.23 to 0.73, and H404701's active DSR fell from 1.0000 to 0.9367, below its registered 0.95"; "familywise SPA still passes (adjusted p 0.0002)" | yes, with `--candidate` (H404701's point, after the tax-loss trials joined) |
| `F404713` | `cef_discount` | best +1.44; SPA 0.00 / 0.00 / 0.00; DSR 0.9899 (SR0 0.94) | "active Sharpe +1.44, DSR 0.99" (title); "active DSR 0.9899 against the CEF family's whole search, including the null tax-loss trials that sank H404701 (N 16, SR0 0.94)"; "Hansen SPA_c adjusted p < 0.0001 at mean blocks 20/63/126 (K=12)" | yes |
| `F404714` | `bdc_discount` | best +0.54; SPA 0.15 / 0.13 / 0.14; DSR 0.8560 (SR0 0.00) | "cheapest 1/5: active Sharpe +0.54 (vol-matched +0.51)"; "cheapest 1/3: +0.43"; "SPA p 0.13-0.15 (K=2). Active DSR 0.86." | yes |
| `F404729` | `spinoff_drift` | best +0.80; SPA 0.01 / 0.02 / 0.02; DSR 0.9970 (SR0 0.00) | "familywise p_gate 0.086 = 0.0216 x (1+3) > 0.05, though its DSR diagnostic is 0.997"; "+8.85%/yr active at 2x cost" | partly: the active Sharpe, SPA and DSR diagnostic, yes; the v2 gate statistic (p_gate 0.0216 × 4) is not printed |
| `F404730` | `index_deletion` | best +0.31; SPA 0.20 / 0.23 / 0.22; DSR 0.8571 (SR0 0.00) | "an active Sharpe of +0.31 (k = 21) and +0.18 (k = 1) against IJH over 2014-2026, but vol-matched only +0.14 and +0.01, SPA p 0.20-0.22, active DSR 0.857" | yes, to rounding (block 63 is 0.2254: printed 0.23, recorded 0.22) |
| `F404731` | `credit_sleeve` | best +0.30; SPA 0.03 / 0.02 / 0.02; DSR 0.8719 (SR0 0.00) | Node: "active Sharpe +0.30 (vol-matched +0.20), SPA p 0.022-0.026"; FALLEN_ANGEL_PROTOCOL.md: "SPA p 0.026, 0.022 and 0.024 at blocks 20/63/126". No active DSR recorded. Amendment: "FALN ... active Sharpe +0.31 vs HYG over 2016-2026, and ANGL +0.24 on the same window; SPA p 0.13-0.17". | yes |
| `F404732` | `cef_product` | best +0.59; SPA 0.00 / 0.00 / 0.00; DSR 0.9654 (SR0 0.00) | Node: "active Sharpe +0.59, vol-matched +0.52 ... SPA p 0.0012 / <0.0002 / 0.0002 (B = 5000), active DSR 0.965"; amendment (MDCEX): "active Sharpe +0.58 (vol-matched +0.45) ... SPA p 0.017-0.022", protocol "active DSR 0.98". | yes |
| `F404733` | `spinoff_product` | best +0.04; SPA 0.41 / 0.42 / 0.42; DSR 0.5719 (SR0 0.00) | Node: "active Sharpe +0.04 (vol-matched -0.02) ... SPA p 0.42"; SPINOFF_PRODUCT_PROTOCOL.md: "SPA p 0.42 at every block; active DSR 0.57; t ≈ 0.18". | yes, to rounding (block 20 is 0.4150: printed 0.41, recorded 0.42) |
| `F404734` | `merger_arb_product` | best +0.05; SPA 0.41 / 0.40 / 0.41; DSR 0.5742 (SR0 0.00) | Node: "active Sharpe +0.05 (vol-matched +0.03), SPA p 0.40-0.41". Protocol (MERGER_ARB_PRODUCT_PROTOCOL.md): "SPA p 0.40-0.41; active DSR 0.57." | yes |
| `F404735` | `buyback_product` | best -0.04; SPA 1.00 / 1.00 / 1.00; DSR 0.4216 (SR0 0.00) | Node: "active Sharpe -0.04 (vol-matched -0.06) ... SPA p 1.00". Protocol (BUYBACK_PRODUCT_PROTOCOL.md): "SPA p 1.00 at every block; active DSR 0.42." | yes |
| `F404736` | `microcap_product` | best -0.14; SPA 1.00 / 1.00 / 1.00; DSR 0.2678 (SR0 0.00) | Node: "active Sharpe -0.14 (vol-matched -0.17) ... SPA p 1.00". Protocol (MICROCAP_PRODUCT_PROTOCOL.md): "SPA p 1.00 at every block; active DSR 0.27." | yes |
| `F404727` | `earnings_premium` | best -1.62; SPA 1.00 / 1.00 / 1.00; DSR 0.0000 (SR0 0.90) | Node: "active Sharpe -1.62 (30-day window) and -2.69 (7-day)"; "SPA p = 1.00, active DSR 0.00". Writeup (EARNINGS_PREMIUM_PROTOCOL.md): "SPA p = 1.00 at every block; active DSR 0.00." | yes |
| `F404737` | `levered_trend` | best +0.50; SPA 0.01 / 0.02 / 0.01; DSR 0.5484 (SR0 0.47) | Node: "vol-matched active Sharpe +0.02 (t 0.09), -0.06 without 2008, familywise SPA 0.40-0.42". Writeup: "Active DSR 0.04". Writeup plain-active column vs SPY: timed SSO daily "+0.14", tranched "+0.25", timed SPY 1x "-0.23", held SSO "+0.50". | yes, from a recovered cash leg (below): vol-matched +0.02 / +0.08 / +0.07 / −0.37, SPA 0.42 / 0.42 / 0.40; the tool's plain-active line is not the verdict |
| `F404738` | `lottery_product_recent` | best +0.23; SPA 0.49 / 0.45 / 0.42; DSR 0.4352 (SR0 0.28) | Node: "Lottery, 2015-26: FFTY -0.74, IPO -0.53, FPX -0.38, ARKK -0.28, SPHB -0.28, familywise SPA on the negated series 0.004/0.001/0.002". No plain-active or DSR figures are recorded in the node or in RISKY_PICKS_PROTOCOL.md. | yes, from a recovered cash leg (below): vol-matched FFTY −0.74, IPO −0.53, FPX −0.38, ARKK −0.28, SPHB −0.28; SPA on the negated series 0.004 / 0.001 / 0.002; the tool's plain-active line is not the verdict |
| `F366200` | `miner_metal_ratio` | best +0.27; SPA 0.13 / 0.11 / 0.09; DSR 0.8133 (SR0 0.00) | Node: "active Sharpe +0.27, eras +0.01/+0.22/+0.67, worst-block SPA p 0.131 -> uninformative"; title: "not significant (SPA p 0.09-0.13)". Writeup: "(SPA t +1.12 to +1.35)". No active DSR recorded (the writeup promised "the active DSR at N = 1401" as a diagnostic but never reports it). | yes |
| `F366201` | `silver_miner_ratio` | best +0.34; SPA 0.09 / 0.10 / 0.09; DSR 0.8698 (SR0 0.00) | Node: "SIL/SLV: CAGR 19.05% vs 16.15%, active +2.46%/yr, Sharpe +0.34, eras +0.02/+0.90/+0.24, drop-one-era all positive, worst-block SPA p 0.096 -> uninformative"; title: "(SIL/SLV +0.34, GDXJ/GLD +0.32, GDX/GLD +0.27 active Sharpe) ... controls (GLD/SLV -0.20, IWM/SPY +0.10)". No DSR recorded. | yes |
| `F366202` | `metal_trust_discount` | best +0.43; SPA 0.02 / 0.01 / 0.01; DSR 0.9545 (SR0 0.00) | Node: "active +0.74%/yr, active Sharpe +0.43 (vol-matched +0.41), eras +0.59/+0.26/+0.42, SPA p 0.022/0.014/0.010, 2x cost +0.19"; "Not admissible under gate rules v2 (0.022 x 23 ~ 0.51)". No DSR recorded. | yes |
| `F366204` | `cef_etf_tilt` | best +0.57; SPA 0.05 / 0.06 / 0.05; DSR 0.9674 (SR0 0.00) | Node: "Total: CAGR 6.42% vs 5.63%, active Sharpe +0.57 (t 1.82), worst-block SPA p 0.056, 2x cost +0.19"; title: "the tilt earns +1.26%/yr (active Sharpe +0.57, SPA p 0.056)". Writeup: "p 0.056 (blocks 0.054 / 0.056 / 0.051)". No DSR recorded. | yes |

**Shows:** 24 of the 25 verdicts recompute from committed data alone: 20 with `relative` as
it stands, two (H404701's) once `--candidate` names the registered point, and the two judged on
the **vol-matched** series (`F404737` levered trend, `F404738` risky picks, the latter with its
sign reversed) once the cash leg is recovered from the ledger as in tutorial 4 step 5 (the
block below). For `F404729` the statistics recompute but the v2 gate's `p_gate` (0.0216 × 4) is
not printed. Where a node records a DSR, the printed DSR equals it to the precision recorded;
where it records a range of p-values, the printed values agree to rounding (the four edge cases,
`F404709`, `F404712`, `F404730` and `F404733`, are spelled out in the table). **Does not show:** era Sharpes and the
vol-matched columns of the other rows, or that the series are right (re-running the rules needs
the private snapshots). **One observation, recorded for the owner, not changed:** in the
13 rows whose SR0 is 0.00 (`F404714`, `F404729`, `F404730`, `F404731`, `F404732`, `F404733`, `F404734`, `F404735`, `F404736`, `F366200`, `F366201`, `F366202`, `F366204`), the family's
members form a single cluster, so the cross-trial Sharpe variance is zero, SR0 is 0 whatever
prior is declared and the declared prior never moves those DSRs; the recorded DSRs were computed
the same way. **Verified here:** on every test run,
[`tests/test_reproduce_recomputations.py`](../tests/test_reproduce_recomputations.py) runs all 25
commands and holds each to its row of the table (the printed figures, the family, and each
four-decimal p-value the last column cites, at the block and of the kind it names); holds this
paragraph's counts and the findings it names, the SR0 list and the priors below to the table and
the ledger; and runs the recipe below, holding its output to the expected block and the
vol-matched figures in the table and the prose to that output.

The vol-matched recomputations for `F404737` and `F404738`: the cash leg is read from the
ETF-timing search's turn-of-month rule, which holds only cash on most sessions, and carried to
each family's own sessions; `F404738`'s verdict series is negated because the domain asks
whether the funds *lose* to SPY (`sign=-1` in `src/research/daily_domains.py`). Each member is
labelled by its grid parameters. For `F404737`, `SSO` is SSO held and the other three are
timed by SPY's 200-day average; the writeup lists them in grid order, `SSO daily SPY 200`
+0.02, `SSO tranched SPY 200` +0.08, `SPY daily SPY 200` +0.07 and `SSO` −0.37. Its first 224
sessions precede the first cash-only session (2007-06-13), so their rate is carried back. The
writeup's active DSR (0.04) is not recomputed here.

```bash
venv/bin/python - <<'EOF'
import sys
sys.path.insert(0, ".")
import pandas as pd
from src.research import trials, allocation_stats as stats
from src.research.daily_trials import stored_returns

recs = list(trials.iter_trials())
key = {r.key: r for r in recs}
tom = next(r for r in recs if r.run_id == "TR-20261006T005054Z-9e4bbccf"
           and r.spec["params"]["params"] == {"first": -1, "last": 3, "off": "cash"})
t = stored_returns(trials.load_returns([tom])[tom.key])
month = pd.Series(t.index.to_period("M"), index=t.index)
cash_only = (month.groupby(month).cumcount(ascending=False) + 1 > 2) & (month.groupby(month).cumcount() + 1 > 3)
rate = (t / t.index.to_series().diff().dt.days).where(cash_only).dropna()   # per calendar day

for finding, benchmark, search, sign in (
        ("F404737", "TR-20261008T152822Z-80310298#0", "TR-20261008T152830Z-b81f40c2", 1),
        ("F404738", "TR-20261008T153109Z-f7cca740#0", "TR-20261008T153110Z-b4f08d24", -1)):
    members = [r.key for r in recs if r.run_id == search and r.status == "ok"]
    series = {k: stored_returns(s) for k, s in trials.load_returns([key[k] for k in members + [benchmark]]).items()}
    bench = series[benchmark]
    cash = rate.reindex(rate.index.union(bench.index)).ffill().bfill().reindex(bench.index) \
           * bench.index.to_series().diff().dt.days.fillna(1)
    matched = {k: sign * stats.vol_matched_active(series[k], bench, cash) for k in members}
    print(finding)
    for k in sorted(members, key=lambda k: stats.annualized_sharpe(sign * matched[k])):
        label = " ".join(map(str, key[k].spec["params"]["params"].values()))
        print(f"  {label:<20} vol-matched Sharpe {stats.annualized_sharpe(sign * matched[k]):+.2f}")
    best = max(matched, key=lambda k: stats.annualized_sharpe(matched[k]))
    print("  SPA on the negated series:" if sign < 0 else "  SPA:",
          " / ".join(f"{b['spa_pvalue']:.3f}" for b in stats.familywise(matched, best)))
EOF
```

<!-- tutorial: expected -->
```text
F404737
  SSO                  vol-matched Sharpe -0.37
  SSO daily SPY 200    vol-matched Sharpe +0.02
  SPY daily SPY 200    vol-matched Sharpe +0.07
  SSO tranched SPY 200 vol-matched Sharpe +0.08
  SPA: 0.417 / 0.419 / 0.402
F404738
  FFTY                 vol-matched Sharpe -0.74
  IPO                  vol-matched Sharpe -0.53
  FPX                  vol-matched Sharpe -0.38
  ARKK                 vol-matched Sharpe -0.28
  SPHB                 vol-matched Sharpe -0.28
  SPA on the negated series: 0.004 / 0.001 / 0.002
```

The 25 commands (run any of them; add `--all` to list every member's active Sharpe, which the
per-member figures in the Recorded column need). Each passes its prior explicitly. Omitting `--prior` reads the
latest run's recorded value instead, which agrees for 24 of the 25; for `F404708`
the recorded verdict charged H404701's registered 4, while the tax-loss run itself declared 7:

```text
# F404705
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T005053Z-9336581d#0' TR-20261006T005054Z-9e4bbccf TR-20261006T005717Z-89504c2e --prior 36
# F404707
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T005053Z-9336581d#0' TR-20261006T005054Z-9e4bbccf TR-20261006T005717Z-89504c2e TR-20261006T033350Z-100895f2 --prior 39
# F404711
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T005053Z-9336581d#0' TR-20261006T005054Z-9e4bbccf TR-20261006T005717Z-89504c2e TR-20261006T033350Z-100895f2 TR-20261006T042726Z-0d9b11e0 --prior 42
# F404712
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T005053Z-9336581d#0' TR-20261006T005054Z-9e4bbccf TR-20261006T005717Z-89504c2e TR-20261006T033350Z-100895f2 TR-20261006T042726Z-0d9b11e0 TR-20261006T043033Z-e6888867 --prior 48
# F404709
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T041257Z-543c1d3b#0' TR-20261006T041259Z-586c5c02 --prior 3
# F404710
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T042429Z-9af67813#0' TR-20261006T042433Z-06e8ebf2 --prior 9
# F404706
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T012341Z-86834435#0' TR-20261006T012346Z-0af751b2 --prior 4 --candidate 'TR-20261006T012346Z-0af751b2#0'
# F404708
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T012341Z-86834435#0' TR-20261006T012346Z-0af751b2 TR-20261006T033646Z-99f4e4d7 --prior 4 --candidate 'TR-20261006T012346Z-0af751b2#0'
# F404713
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T012341Z-86834435#0' TR-20261006T012346Z-0af751b2 TR-20261006T033646Z-99f4e4d7 TR-20261006T034817Z-5245a64f --prior 9
# F404714
venv/bin/python tools/trial_ledger.py relative 'TR-20261006T044857Z-8a38b015#0' TR-20261006T044858Z-0d5e4d14 --prior 3
# F404729
venv/bin/python tools/trial_ledger.py relative 'TR-20261007T011447Z-a0562a41#0' TR-20261007T011447Z-df9569e4 --prior 3
# F404730
venv/bin/python tools/trial_ledger.py relative 'TR-20261007T041447Z-15e802e9#0' TR-20261007T041447Z-92a865a1 --prior 3
# F404731
venv/bin/python tools/trial_ledger.py relative 'TR-20261007T041712Z-eb23cf97#0' 'TR-20261007T041737Z-d7a2fb16#0' --prior 3
# F404732
venv/bin/python tools/trial_ledger.py relative 'TR-20261007T045201Z-e56e6db5#0' TR-20261007T045202Z-1202df3f --prior 3
# F404733
venv/bin/python tools/trial_ledger.py relative 'TR-20261007T045426Z-18ae33ba#0' TR-20261007T045427Z-440cc688 --prior 3
# F404734
venv/bin/python tools/trial_ledger.py relative 'TR-20261007T045652Z-503cfb54#0' TR-20261007T045654Z-7df87da4 --prior 3
# F404735
venv/bin/python tools/trial_ledger.py relative 'TR-20261007T051248Z-be1015aa#0' TR-20261007T051250Z-c849ef9d --prior 3
# F404736
venv/bin/python tools/trial_ledger.py relative 'TR-20261007T051431Z-ccc46ddf#0' TR-20261007T051433Z-bb546742 --prior 3
# F404727
venv/bin/python tools/trial_ledger.py relative 'TR-20261007T005042Z-27c366e9#0' TR-20261007T005045Z-614e46c5 --prior 3
# F404737
venv/bin/python tools/trial_ledger.py relative 'TR-20261008T152822Z-80310298#0' TR-20261008T152830Z-b81f40c2 --prior 7
# F404738
venv/bin/python tools/trial_ledger.py relative 'TR-20261008T153109Z-f7cca740#0' TR-20261008T153110Z-b4f08d24 --prior 3
# F366200
venv/bin/python tools/trial_ledger.py relative 'TR-20261008T182652Z-4438fd59#0' TR-20261008T182653Z-472f2194 --prior 1401
# F366201
venv/bin/python tools/trial_ledger.py relative 'TR-20261008T185506Z-22d9e398#0' TR-20261008T185507Z-f8c2a60f --prior 2
# F366202
venv/bin/python tools/trial_ledger.py relative 'TR-20261008T185928Z-5c567742#0' TR-20261008T185930Z-9488e29b --prior 22
# F366204
venv/bin/python tools/trial_ledger.py relative 'TR-20261009T073344Z-da2b0d8d#0' TR-20261009T073545Z-b39f895c --prior 24
```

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
is the active-series DSR, a different statistic; it too recomputes offline from the ledger, with
`tools/trial_ledger.py relative` ([R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone)).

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
it, both of which [R22](#r22-which-recorded-daily-search-verdicts-recompute-from-the-ledger-alone)
recomputes offline from the ledger's committed series without the store. The tool needs the full 64-character shas; the 8-character prefixes in the web are not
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

Of the 194 writeups under `docs/research/`, 54 open with a machine-readable inline `**Reproduce:**`
line. Each is listed here by the tool it names, with what that tool needs and what it did
offline from a clean clone on 2026-11-28 ("exits 2" means it printed "no usable price data" and
the reason, wrote no cache, and needs the named source to run). `tests/test_tutorials.py`
fails if a writeup gains a Reproduce line that this table does not cover. Writeups without such
a line — protocols, decision records, memos, and studies that give their command in the body —
are classified in [appendix B](#appendix-b-every-other-writeup).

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
| `tools/live_backtest_reconciliation_study.py` | [`D6_live_backtest_reconciliation`](research/D6_live_backtest_reconciliation.md) | Not obtainable: the Pi's trade export (never committed) and two hourly caches — an archived result | exits 2 naming the inputs | — |
| `tools/overnight_gap_risk_study.py` | the 29 execution-risk writeups listed below | Not obtainable: four derived CSVs never committed and six sha-pinned `/tmp` vendor panels, in no store — an archived result | `--selfcheck`: exit 1 at its input check; otherwise exits 2 | [R6](#r6-how-much-overnight-loss-does-an-exact-stop-backtest-hide) |
| `tools/overnight_gap_risk_study.py` (the audit functions) | [`D6_closing_auction_runtime_readiness`](research/D6_closing_auction_runtime_readiness.md), [`D6_sanitized_holiday_runtime_evidence`](research/D6_sanitized_holiday_runtime_evidence.md), [`D6_historical_duplicate_writer_forensics`](research/D6_historical_duplicate_writer_forensics.md), [`D6_archived_incomplete_bar_materiality`](research/D6_archived_incomplete_bar_materiality.md), [`D6_exchange_calendar_closed_cycle_audit`](research/D6_exchange_calendar_closed_cycle_audit.md), [`D6_live_bar_completion_timezone_audit`](research/D6_live_bar_completion_timezone_audit.md) | Committed: each reads committed source and the `data/live_runs` archive; the writeups' own `--selfcheck` stops at its input check (four never-committed CSVs) | runs offline, 2026-11-28: `closing_auction_runtime_readiness` via `--audits`: ok; `sanitized_holiday_runtime_evidence` via a direct call of `sanitized_holiday_runtime_evidence()`; `historical_duplicate_writer_forensics` via a direct call of `historical_duplicate_writer_forensics()`; `archived_incomplete_bar_materiality` via a direct call of `archived_incomplete_bar_materiality()`: 543 rows, 297 (54.7%) incomplete, as recorded; `exchange_calendar_closed_cycle_audit` via a direct call of `exchange_calendar_closed_cycle_audit(closing_auction_runtime_readiness_audit())`: 76 off-calendar cycles, as recorded; `live_bar_completion_timezone_audit` via a direct call of `live_bar_completion_timezone_audit(historical_duplicate_writer_forensics())` | [R6](#r6-how-much-overnight-loss-does-an-exact-stop-backtest-hide) |

**The execution-risk writeups that run `tools/overnight_gap_risk_study.py`** (the 29 whose figures need the archived inputs): [`D6_calendar_gap_mitigation_study`](research/D6_calendar_gap_mitigation_study.md), [`D6_close_proxy_policy_sensitivity`](research/D6_close_proxy_policy_sensitivity.md), [`D6_closing_auction_benchmark_identity`](research/D6_closing_auction_benchmark_identity.md), [`D6_closing_auction_evidence_protocol`](research/D6_closing_auction_evidence_protocol.md), [`D6_corporate_action_gap_audit`](research/D6_corporate_action_gap_audit.md), [`D6_corrected_execution_ledger`](research/D6_corrected_execution_ledger.md), [`D6_cross_instrument_gap_history`](research/D6_cross_instrument_gap_history.md), [`D6_entry_bar_calibration_study`](research/D6_entry_bar_calibration_study.md), [`D6_execution_semantics_study`](research/D6_execution_semantics_study.md), [`D6_fixed_cohort_dependence_stress`](research/D6_fixed_cohort_dependence_stress.md), [`D6_flatten_intervention_outcomes`](research/D6_flatten_intervention_outcomes.md), [`D6_forward_shadow_validation_design`](research/D6_forward_shadow_validation_design.md), [`D6_gap_cluster_volatility_study`](research/D6_gap_cluster_volatility_study.md), [`D6_gap_mitigation_frontier_study`](research/D6_gap_mitigation_frontier_study.md), [`D6_input_provenance_audit`](research/D6_input_provenance_audit.md), [`D6_local_volatility_threshold_robustness`](research/D6_local_volatility_threshold_robustness.md), [`D6_mitigation_benefit_concentration`](research/D6_mitigation_benefit_concentration.md), [`D6_mitigation_path_decomposition`](research/D6_mitigation_path_decomposition.md), [`D6_mitigation_uncertainty_cost_study`](research/D6_mitigation_uncertainty_cost_study.md), [`D6_one_minute_entry_resolution_study`](research/D6_one_minute_entry_resolution_study.md), [`D6_overnight_gap_risk_study`](research/D6_overnight_gap_risk_study.md), [`D6_pinned_calendar_misfire_materiality`](research/D6_pinned_calendar_misfire_materiality.md), [`D6_session_open_source_audit`](research/D6_session_open_source_audit.md), [`D6_simple_risk_classifier_benchmarks`](research/D6_simple_risk_classifier_benchmarks.md), [`D6_volatility_decision_time_audit`](research/D6_volatility_decision_time_audit.md), [`D6_volatility_distribution_audit`](research/D6_volatility_distribution_audit.md), [`D6_volatility_gap_severity_calibration`](research/D6_volatility_gap_severity_calibration.md), [`D6_volatility_lookback_oos_study`](research/D6_volatility_lookback_oos_study.md), [`D6_volatility_regime_stability`](research/D6_volatility_regime_stability.md).

---

## Appendix B: every other writeup

The 127 writeups under `docs/research/` that have neither an inline Reproduce line nor an entry above,
grouped by what they are. Each row gives the writeup's own status, the tool behind its figures,
what that tool needs (the input labels at the top of this page), what its command did offline
from a fresh clone on 2026-11-28 (`unshare -n`, an empty private `/tmp`, two minutes), and what
a reader must know before running it. "—" means there is nothing to run.

**How the rows were made.** One agent per batch of about sixteen read each writeup and its tool's
data-loading code and ran the command in its own clone; a second, told to overturn the row,
re-ran it. The second corrected 35 of 127. Twenty rows whose tools changed later that night (the
second-tier fix in [REPRO-00](research/REPRO00_market_data_reproducibility.md)) were re-run at the
new HEAD, and eighteen execution-risk audit rows were relabelled after a third review (below). **Totals:**
inputs committed 63, private snapshot 21, not obtainable 9, public network 8, nothing to run 26.
Offline, 62 commands or audits run, 35 stop at an input check with the reason, one
(`screener_lab refresh`) exits 0 having screened nothing, and two are servers that were not
started. **The nineteen `D6_*` audit rows:** eighteen are labelled by what reproduces their
figures, since each audit reads committed source and the `data/live_runs` archive and runs
offline (sixteen through `--audits`, two by a direct call, because `--audits` calls only
functions whose names end in `_audit` and that take no arguments), while the writeup's own `--selfcheck` command stops at its
input check because it also needs four never-committed CSVs; the nineteenth,
`D6_software_risk_fallback_freshness_audit`, needs bytes no clone holds. **Figures:** for each run
that prints a figure its writeup records, the classifier compared one: 36 match and 8 do not (`F185_narrative_traversal_rederived`, `F186_staleness_detector_revalidated`, `F241_opposing_exit_gap_accounting`, `LIVE_backtest_parity_census`, `PT01_substrate_readiness`, `SCREENER_value_growth_sentiment`, `UI_surface_unification`, `WEB_HYGIENE_QUESTION`). The
Notes record further figures that have moved since (at least eleven more rows), so read them
before relying on a writeup's numbers. `tests/test_tutorials.py` fails if a writeup under
`docs/research/` appears nowhere on this page.

### Study results (43)

| Writeup | Its status | Tool | Inputs | Offline, 2026-11-28 | Note |
|---|---|---|---|---|---|
| [`ATM_FINANCING_PRESSURE_DEEP_DIVE_2026`](research/ATM_FINANCING_PRESSURE_DEEP_DIVE_2026.md) | corrected descriptive evidence plus point-in-time model specification; no edge claim | `tools/atm_424b5_lab.py` | Public network: Yahoo (yfinance adjusted closes). Discovery frame docs/research/data/atm_424b5_discovery.json is committed; the pinned price panel sha 647b13d3 is stored nowhere | exits 2 | Until 2026-11-28 it exited 0 offline with priced_episodes 0, written over the committed artifact by default; it now refuses an empty price panel before writing. A refetch cannot reproduce panel hash 647b13d3 (writeup: 76 priced episodes). |
| [`BDC_PREPERIOD_TEST`](research/BDC_PREPERIOD_TEST.md) | Result: NOT RUN. Extractor failed pre-2022 cross-check (gate 2, 96.9% vs 98%) | `src/research/bdc_text_nav.py` | — | — | The committed gates JSON agrees with the writeup (gate2 403/416=0.96875; gate1_B 813/819, 47 filers). Re-deriving it needs a new driver and a fresh SEC crawl. tests/test_bdc_text_nav.py checks only the extractor, on fixtures. |
| [`BETA_TIMING_CONTROL_PROTOCOL`](research/BETA_TIMING_CONTROL_PROTOCOL.md) | H404702 INCONCLUSIVE (procedural), CEFS SURVIVES, MDCEX BETA EXPOSURE (2026-10-09) | `tools/beta_timing_control.py` | Private snapshot: DS-18cef162 + CEFNAV-fd7099e2, DS-c6ac870a, DS-6edd69e3, DS-6e2f0f62, DS-84167824 (all absent); CEFETF-0bea95e6 committed | exits 2 naming the inputs | Names DS-18cef162 and the restore command. Needs a clean tree; a replay records counted trials; the default --json overwrites the committed beta_timing_control.json, so pass a scratch path. |
| [`BIOCAT_DISCLOSURE_ORDER_PILOT_2026`](research/BIOCAT_DISCLOSURE_ORDER_PILOT_2026.md) | Continue disclosure-order research; no reaction model until purity, label scope, clocks explicit | — | — | — | Selected, non-random five-event pilot. Daily OHLC was pulled by hand from Yahoo via yfinance 1.2.0. The committed JSON is the only record, so its figures can be read but not regenerated. |
| [`BIOCAT_FDA_COMPLIANCE_HAZARD_2026`](research/BIOCAT_FDA_COMPLIANCE_HAZARD_2026.md) | Continue as sponsor-compliance node; registry posting is not the response clock | — | — | — | The offline guard tests/test_biocat_fda_compliance_lab.py passes (6 tests) on the committed aggregates; it checks them but does not recompute them. Regenerating needs fda.gov and clinicaltrials.gov, which have changed since the 2026-08-03 capture. |
| [`BOND_AUCTION_NEOCLOUD_2026`](research/BOND_AUCTION_NEOCLOUD_2026.md) | Useful macro-feature lead; no tradable neocloud signal | — | — | — | Raw quotes withheld for redistribution rights. Yahoo hourly bars reach back only about 730 days, so the 2025-04 start of the sample will soon be impossible to re-fetch. tests/test_bond_auction_neocloud_artifact.py checks only the committed artifact. |
| [`BUYBACK_PRODUCT_PROTOCOL`](research/BUYBACK_PRODUCT_PROTOCOL.md) | Result: CONTRADICTS (2026-10-07); PKW active Sharpe -0.04 vs SPY | `tools/domain_search.py` | Private snapshot: DS-7b7b5eba (SPY, IJH, PKW; Yahoo) absent from local_research_data/ | exits 2 naming the inputs | 'no DS data set 7b7b5ebaf7ef ... restore the store with tools/data_inventory.py import'. Same exit with --report-only. A run with data records counted trials in the ledger. |
| [`CA_ANNOUNCE_cohort_evaluation`](research/CA_ANNOUNCE_cohort_evaluation.md) | evaluation architecture built and tested; small real cohort frozen; market-implied branch illustrative | `tools/ca_announce_cohort_lab.py` | Committed: docs/research/data/ca_announce_cohort_2023.json (11 deals; its market-implied inputs are committed illustrative proxy prices) | runs; prints market_implied multiclass_brier 0.3076 | Base rate 0.419, deal-age 0.428 and logistic 0.517 match the table. selfcheck passes, summary prints 10/1 (and 7/4 at 2024-03-31), and all 48 unit tests pass offline. build writes /tmp/monad-ca-announce-evaluation.json by default. |
| [`CA_CLOCK100B_action_chain_join`](research/CA_CLOCK100B_action_chain_join.md) | deterministic candidate and content-evidence join; manual outcome labels remain incomplete | `tools/sec_action_chain_join_lab.py` | Public network: SEC EDGAR: six quarterly master.gz indexes downloaded by hand to /tmp (the tool does not fetch them); harvest fetches submissions from www.sec.gov | exit 1 at its input check | Message: 'error: [Errno 2] No such file or directory: /tmp/sec-master-2022-q4.gz'. Harvest fails with 'Network is unreachable'. SEC may revise the indexes, so their recorded hashes may not match. `summary` on the committed manifest prints 259 candidates, matching. |
| [`CEF_ETF_TILT_PROTOCOL`](research/CEF_ETF_TILT_PROTOCOL.md) | INCONCLUSIVE: the discount does close, but the profit is beta timing | `tools/cef_etf_report.py` | Private snapshot: DS-c6ac870a and CEFNAV-fd7099e2 absent from local_research_data/; matched-fund inputs CEFETF-0bea95e6 are committed | exits 2 naming the inputs | Names CEFNAV-fd7099e2. The counted searches behind the verdict run through tools/domain_search.py cef_etf_tilt/_lag/_staged; report records counted diagnostic runs; build needs SEC_USER_AGENT plus Yahoo and SEC access. |
| [`COLUMN_reachability_census`](research/COLUMN_reachability_census.md) | Measured, re-runnable, guarded: 13 of 28 feature columns never read | `tools/column_reachability.py` | Committed: repository source (AST of src/signals, src/strategy and readers) | runs; prints read 15, write_only 13, external 5 | Checkout stayed clean. The guard is tests/test_column_reachability.py; the frozen output is docs/research/data/column_reachability.json. |
| [`COMMODITY_LINKAGE_CONFIRMATION`](research/COMMODITY_LINKAGE_CONFIRMATION.md) | ratio_tilt uninformative (+0.27, SPA 0.131); commodity_trend contradicts (vol-matched -0.36) | `tools/domain_search.py` | Private snapshot: DS-6f18a1b7 (SPY, GDX, GLD, XLE; Yahoo) and FUT-ff5e7e3d (CL=F Yahoo futures), both absent from local_research_data/ | exits 2 naming the inputs | Both domains exit 2 with 'no DS data set 6f18a1b701ff ...'. The discovery atlas it cites (commodity_atlas_discovery.json) is committed. A run with data records counted trials. |
| [`CONFIG_reachability_census`](research/CONFIG_reachability_census.md) | Measured, re-runnable, guarded: 29 of 203 constants unread by shipping code | `tools/config_reachability.py` | Committed: repository source (config.py, config_modules/, all first-party modules) | runs; prints DEAD to src 29 (14%) of 203; 8 tests-only, 21 unreferenced | The literal-name count of 108 also matches. The guard is tests/test_config_reachability.py. |
| [`CONVEXITY_CONTROL_PROTOCOL`](research/CONVEXITY_CONTROL_PROTOCOL.md) | FROZEN; result: calibration partly passes, H404702 INCONCLUSIVE, products NOT RUN | `tools/convexity_control.py` | Private snapshot: the H404702 replay reads DS-18cef162 and CEFNAV-fd7099e2. The same run's F366204-tilt replay also reads DS-c6ac870a, plus the committed CEFETF-0bea95e6, which itself loads CEFNAV-fd7099e2. All are private, in local_research_data/ (manifests committed, data absent). The calibrate step is synthetic and committed. | exits 2 naming the inputs | Names DS-18cef162. The synthetic calibrate step timed out (120 s) on 4 cores. The committed convexity_calibration.json and convexity_control.json match their pinned shas, 010b14cf and 86cd3468. The run requires a clean tree. |
| [`CREDIT_SLEEVE_MIX_PROTOCOL`](research/CREDIT_SLEEVE_MIX_PROTOCOL.md) | FROZEN 2026-10-09; Result: NO CREDIT at every carve | `tools/credit_sleeve_mix.py` | Private snapshot: DS-32c992fb (cash, SPY/IEF factors), DS-c6ac870a (private HYG crisis proxy); recorded trial-ledger series are committed | exits 2 naming the inputs | Names DS-32c992fb. The committed trial returns load before it stops. The default --json overwrites the committed credit_sleeve_mix.json, so pass a scratch path. |
| [`DI01_ATM_424B5_pilot`](research/DI01_ATM_424B5_pilot.md) | discovery + descriptive SPY-relative pilot; not a tradable edge; price pilot invalidated | `tools/atm_424b5_lab.py` | Not obtainable: EFTS response /private/tmp/monad-atm-pilot/search-424b5-atm-2024q1.json (sha 5cbec46b) and the Yahoo chart bundle from the original run; never committed or inventoried | exits 2 naming the inputs | Names the never-committed EDGAR response and price bundle under /private/tmp; the spec pins response_sha256, so a fresh EFTS query would fail the check. The committed atm_424b5_discovery.json is the record; the writeup withdraws its price figures. |
| [`E18_breakout_signal_is_orphaned`](research/E18_breakout_signal_is_orphaned.md) | E18's figures not recoverable here; breakout signal built, disabled and disconnected | `tests/test_e18_breakout_orphaned.py` | Committed: seeded synthetic panels via tools/entry_gate_probe.py; engine source | runs; prints 12 passed | Recomputed on the seed-26 panel: 40 breakout firings, 30 entries with the flag off and on, entry hash identical. The original 49.4%/39.6% and 83 to 141 figures stay unrecoverable (no BTC panel committed). |
| [`EARNINGS_PREMIUM_PROTOCOL`](research/EARNINGS_PREMIUM_PROTOCOL.md) | Result: CONTRADICTS (2026-10-07); both points active Sharpe <= 0 after costs | `tools/domain_search.py` | Private snapshot: DS-0205b226 prices (manifest committed, observations private); EARNDATES-adfd2075 committed | exits 2 naming the inputs | Prints 'no DS data set 0205b226a4ab ... restore the store with tools/data_inventory.py import'. Without --report-only the tool records new counted trials in the ledger. |
| [`F241_opposing_exit_gap_accounting`](research/F241_opposing_exit_gap_accounting.md) | One gap priced two ways: stop_hit -1.00% vs opposing_signal -60.00% | `tests/test_f241_opposing_exit_gap_accounting.py` | Committed: hand-built frames inside the test | runs; prints 9 passed | Superseded by F404720 (engine v3). The guard now pins gap_stop -60.00% with the flag off, so the writeup's -1.00% headline no longer reproduces. The writeup now ends with a dated supersession note (added 2026-11-28); its original text is unchanged. |
| [`F244_rsi_period_not_used_by_signal`](research/F244_rsi_period_not_used_by_signal.md) | diagnosed, not fixed — src/signals/** is fenced and a fix moves every hourly number | `tools/shadow_replay.py` | Committed: data/live_runs/archive_2026-06-18_pre_clean_run/signal_history.jsonl (322 bars), config.py | runs; prints 81.4 rsi<os % at oversold 80 | The CLI prints only the upper bound, 81.4. Lower bound 39.4 exists only through entry_bounds() and matches when called. The writeup names a guard test, tests/test_f245_rsi_period_not_used_by_signal.py, that does not exist; the actual tests/test_f244_... gives 12 passed offline. |
| [`F25TIME_form25_timing`](research/F25TIME_form25_timing.md) | Form 25 acceptance time is set by the filing exchange; descriptive only | `tools/form25_timing_lab.py` | Committed: docs/research/data/ca_clock100_form25_2023.json | runs; prints ALL Nasdaq 28/46 vs rest 3/54, p_exact 1.09e-09 | The 'frame' subcommand also reproduces offline: 99 unique issuers, P(>=obs)=0.0762, 0.69 pp weight shift. Stdlib-only; it writes nothing. |
| [`F261_f195_evidence`](research/F261_f195_evidence.md) | F195 thresholds inverted on all six hourly modes; RSI filter inverted, not inert (estimate) | `tests/test_f261_f195_evidence.py` | Committed: config.py; data/live_runs/archive_2026-06-18_pre_clean_run/signal_history.jsonl | runs | 8 passed. Test asserts thresholds (>=0.97), not exact; helper on the test's setup gives 302 of 308 (98.1%) as recorded. Claim 2 exact figure needs the uncommitted full-session OHLCV /tmp cache (writeup says so). |
| [`F262_f204_evidence`](research/F262_f204_evidence.md) | F204's evidence regenerated: eight figures exact, 2.82 RSI shift an upper-tail draw | `tests/test_f262_f204_evidence.py` | Committed: synthetic panels generated in the test; src/data/fetcher.validate_ohlc | runs | 10 passed. Helper on the test's setup: median shift 1.22, max 3.57, 1 of 40 panels above 2.82, matching the writeup. Test tolerance on median is +/-0.35. |
| [`F263_f203_evidence`](research/F263_f203_evidence.md) | F203 reproduced; provenance-correct partition 76.9% so the gate says FAIL | `tests/test_f263_f203_evidence.py` | Committed: data/live_runs/archive_2026-06-18_pre_clean_run/trades.jsonl; ops/analyze_run.py; tools/ctx.py | runs | 9 passed. Direct count of trades.jsonl: 65 rows, bracket_exit 41 + time_exit 9 = 50/65 = 76.9%; 41+6 stop_hit = 47 (72.3%), as recorded. One paper_reset row is in the 65. |
| [`F26_entry_gate_wiring`](research/F26_entry_gate_wiring.md) | code measurement, reproducible offline. No market data, no return claim. | `tools/entry_gate_probe.py` | Committed: seeded synthetic panels plus engine source (src/strategy/engine.py, runner.py) | runs; prints drift_up hourly 181 vs 898 (20.2% kept) | All counts match, but the output differs from the frozen f26_entry_gate_probe.json. Line numbers moved by one, and runner.py now passes use_regime_filter (line 179, ENGINE_VERSION 2), so §2's 'runner never overrides it' is stale. Doc's command writes over the frozen JSON. |
| [`F7_band_geometry_and_search`](research/F7_band_geometry_and_search.md) | Measured, re-runnable, guarded; F7's seven empirical figures not recoverable | `tools/band_geometry.py` | Committed: config.ASSETS and sweep.py source | runs; prints GDXU_HOURLY R:R 6.09, 5 of 10 modes at 2.0:1, stops span 12.5x | The F7 intraday figures (94-100%, -0.97, +0.72) need E6's uncommitted morning-only cache and are unrecoverable. The guard is tests/test_f7_band_geometry.py. |
| [`FALLEN_ANGEL_PROTOCOL`](research/FALLEN_ANGEL_PROTOCOL.md) | CORROBORATES under the pre-stated criterion (2026-10-07); sleeve choice, not an admitted edge | `tools/domain_search.py` | Private snapshot: DS-62945d51 (SPY/HYG/IEF/ANGL); robustness grid uses DS-1fc68b55 (adds FALN). Only manifests committed. | exits 2 naming the inputs | Message: 'no DS data set 62945d51aa87 ... restore the store with tools/data_inventory.py import'. Robustness run needs --snapshot 1fc68b55... --grid robustness. Without --report-only it appends counted trials to the ledger. IEF/SPY regression diagnostics have no committed tool. |
| [`H404702_CAPACITY`](research/H404702_CAPACITY.md) | Capacity record: gentle to about $25M, exit liquidity binds first; not a crash premium | `tools/cef_capacity.py` | Private snapshot: DS-18cef162 + CEFNAV-fd7099e2 (H404702 prereg data), absent; plus Yahoo share volume fetched live through yfinance | exits 2 naming the inputs | Names DS-18cef162. Even with the store restored, ADV is a live Yahoo fetch, so the figures can drift. No command is given for the stress table. |
| [`H404702_PREPERIOD_TEST`](research/H404702_PREPERIOD_TEST.md) | UNINFORMATIVE: active Sharpe +0.39, t 0.97, below the 1.0 corroboration bar | `tools/domain_search.py` | Private snapshot: DS-bae9cfd9 (prices) and CEFNAV-fd7099e2 (NAV panel); manifests committed, observations private | exits 2 naming the inputs | Writeup gives no command; producer and context taken from trial TR-20261006T050007Z-d3deb28b (grid preperiod). Without --report-only it records counted trials and needs --acknowledge-live. Message: 'no DS data set bae9cfd95610'. |
| [`INDEX_DELETION_PROTOCOL`](research/INDEX_DELETION_PROTOCOL.md) | UNINFORMATIVE (2026-10-07). No usable rebound | `tools/domain_search.py` | Private snapshot: DS-9731bf32 (IJH plus 67 event tickers) is private; event panel IDXDEL-079e59a6 is committed. | exits 2 naming the inputs | Fails at the DS load ('no DS data set 9731bf328268'), before it reads the committed IDXDEL panel. Without --report-only it appends counted trials. |
| [`LEVERED_TREND_PROTOCOL`](research/LEVERED_TREND_PROTOCOL.md) | UNINFORMATIVE, null in substance; the decay mechanism is real (2026-10-08) | `tools/domain_search.py` | Private snapshot: DS-9aeb5e6d (SPY, SSO); only the manifest is committed. | exits 2 naming the inputs | The decay increment g = +2.76%/yr, CI [+1.25, +4.77] is computed by the committed src/research/levered_classes.py decay_interaction, which no CLI calls. Fed the committed ledger series (TR-20261008T152830Z-b81f40c2 #0/#2/#3 and benchmark TR-20261008T152822Z-80310298#0, via trials.load_returns), it reproduces offline exactly. Without --report-only, domain_search appends counted trials. |
| [`LIVE_backtest_parity_census`](research/LIVE_backtest_parity_census.md) | measured, re-runnable, guarded; RECONCILED 2026-09-22 (ENGINE_VERSION 2) | `tools/live_backtest_parity.py` | Committed: repo source (runner.py, engine.py; live/*.py parsed by AST, not imported) and seeded synthetic panels | runs; prints 9 agree · 2 coincident · 2 dormant · 2 divergent | Output equals the frozen live_backtest_parity.json. It matches neither the body's tally (0/2/2/3) nor the banner's (3/2/2/0): the census now has 17 dimensions. It does not execute live/ code or contact a broker. |
| [`MERGER_ARB_PRODUCT_PROTOCOL`](research/MERGER_ARB_PRODUCT_PROTOCOL.md) | UNINFORMATIVE, null in substance (2026-10-07) | `tools/domain_search.py` | Private snapshot: DS-fd08de9e (SPY, IEF, SHY, MNA); only the manifest is committed. | exits 2 naming the inputs | The declared diagnostics (SPY correlation, the COVID and 2022 drawdowns, the SHY comparison) have no named tool. domain_search prints the table's per-point statistics (excess Sharpe, CAGR, max DD, cost, active and vol-matched Sharpe, eras) plus look-ahead, SPA and DSR, but none of these diagnostics. |
| [`METAL_TRUST_DISCOUNT_PROTOCOL`](research/METAL_TRUST_DISCOUNT_PROTOCOL.md) | CORROBORATES (2026-10-08); not admissible under gate rules v2 | `tools/domain_search.py` | Private snapshot: DS-6edd69e3 prices and CEFNAV-fd7099e2 NAV panel (CEFConnect), both private; only manifests committed | exits 2 naming the inputs | tools/metal_trust_report.py produces the legs, episodes, leave-one-pair-out and 2x-cost figures. Offline it exits 1 with a SnapshotError traceback (no exit-2 wrapper). With the data restored, it reuses the counted 2x-cost runs already in the committed ledger (TR-20261008T185936Z-eb8af984, TR-20261008T185937Z-6adb2bed). It records a new counted run only if none matches the data, window and multiple. |
| [`MICROCAP_PRODUCT_PROTOCOL`](research/MICROCAP_PRODUCT_PROTOCOL.md) | CONTRADICTS (2026-10-07) | `tools/domain_search.py` | Private snapshot: DS-0853b44e (SPY, IWM, IWC); only the manifest is committed. | exits 2 naming the inputs | Message: 'no DS data set 0853b44e9b51 ... its observations are private'. Without --report-only it appends counted trials. |
| [`MINER_TILT_PREPERIOD`](research/MINER_TILT_PREPERIOD.md) | Result: NOT RUN (2026-10-09). No return was computed | `src/research/miner_preperiod.py` | — | — | The committed DS-89c27562 manifest confirms segment A: 3800 sessions, 113 explained carries, 0 unexplained. tools/miner_preperiod_report.py (needs both snapshots plus the World Bank xlsx) never ran. The protocol forbids scoring segment A alone. |
| [`MINER_TILT_REPLICATION`](research/MINER_TILT_REPLICATION.md) | UNINFORMATIVE, same sign again; trigger does not fire — a lead, not an edge | `tools/miner_tilt_replication.py` | Private snapshot: DS-33bafcfd (SIL/SLV/GDXJ/GLD/IWM/SPY replication), DS-6f18a1b7 (GDX/GLD seen pair); restore via tools/data_inventory.py import | exits 2 naming the inputs | The writeup gives no command. I rebuilt the arguments from the tool docstring, COMMODITY_LINKAGE_CONFIRMATION.md (GDX snapshot) and the writeup (SPA p). It fails at DS-6f18a1b7, and DS-33bafcfd is also absent. tools/snapshot_tr_check.py is the pre-run cross-check. |
| [`MREIT_DISCOUNT_TEST`](research/MREIT_DISCOUNT_TEST.md) | Result: NOT RUN. Book-value derivation failed its hand audit (10 of 30) | `src/research/mreit_data.py` | — | — | The committed audit table has 10 MISS rows, as recorded. AGNC 2018-09-30 derived 20.1486 matches the committed MREITBV panel. No mREIT price was ever loaded. |
| [`PN00_daily_cross_asset_lead_lag`](research/PN00_daily_cross_asset_lead_lag.md) | completed exploratory frontier pilot; negative result: PN-00 fails | — | Not obtainable: analysis harness (sha 52a301ce) and raw 4,919-row Yahoo panel (21a95207) never committed | — | Only the compact result docs/research/data/pn00_daily_lead_lag_summary_2026.json is committed; it records harness sha and raw_vendor_panel_committed false. Data was Yahoo (public), but the code is not in git history. |
| [`RISKY_PICKS_PROTOCOL`](research/RISKY_PICKS_PROTOCOL.md) | Frozen 2026-10-08; PDP momentum contradicts, recent lottery corroborates (style-dependent), rest uninformative | `tools/domain_search.py` | Private snapshot: DS-27a25f68 (12 ETFs 2006-2026, yfinance prices + FRED DTB3); manifest committed, observations private in local_research_data/. | exits 2 naming the inputs | Prints 'no DS data set 27a25f68f7bb ... restore the store with tools/data_inventory.py import'. One run per domain (five). Ledger runs and return bundles are committed. tools/snapshot_tr_check.py offline: traceback: SnapshotError. |
| [`SLEEVE_BREAK_EVEN_PROTOCOL`](research/SLEEVE_BREAK_EVEN_PROTOCOL.md) | FROZEN 2026-10-09; result: CEF sleeves would lift Sharpe and deepen drawdowns | `tools/sleeve_break_even.py` | Private snapshot: DS-32c992fb (DTB3 cash); the three trial return series load from committed ledger artifacts | exits 2 naming the inputs | Names DS-32c992fb (the cash leg). The default --json overwrites the committed sleeve_break_even.json, so pass a scratch path. |
| [`SPINOFF_PRODUCT_PROTOCOL`](research/SPINOFF_PRODUCT_PROTOCOL.md) | UNINFORMATIVE, null in substance (2026-10-07) | `tools/domain_search.py` | Private snapshot: DS-f247566b (SPY, IJH, IWM, CSD); only the manifest is committed. | exits 2 naming the inputs | The IWM/SPY diagnostic active Sharpes have no separate tool. Without --report-only it appends counted trials. |
| [`SPINOFF_PROTOCOL`](research/SPINOFF_PROTOCOL.md) | Corroborates (2026-10-07); H404703 REJECT-bound under gate v2; superseded (reversed) by F404733 | `tools/domain_search.py` | Private snapshot: DS-d038fe35 (IWM + 125 spin-offs, Yahoo) absent from local_research_data/; events panel SPINEVENTS-fce8d5c3 is committed | exits 2 naming the inputs | 'no DS data set d038fe353cf6 ... restore the store with tools/data_inventory.py import'. Same exit with --report-only. tools/admit.py H404703 --dry-run exits 1: BLOCKED, development cannot load the frozen data. A run with data records counted trials. |

### Data contracts and source audits (31)

| Writeup | Its status | Tool | Inputs | Offline, 2026-11-28 | Note |
|---|---|---|---|---|---|
| [`BIOCAT_SOURCE_CONTRACT_2026`](research/BIOCAT_SOURCE_CONTRACT_2026.md) | Proceed with versioned discovery pipeline; do not train a return model yet | — | — | — | The 'reproducible cohort' is a ClinicalTrials.gov API v2 query (first 25 in default order) plus the undocumented /api/int history surface. The registry is mutable, so a rerun need not return the same 25. |
| [`CA_ANNOUNCE_POP_discovery`](research/CA_ANNOUNCE_POP_discovery.md) | frozen SEC full-text search discovery frame; no deal outcomes or censor labels assigned | `tools/sec_announce_population_lab.py` | Not obtainable: /private/tmp/monad-merger-announcement-search-2023-01.json, a sha-checked (714ce403…) efts.sec.gov response from the original Mac run; never committed | exits 2 naming the inputs | No tool fetches the response. A fresh efts.sec.gov query would have to hash-match exactly to be accepted, which is unlikely. `summary` on the committed artifact prints 106/93/47/6, matching the writeup. |
| [`CA_CLOCK100_form25_population`](research/CA_CLOCK100_form25_population.md) | descriptive population infrastructure; no return join and no alpha claim | `tools/sec_form25_population_lab.py` | Public network: SEC EDGAR: 2023 master.gz indexes downloaded by hand to /tmp; build fetches the Form 25 submissions from www.sec.gov | exit 1 at its input check | Message: 'error: [Errno 2] No such file or directory: /tmp/sec-master-2023-q1.gz'. `summary` and `build-db` run offline on the committed fixture. Summary prints census_rows 1141, matching the writeup's 1,141. The recorded index hashes may not match if SEC revised the indexes. |
| [`D6_bracket_fill_identity_retention_audit`](research/D6_bracket_fill_identity_retention_audit.md) | read-only evidence audit; no protected-path change authorized | `tools/overnight_gap_risk_study.py` | Committed: live/broker.py, live/state.py, tests/test_broker.py, sanitized archive data/live_runs/archive_2026-06-18_pre_clean_run/ | the audit runs (--audits: ok); the run exits 1 overall because the unrelated _durable_ordering_audit lacks its CSV | There is no Reproduce section; the writeup names only the function. --audits exits 1 overall because an unrelated audit, _durable_ordering_audit, is missing a file. The function's output reproduces +59.761/−39.841 bp and prior-date rows 17, 21, 34 and 45. |
| [`D6_broker_account_scope_audit`](research/D6_broker_account_scope_audit.md) | reproducible conditional safety audit; Gateway account structure unknown; no change authorized | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | The documented command's preflight demands 4 CSVs that were never committed (entry_bar 5m/1m, TQQQ/QQQ actions). The audit itself runs offline via --audits ('ok') and reproduces the 10× quantity and long-100 vs short-40 counterexamples. |
| [`D6_broker_connection_exception_fallback_audit`](research/D6_broker_connection_exception_fallback_audit.md) | observed cycle aborts plus exception contract; call site and economic effect unidentified | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | The preflight demands 4 never-committed CSVs. Via --audits the audit runs offline ('ok') and reproduces 46 events, 24 slots, 33 open-position events, 3 lifecycles and the 12.247–12.628 s offset. |
| [`D6_broker_quote_field_precedence_audit`](research/D6_broker_quote_field_precedence_audit.md) | source/dependency audit, deterministic counterexamples, pinned descriptive stress test; no change authorized | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | a direct call of the function runs (--audits skips it); the documented --selfcheck exits 1 at its input check | --audits skips this audit because it needs a five_min argument. Calling broker_quote_field_precedence_audit(None) uses the durable fallback and reproduces 871.934605 bp and 964/3,000. The writeup's derivative path leaves out docs/research/. |
| [`D6_concurrent_close_idempotency_audit`](research/D6_concurrent_close_idempotency_audit.md) | read-only source/archive audit plus isolated temporary-SQLite experiment | `tools/overnight_gap_risk_study.py` | Committed: live/state.py, live/trader.py, tests/test_state.py, tests/test_trader_flow.py, sanitized archive data/live_runs/archive_2026-06-18_pre_clean_run/ | the audit runs (--audits: ok); the run exits 1 overall because the unrelated _durable_ordering_audit lacks its CSV | There is no Reproduce section. The temp SQLite file is written under /tmp only, and the checkout stays clean. The function reproduces 2 trade rows and the +1.360114 pp endpoint difference. The overall exit 1 comes from the unrelated _durable_ordering_audit. |
| [`D6_cross_generation_close_reentry_audit`](research/D6_cross_generation_close_reentry_audit.md) | reproducible reachability proof; no live/config/order-path change authorized | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | The writeup says 'reproducible', but its command dies at preflight on 4 never-committed CSVs. --audits runs it offline ('ok') and reproduces −49.50% vs +1.00% and 0/14 success events carrying IDs. |
| [`D6_duplicate_bar_fallback_trigger_divergence`](research/D6_duplicate_bar_fallback_trigger_divergence.md) | observed archived divergence plus decision counterfactual; zero realized last_close triggers | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | The preflight demands 4 never-committed CSVs. --audits runs it offline ('ok') and reproduces 10/167 divergent slots, 5 stop and 5 take-profit forks, 9 trades and 0 last_close triggers. |
| [`D6_duplicate_writer_hold_counter_materiality`](research/D6_duplicate_writer_hold_counter_materiality.md) | observed sanitized-archive state-mutation audit; causal PnL counterfactual unidentified | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | a direct call of the function runs (--audits skips it); the documented --selfcheck exits 1 at its input check | The preflight demands 4 never-committed CSVs, and --audits skips this function (its name lacks '_audit'). Calling duplicate_writer_hold_counter_materiality() directly reproduces 9 time exits, 8/9 compressed, 7/9 strict doubles and a median of 5 slots. |
| [`D6_entry_acknowledgement_basis_audit`](research/D6_entry_acknowledgement_basis_audit.md) | read-only evidence-semantics audit; no live/config/order-path change authorized | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | The preflight demands 4 never-committed CSVs. --audits runs it offline ('ok') and reproduces 47 rows, +0.204664% and a break-even of +0.435020 bp. As the writeup says, Study 10's input pi_export_2026-06-26/trades.jsonl is absent. |
| [`D6_entry_snapshot_latency_audit`](research/D6_entry_snapshot_latency_audit.md) | observed runtime timing plus byte-matched source audit; causal latency unidentified | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | --audits runs it offline and reproduces 72 entries, a median of 20.292 s and 22/72 at 30 s or more. It now reports byte_match_archive false: live/trader.py hashes 8cca7659, not 59dfd804, so the writeup's 'byte-identical' claim fails at HEAD. |
| [`D6_force_close_completion_vwap_audit`](research/D6_force_close_completion_vwap_audit.md) | reproducible reachability + observed uncertainty-boundary audit; no live/config/order-path change authorized | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | Says 'reproducible', but the documented command fails. force_close_completion_and_vwap_audit() reads only committed live/ and tests/ source (test_broker.py, test_trader_flow.py) plus the data/live_runs archive. Called directly offline, it reproduces 4/9 fill-unavailable time exits and −39.841 bp. |
| [`D6_market_data_provenance_label_audit`](research/D6_market_data_provenance_label_audit.md) | deterministic interface/source proof; historical incident frequency unidentified; no change authorized | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | market_data_provenance_label_audit() reads only committed source plus the archive. A direct offline call (it also passes under --audits) reproduces 1 exported snapshot row with mark_source=live and 0 source-quote timestamps. |
| [`D6_partial_fill_force_close_quantity_audit`](research/D6_partial_fill_force_close_quantity_audit.md) | reproducible reachability audit; no live/config/order-path change authorized | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | Says 'reproducible', but the documented command fails. partial_fill_force_close_quantity_audit() reads only committed source plus the archive. A direct offline call reproduces 72 entries, qty 109–269, and half-fill opposite exposure of 55–135 (median 84). |
| [`D6_quote_anchored_bracket_geometry_audit`](research/D6_quote_anchored_bracket_geometry_audit.md) | reproducible execution-bound audit; no live/config/order-path change authorized | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | quote_anchored_bracket_geometry_audit() reads only committed source plus the archive. A direct offline call reproduces +0.497512%/−0.995025%, the 66/72 joined events, −141.121..+382.687 bp, and 10.344–10.383% of equity. |
| [`D6_software_risk_fallback_freshness_audit`](research/D6_software_risk_fallback_freshness_audit.md) | deterministic source audit and archived prior-session-close counterfactual; fallback incidence unidentified | `tools/overnight_gap_risk_study.py` | Not obtainable: sha-pinned /tmp Yahoo hourly TQQQ cache 0290d675 (manifest: raw_bytes_committed false), plus the four never-committed derived CSVs | exit 1 at its input check | Unlike its sibling audits, this function needs the hourly panel and checks it against sha 0290d675. A direct offline call raises AssertionError 'hourly source hash changed', and --audits leaves it out. The 62/160 figure cannot be checked. |
| [`D6_software_risk_trigger_outcome_audit`](research/D6_software_risk_trigger_outcome_audit.md) | observed sanitized trigger/outcome join plus deterministic source audit; quote provenance unidentified | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | software_risk_trigger_outcome_audit() reads only committed source plus the archive. A direct offline call reproduces 6 triggers, 4 unique close joins, margins of 10.60–244.04 bp (median 32.72), and 2 duplicate triggers. |
| [`D6_trader_singleton_launch_safety_audit`](research/D6_trader_singleton_launch_safety_audit.md) | read-only operational-risk audit; no live/config/service change authorized | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | trader_singleton_launch_safety_audit() hashes only committed source: ops/, live/, config_modules/live.py and the root AGENTS.md, README.md and OPERATIONS.md. A direct offline call reproduces 6 launch paths, 2 with the full preflight and 0 with an atomic lock. No trader was started. |
| [`D6_unfilled_parent_phantom_trade_audit`](research/D6_unfilled_parent_phantom_trade_audit.md) | read-only reachability and archive-provenance audit; no live/config/order-path change authorized | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | unfilled_parent_phantom_trade_audit() reads only committed source plus the archive. A direct offline call reproduces 6 inference warnings joined to 5 unique target_hit trade rows, 1 of the warnings a duplicate. |
| [`D6_unresolved_close_back_to_back_reentry_audit`](research/D6_unresolved_close_back_to_back_reentry_audit.md) | reproducible reachability + archive-boundary audit; no live/config/order-path change authorized | `tools/overnight_gap_risk_study.py` | Committed: the audit reads committed source and the data/live_runs archive; the writeup's own --selfcheck command needs four never-committed CSVs | the audit runs (--audits: ok); the documented --selfcheck exits 1 at its input check | The audit reads only committed source plus the archive. A direct offline call reproduces 32 back-to-back entries, 2 of them ~14 s after a fill-unavailable timeout. --audits shows 17/18 ok but exits 1 because _durable_ordering_audit lacks its CSV. |
| [`DATA_REDISTRIBUTION_AUDIT`](research/DATA_REDISTRIBUTION_AUDIT.md) | Decision (2026-10-09): option A, implemented; no restricted vendor observations committed | `tools/data_inventory.py` | Committed: committed manifests under docs/research/data/ and the trial ledger; checks local_research_data/ if present | runs; prints restricted and public: 0 (0.0 MB) | The invariant holds (0 restricted in the public tree). Other counts grew: 31 private sets cited by 219 trials (267 citations; writeup: 24 sets, 197 trials), all absent here. The writeup says the 24 migrated files stay in git history. export_pages and research_ui were not run. |
| [`F176_vol_target_provenance`](research/F176_vol_target_provenance.md) | provenance audit: source facts reproduce; four quoted Sharpe figures not recoverable | `tests/test_f176_vol_target_provenance.py` | Committed: seeded synthetic series plus tools/mr_daily_lab.py, tools/vol_target_study.py, src/strategy/sizing.py source | runs; prints 17 passed | Re-run with the test's helpers: base 0.6551, lab 0.8006, study 0.8087, diff -0.0081, financing 0.8026, all as recorded. The quoted 0.66/0.42/0.56→0.67 need mr_daily_lab and Yahoo. Cite 'line 173' is now line 175. |
| [`F260_recompute_audit`](research/F260_recompute_audit.md) | no Status line; two divergences in momentum.py:38-39, not fixed (fenced) | `tools/recompute_audit.py` | Committed: parses committed src/ and live/ Python source trees only (DEFAULT_PATHS = ("src", "live")) | runs; prints 2 divergent, 5 benign duplicate(s) | Exit code 1 is by design while divergences exist. The output matches: compute_rsi/compute_macd recomputed at momentum.py:38/39, canonical :164/:165. The cited guard tests/test_f246_recompute_audit.py does not exist; the real guard is tests/test_f260_recompute_audit.py. |
| [`F264_bar_continuity`](research/F264_bar_continuity.md) | Detector, not wired in; one intra-session hole found, cause unattributable from the record | `tools/bar_continuity.py` | Committed: data/live_runs/archive_2026-06-18_pre_clean_run/signal_history.jsonl (the committed live archive) | runs; prints 47 session boundaries, 1 intra-session hole | Exits 1 by design whenever a hole is found: '2026-05-07 15:30:00 -> 2026-05-07 17:30:00 (1 bar(s) missing)', which matches the writeup. It imports pandas. Guard: tests/test_f264_bar_continuity.py. |
| [`FD00_sec_filing_delta_lab`](research/FD00_sec_filing_delta_lab.md) | source-contract audit and preregistration; no predictive edge claimed | — | — | — | No collector or runner; says SEC blocked automated bulk/API access. Fixture consumers tests/test_sec_clock_cross_fixture.py and tests/test_edgar_ledger.py pass offline (67 passed). |
| [`FORM4_POP_discovery`](research/FORM4_POP_discovery.md) | frozen EFTS discovery sample; metadata only; no open-market cluster labels | `tools/form4_discovery_lab.py` | Not obtainable: raw EFTS response /private/tmp/monad-form4-pilot/search-day-sliced-2024-06-03_07.json, never committed (doc says so) | exits 2 naming the inputs | The committed form4_population_discovery.json holds the 5,637-hit and 500-fetched figures; they cannot be regenerated without the never-committed EDGAR response. The default --output overwrites that artifact. |
| [`LF01_NT_late_filer_discovery`](research/LF01_NT_late_filer_discovery.md) | discovery frame only; no distress outcomes or forward returns | `tools/nt_late_filer_lab.py` | Not obtainable: raw EFTS search response /private/tmp/monad-nt-pilot/search-nt10k-2023-month-sliced.json (sha ad22bd26); never committed and in no store export | exits 2 naming the inputs | The tool never fetches. A response refetched from efts.sec.gov must hash to ad22bd26, or the tool raises. The derived nt_late_filer_discovery.json (170 submissions) is committed. The writeup says first 50 hits per month, yet March fetched 100. |
| [`MREIT_DISCOUNT_TEST_V2`](research/MREIT_DISCOUNT_TEST_V2.md) | NOT RUN. The blind audit failed (gate 2), 2026-10-06 | `src/research/mreit_stated_bv.py` | — | — | The committed gate2 JSON agrees with the text: 30 rows, 27 compared, 3 off, 3 misses, seed 20261007. gates13 gives a missing rate of 0.2235 (77.7% coverage). The extraction itself cannot be re-run from the repo. |
| [`PT01_substrate_readiness`](research/PT01_substrate_readiness.md) | Gate audit: H44's first gate cannot pass as stated (clock ground superseded 2026-10-29) | `tests/test_h44_pt01_readiness.py` | Committed: docs/research/data/*.json schema keys | runs; prints 18 passed | The headline holds: best is 7/9 (the BIOCAT census); source 12, first-seen 14, tradable 6, labels 8, registry 5 all match. The scored population is now 116 (doc: 56): vintage 113, hashes 84, entity 3, rights 9. The guard passes because its bounds are relative. |

### Reviewed fixtures and seeds (11)

| Writeup | Its status | Tool | Inputs | Offline, 2026-11-28 | Note |
|---|---|---|---|---|---|
| [`ATM_FP01_LEDGER_2026`](research/ATM_FP01_LEDGER_2026.md) | implemented schema seed; not a population, model, or return claim | `tools/atm_424b5_lab.py` | Committed: docs/research/data/atm_fp01_gold_seed.json | runs; prints 3 issuers, 4 programs, 5 assertions, 3 labels | Also 2 quarter-trainable labels, 2 exact and 1 date-only clocks, as recorded. It rewrites docs/research/data/atm_fp01_gold_ledger.json in place, byte-identical, so the checkout stayed clean. The DB path was put in a temp dir; the builder refuses an existing DB. |
| [`BIOCAT_FINANCE_01_2026`](research/BIOCAT_FINANCE_01_2026.md) | three-case reviewed feasibility pilot; not a population, fitted model, or return claim | `tools/atm_424b5_lab.py` | Committed: docs/research/data/biocat_finance_01_gold_seed.json | runs; prints case_count 3, cases_with_positive_runway_gap 0 | Output (via --biocat-finance-output to a temp dir) is byte-identical to the committed biocat_finance_01_gold_pilot.json and restates the AXSM 40.2% utilization falsification. There is no Reproduce block; the command comes from the Tool line. The default output overwrites the committed artifact. |
| [`CA_ANNOUNCE_REVIEW_cohort`](research/CA_ANNOUNCE_REVIEW_cohort.md) | 11 deals with exact announcement clocks; 2 right-censored; raw bytes unvalidated | `tools/sec_announce_review_lab.py` | Committed: docs/research/data/ca_announce_population_discovery.json, docs/research/data/ca_announce_population_review_spec.json | runs; prints deal_count 11 | Prints 8 close, 1 negative termination, 2 censored and 5 open at the early censor, as written. The rebuild equals the committed artifact apart from generated_at. The upstream discovery frame itself cannot be rebuilt (see CA_ANNOUNCE_POP). |
| [`CA_ANNOUNCE_cohort_seed`](research/CA_ANNOUNCE_cohort_seed.md) | reviewed six-deal schema pilot with fixed 2025-01-01 censor; not a population, not a baseline ladder, not an alpha claim | `tools/sec_announce_cohort_lab.py` | Committed: docs/research/data/ca_announce_cohort_spec.json | runs; prints deal_count 6 | Prints 3 close, 1 higher-bid, 2 negative termination and 0 censored, as the writeup records. The rebuild equals the committed ca_announce_cohort_seed.json apart from generated_at. The default --output overwrites the committed fixture, so I used a temporary dir. |
| [`CA_ANNOUNCE_market_implied`](research/CA_ANNOUNCE_market_implied.md) | formula + fixture seed for cash deals only; not calibrated and not a true probability | `tools/deal_market_implied_baseline.py` | Committed: docs/research/data/ca_announce_market_implied_fixture.json | runs; prints snapshot_count 8 | Output matches the committed ca_announce_market_implied_seed.json except generated_at. The default --output rewrites that file with a new timestamp and dirties the checkout, so it was pointed at a temp dir. Unit tests: 8 run, OK (1 skipped). |
| [`CA_CLOCK100C_reviewed_cash_seed`](research/CA_CLOCK100C_reviewed_cash_seed.md) | 12 content-verified fixed-cash outcomes; deliberately not outcome-balanced | `tools/sec_action_chain_join_lab.py` | Committed: docs/research/data/ca_clock100b_evidence_manifest.json, docs/research/data/ca_clock100c_review_spec.json | runs; prints wrote 12 reviewed fixed-cash chains | The rebuild is identical to the committed ca_clock100c_reviewed_seed.json apart from generated_at, with a 6/6 source-order split (11 near-clock, 6/5). The default --output overwrites the committed fixture, so I used a temporary dir. The raw filings behind the human review are not committed. |
| [`CA_FAILFRAME_termination_seed`](research/CA_FAILFRAME_termination_seed.md) | 14 unique, content-reviewed 2023 terminations from one frozen SEC full-text query; candidate-universe and censored controls remain open | `tools/sec_failed_action_lab.py` | Not obtainable: /private/tmp/monad-merger-termination-search.json (EFTS response) and the /private/tmp/monad-sec-failed-actions-2023 raw filings from the original run; no tool fetches them | exits 2 naming the inputs | Names the never-committed EDGAR response and filing cache. `summary` on the committed fixture prints 31 hits, 23 submissions and 14 deals, matching. The fixture can be validated but not rebuilt. |
| [`CA_FUND_reviewed_seed`](research/CA_FUND_reviewed_seed.md) | all five structurally missing CA-CLOCK100B fund chains recovered; payment, successor-price, and failure strata remain open | `tools/sec_fund_exit_lab.py` | Not obtainable: /private/tmp/monad-sec-form25-2023 and /private/tmp/monad-sec-fund-exit-2023, raw SEC submissions from the original run; no tool fetches the fund cache | exits 2 naming the inputs | Names both never-committed sec.gov caches; the files are hash-checked public archives, so downloading them by hand might restore them. `summary` on the committed fixture prints 5 reviewed cases, matching. |
| [`CA_NONCASH_reviewed_seed`](research/CA_NONCASH_reviewed_seed.md) | six manually reviewed non-fixed-cash/right-state chains; the CA-FUND child closes the five missing fund chains; failure strata remain open | `tools/sec_action_chain_join_lab.py` | Committed: docs/research/data/ca_clock100b_evidence_manifest.json, docs/research/data/ca_noncash_review_spec.json | runs; prints wrote 6 reviewed non-cash/diverse chains | The rebuild is identical to the committed ca_noncash_reviewed_seed.json apart from generated_at, with 4 issuer-first and 2 exchange-first, as written. The default --output overwrites the committed fixture, so I used a temporary dir. |
| [`CA_RHETORIC_delta_seed`](research/CA_RHETORIC_delta_seed.md) | frozen phrase-family delta extractor on synthetic chains; embedding branch not run | `tools/sec_rhetoric_delta_lab.py` | Committed: docs/research/data/ca_rhetoric_delta_spec.json (two synthetic chains with inline text; the raw cache is not needed) | runs; prints total_family_state_changes 6 | Prints chain_count 2 and 6 family-state changes, matching. The rebuild equals the committed ca_rhetoric_delta_seed.json apart from generated_at. The default --output overwrites the committed artifact, so I used a temporary dir. |
| [`SOVEREIGN_LEDGER_WATCHLIST_2026`](research/SOVEREIGN_LEDGER_WATCHLIST_2026.md) | Pocket watchlist; not advice; re-score monthly | — | — | — | Seed for tools/sovereign_buckets.py: BOOK1 matches its 13 Book I tickers in order, and there are 20 buckets. tests/test_stock_screener.py cites it. The 127.0.0.1:8765/SOVEREIGN_LEDGER_OPTIONS_MOCK.html link needs a static server (python3 -m http.server 8765 in docs/research, per SOVEREIGN_LEDGER_HANDOFF_2026.md); research_ui 404s on that path and serves the committed mock at /screener/buckets. |

### Protocols frozen before their data (no result yet) (6)

| Writeup | Its status | Tool | Inputs | Offline, 2026-11-28 | Note |
|---|---|---|---|---|---|
| [`COMMODITY_LINKAGE_DISCOVERY`](research/COMMODITY_LINKAGE_DISCOVERY.md) | Frozen and committed before any price for this program was fetched (2026-10-08) | `tools/commodity_atlas.py` | Public network: Yahoo via yfinance (CL=F, BZ=F, NG=F, GC=F, SI=F, HG=F, BTC-USD, about 50 equities and ETFs); FOMC dates committed in src/research/fomc_calendar.py | exits 2 | Until 2026-11-28 an empty download crashed with an IndexError. The default --out overwrites the committed atlas (1,401 cells), so pass a scratch path; the confirmation writeup reports its findings. |
| [`EVENT_INTELLIGENCE_FRONTIER_2026`](research/EVENT_INTELLIGENCE_FRONTIER_2026.md) | Research architecture and preregistration; no return result and no trading mandate | — | — | — | Proposes BIOCAT-01 and GOVCON-01 pilots with kill tests. Its header path 'data/event_intelligence_frontier_2026.json' is relative to docs/research/. |
| [`INSIDER_CLUSTERS_PROTOCOL`](research/INSIDER_CLUSTERS_PROTOCOL.md) | Frozen protocol, committed before any event-stock price; no return examined | `src/research/insider_data.py` | — | — | The result is recorded only in RESEARCH_WEB F404719 (null, +0.45 active Sharpe). Its runner, domain_search.py insider_cluster --report-only, exits 2 offline naming DS-0205b226. The '1,792 issuers' are tickers; there are 1,781 CIKs. |
| [`METAL_TRUST_FORWARD_WATCH`](research/METAL_TRUST_FORWARD_WATCH.md) | FROZEN with the board record (2026-10-09); owner's ruling pending | `tools/forward_watch.py` | Private snapshot: report loads the last session's snapshot DS-6b9a09c2 (log also cites DS-f818af66, CEFNAV-2e74690e); committed spec/log H366201 | exits 2 naming the inputs | Names DS-6b9a09c2. The log has sessions to 2026-10-09 and no window_open line; logging appears stopped. verify gives 0 problems; log and fetch need Yahoo and CEFConnect. |
| [`MINER_TILT_FORWARD_WATCH`](research/MINER_TILT_FORWARD_WATCH.md) | Frozen forward-watch spec (board 2026-10-09); explicitly not an admission candidate | `tools/forward_watch.py` | Committed: docs/research/forward_watch/H366200.json and .jsonl, policy/route*.json | runs; prints 'H366200: 1 session lines; window opens (not yet)' | verify --against origin/development gives 0 problems. 'log' needs a fresh private snapshot (Yahoo/FRED). The last log line is 2026-10-09 and there is no window_open line, so logging appears to have stopped. |
| [`O4_RESOLUTION_PROTOCOL`](research/O4_RESOLUTION_PROTOCOL.md) | FROZEN (2026-10-09) before the calibration ran and the board convened | `tools/o4_calibration.py` | Committed: synthetic books generated in-tool from seeds 0-99; no market data; src/research/beta_control.py, tools/beta_timing_control.py | runs; prints S PASS (SURVIVES 100), T PASS, C FAIL (convexity_rate 0.66) | The protocol records only thresholds; its results are in O4_board_ruling.md. The default --json path overwrites the committed o4_calibration.json, so pass a temp path. The pinned beta_timing_control.json matches its sha, 3a8abd4c. |

### Designs, memos and plans (15)

| Writeup | Its status | Tool | Inputs | Offline, 2026-11-28 | Note |
|---|---|---|---|---|---|
| [`AI_SHADOW_DEBT_LENS_2026`](research/AI_SHADOW_DEBT_LENS_2026.md) | Research lens for stock_screener ai_shadow_debt preset; not investment advice | `tools/stock_screener.py` | Public network: Yahoo (yfinance Ticker.info) via `fetch` into git-ignored data/screener/fundamentals.json; quoted D/E values (META 43.0...) are a past live snapshot. | exit 1 at its input check | Prints 'no snapshot at .../data/screener/fundamentals.json — run: python tools/stock_screener.py fetch'. Defect: offline `fetch` exits 0 after writing a '0 rows, 225 errors' snapshot, which `show` renders as 0 of 0 matches. |
| [`CA_ANNOUNCE_model_blueprint`](research/CA_ANNOUNCE_model_blueprint.md) | Literature-grounded model and product contract; population search and baselines remain open | — | — | — | No figures of its own beyond cited literature (e.g. Mitchell and Pulvino). |
| [`CORRELATION_IDEA_ATLAS_100_2026`](research/CORRELATION_IDEA_ATLAS_100_2026.md) | Deliberately unranked; 100 hypothesis seeds, none rejected for seeming far-fetched | — | — | — | Hypothesis atlas for H253204; every row is a seed to falsify, not a result. |
| [`DECOMMISSION_TRADER_QUESTION`](research/DECOMMISSION_TRADER_QUESTION.md) | decided 2026-10-29 by decision debate; executed in two commits (A, then B) | — | — | — | Commit B and the Pi receipt are not in the clone. In ops/DECOMMISSIONED.json, archive_id, pi_receipt and git_commit are null; ops/systemd units lack the header; pi_export_2026-06-26 was never committed. The committed archive confirms 65 trades, 6 stop_hit. |
| [`DEFLATION_RULE_QUESTION`](research/DEFLATION_RULE_QUESTION.md) | Open question for decision debate; ratified option E amended (gate rules v2), prospective only | `tools/deflation_power_study.py` | Committed: Synthetic, seeded families only; no market data, no network. | runs; prints DSR 12% / SPA 2% at Sharpe 0, 0 nulls (full 9-row table) | All nine rows match exactly. Trigger figures come from tools/spa_size_study.py (0.0687; timed out (120 s) at default 1000 reps) and tools/spa_price_size_study.py (not run). Only docs/research/spa_size_study.json is pinned by a test (tests/test_admit_tactical.py). No test reads the five spa_price_* JSONs: admit.PRICE_V2_EVIDENCE is empty, so tests/test_price_familywise.py returns early. |
| [`ENGINE_V3_QUESTION`](research/ENGINE_V3_QUESTION.md) | Open question for decision debate; decided 2026-10-06: ENGINE_VERSION 3 (option B) | `tools/overnight_gap_risk_study.py` | Not obtainable: four never-committed fixtures (entry_bar_5m/1m ordering, TQQQ corporate actions, QQQ distributions) plus six sha-pinned /tmp vendor panels | exit 1 at its input check | Decision memo. Its 'measured effect' figures (64.6%, +11.94% to -5.17%, 61.9%) are cited from D6 study #17. The parity tool it specifies, tools/live_backtest_parity.py, runs offline: 9 agree, 2 divergent; anchor and cycle-counting DIVERGE, as the memo states. |
| [`FORWARD_ROUTE_PROPOSAL`](research/FORWARD_ROUTE_PROPOSAL.md) | PROPOSAL 2026-10-09; RATIFIED 2026-10-29 by delegation (founding cohort, ln 48) | `tools/forward_watch.py` | Committed: docs/research/forward_watch/ specs, logs, policy/route.2.json and freeze ledger | runs; prints route boundary 3.871, alpha_i 0.01667, m = 2 | The power tables (1.7%/17.9%/64.7%) come from the skeptic's 100k-path simulation; no committed code produces them. `report H366201` needs the private DS-6b9a09c2 and exits 2 naming it (a traceback until 2026-11-28). |
| [`OFF_BALANCE_SHEET_DEBT_QUANT_2026`](research/OFF_BALANCE_SHEET_DEBT_QUANT_2026.md) | Research + surfacing plan; free SEC XBRL path verified by probe; nothing implemented yet | — | — | — | The Phase 2 `--edgar` overlay is still absent from tools/stock_screener.py. Section 4 is stale: tools/screener_lab.py and its tests are now on this branch. Its data/cache/screener_snapshot.json is not in the clone. |
| [`OVERNIGHT_WORKQUEUE`](research/OVERNIGHT_WORKQUEUE.md) | no Status line; 2026-08-15 work queue of items for agents to build | — | — | — | Quoted measurements (e.g. effN ladder, market-state placebo p≈0.01, COVID-carried) come from other work, and no command here produces them. |
| [`PUBLIC_INVESTMENT_INTELLIGENCE_FRONTIER`](research/PUBLIC_INVESTMENT_INTELLIGENCE_FRONTIER.md) | research program charter and preregistration, not an alpha result | — | — | — | Charter for FD/PN/TA/RN/EV branches; its children (FD00, PN00) carry their own rows. |
| [`PUBLIC_TOOL_RESEARCH_2026-08-09`](research/PUBLIC_TOOL_RESEARCH_2026-08-09.md) | no Status line; research brief recommending direction A, gated on C's minimal repair | — | — | — | Its CI claims (24 consecutive failing test.yml runs, the pages.yml deploy) came from GitHub Actions at the time and cannot be re-derived from a clone. Its line-number cites may have moved since. |
| [`SCREENER_IA_DRAFT_PLAN`](research/SCREENER_IA_DRAFT_PLAN.md) | DRAFT, 2026-08-08, revised; layout-only screener reorganization | — | — | — | UI layout plan; its measurements come from the screener page served by research_ui at /screener/draft (not run: long-running server). Its cited line numbers (3713, 4885, 4939, 6205) are in docs/research/SCREENER_COMBINED_DRAFT.html at cac3756~1, not in tools/research_ui.py, and have already drifted (matchedRows now at 6222). |
| [`SOVEREIGN_LEDGER_2026`](research/SOVEREIGN_LEDGER_2026.md) | living field manual; not investment advice; every name is a research object | — | — | — | No quantitative result. Its Book I names feed tools/sovereign_buckets.py BOOK1 via the watchlist. |
| [`SOVEREIGN_LEDGER_CHAOS_BUCKETS_2026`](research/SOVEREIGN_LEDGER_CHAOS_BUCKETS_2026.md) | living map; not investment advice | — | — | — | Day-0 Iran/Hormuz asset behaviour is cited prose with no committed data. The 20 buckets are defined in code in tools/sovereign_buckets.py. |
| [`SOVEREIGN_LEDGER_DEPTH_AND_UI_2026`](research/SOVEREIGN_LEDGER_DEPTH_AND_UI_2026.md) | research design — no UI implementation in this pass | — | — | — | Book III of the Sovereign Ledger (node SL-D3-2026-08). It proposes research-web nodes and a data model that were never implemented. |

### Governance and tooling records (16)

| Writeup | Its status | Tool | Inputs | Offline, 2026-11-28 | Note |
|---|---|---|---|---|---|
| [`BACKLOG_blocked_on_data`](research/BACKLOG_blocked_on_data.md) | Measured and mechanised; six queue items blocked on unreachable data | `tools/research_backlog.py` | Committed: Reads RESEARCH_WEB.md, handoffs and git history in the clone; only `--recheck` touches the network. | runs; prints 6 blocked items (RN-01, TA-01, EV-01/NG-00, FD-NUM, FD-AMEND, FD-GRAPH) | `next` also prints '6 item(s) blocked on unreachable data and excluded', as recorded. The 17→43 queue counts are point-in-time and were not rechecked. `--recheck` not run (it is a network probe). |
| [`CTX_doc_topology`](research/CTX_doc_topology.md) | measured and fixed: ownership tables barely drift; the registry does | `tools/ctx.py` | Committed: context_map.json context_docs and all nine docs it registers (CLAUDE.md, AGENTS.md, OPERATIONS.md, ops/README.md, AGENT_INDEX.md, CONTEXT_KIT.md, IMPROVEMENT_PLAN.md, RESEARCH_WEB.md, AGENT_CONTEXT_PLAN.md), plus a walk of the repo's filenames; all in the clone | runs; prints no DANGLING and STALE NAME 'AGENT_CONTEXT_PLAN.md says context_map.yaml' | It also flags AGENT_INDEX.md as a STALE NAME, because the fix's own history note mentions '.yaml'. The named-but-unbuilt list also has IMPROVEMENT_PLAN.md -> src/signals/utils.py. The writeup mentions neither. Guard tests/test_h39_doc_topology.py: 14 passed offline. The CLI now has 38 subcommands; the writeup says 37. |
| [`CTX_id_allocation`](research/CTX_id_allocation.md) | Both defects reproduced and fixed; guard tests/test_h41_id_collision.py | `tools/ctx.py` | Committed: RESEARCH_WEB.md in the clone; note.py's remote check reads origin/development from the local object store, offline. | runs; prints 611 nodes \| 19 superseded \| 0 problem(s) \| 0 advisory | Guard passes (14 tests). The recorded '49 F / 12 D ids on origin/development' is point-in-time (now 348 F / 26 D headings). note.py has since added per-branch ID blocks, which the 'limit, stated' section predates. |
| [`CTX_note_link`](research/CTX_note_link.md) | Built and applied; guard tests/test_note_link.py | `tools/note.py` | Committed: RESEARCH_WEB.md in the clone. | runs; prints 'F140 already carries [[H27\|supports]]' (exit 1, refusal by design) | The dry run refuses with 'F140 already carries [[H27\|supports]]'. That is the duplicate-edge guard, and it confirms the recorded link was applied. Guard passes (20 tests). Queue 43→42 is point-in-time. --commit not run (it writes the web). |
| [`CTX_route_vocabulary_audit`](research/CTX_route_vocabulary_audit.md) | measured and fixed | `tools/ctx.py` | Committed: the clone's git log (last 400 commit subjects), RESEARCH_WEB.md node titles, and a built-in 12-sentence negative control | runs; prints false positives 1/12; commit miss 45/400 (11%), web 77/611 (13%) | The 1/12 off-domain false positive ('library books') matches. Miss rates drift with HEAD, as the writeup warns: now 11%/13% against the recorded 12%/15%, and the web corpus is now 611 titles, not 420. |
| [`CTX_served_map_exposure`](research/CTX_served_map_exposure.md) | Audited; H40 retired as stated; one defect fixed, SRI recorded unfixed | `tools/ctx.py` | Committed: Page built from RESEARCH_WEB.md plus vendored tools/vendor/d3.v7.8.5.min.js; it no longer loads anything from an external host. | not run: long-running server (ctx serve) | Writeup is stale: per its guard's docstring, d3 was vendored on 2026-08-07, so the CDN reference and missing SRI it records are gone. Guard tests/test_h40_served_map_dependency.py passes (13 tests). The d3 error string still says 'from the CDN'. |
| [`E19_reverted_attempts_residue`](research/E19_reverted_attempts_residue.md) | E19's figures not recoverable; residue audited; one advertised knob is unreachable | `tools/config_reachability.py` | Committed: AST parse of config.py and first-party sources in the clone; no data. | runs; prints DEAD to src 29 (14%) of 203 config constants | Static 95, dynamic 79, dead 29 and literal-name 108 all match. The split drifted: tests-only 8 / unreferenced 21 vs recorded 6 / 23. E19's backtest figures are unverifiable (no data, no artifacts). Guard passes (14 tests). |
| [`F185_narrative_traversal_rederived`](research/F185_narrative_traversal_rederived.md) | re-measured; eight of nine figures exact, F185's negative H10 result stands | `tests/test_h10_narrative_traversal.py` | Committed: RESEARCH_WEB.md parsed via tools/ctx.py _parse_web | runs | pytest prints only '11 passed'. Helper over the test's functions: D4 33 (26 in/7 out), 5/7 via D4 match. Drifted (web now 611 nodes): forward edges 2 (F22->D6 added), F13->D6 path now F13->F7->D6, D6 degree 159. |
| [`F186_staleness_detector_revalidated`](research/F186_staleness_detector_revalidated.md) | re-measured, guarded; ranking's agreement with hand judgement survived the web growing | `tools/ctx.py` | Committed: RESEARCH_WEB.md only | runs; prints DECAY LIST (27), no EDGE/STATUS CONFLICT | Writeup records decay list 19 and one F10/F12 conflict; now 27 (guard bound 30) and no conflict (F10 since superseded). Top-6 claim still holds: F12 1, F47 2, D4 4, F17 6. Guard test_ctx_semantic_staleness.py: 17 passed. |
| [`F243_prose_open_item_resolution`](research/F243_prose_open_item_resolution.md) | no Status line; closes handoff item 7 by a re-tested predicate | `tools/research_backlog.py` | Committed: guard test plus committed config.py, live/ source and HANDOFF docs | runs; prints 14 passed, 9 subtests passed | The writeup gives no command, so I ran its guard test. The writeup says 10 tests; the file now has 14. A grep reproduces the recorded 1 EXIT_ON_OPPOSING_SIGNAL occurrence in config.py and 0 in live/. |
| [`F265_silent_edge_discard`](research/F265_silent_edge_discard.md) | Fixed: note.py link now refuses rather than writing a no-op | `tools/note.py` | Committed: committed research-web nodes (F205's existing [[H31\|refines]] edge) in the clone | runs; prints 'F205 already carries [[H31\|refines]]. The parser keeps ONE edge per target…' (exit 1, refusal by design) | The refusal text matches the writeup word for word, and nothing was written. Guard tests/test_f265_silent_edge_discard.py: 10 passed offline. |
| [`O4_board_ruling`](research/O4_board_ruling.md) | Outcome: REFUTED, unanimously | `tools/o4_calibration.py` | Committed: synthetic books seeded 0-99 in-tool; pinned docs/research/data/beta_timing_control.json (sha 3a8abd4c matches) | runs; prints S SURVIVES 100/100, T 0/100 SURVIVES/UNDERPOWERED, C convexity_rate 0.66 (SURVIVES 99) | The verdict counts match. The rerun's median \|s−s*\| is 0.0801; the writeup says 0.081 and the committed json 0.0808. This is not code drift: 7bc2637 only added call_payoff_daily. Running the tool exported at 53e5662, the commit that wrote the json, gives byte-identical output (sha 4c66a20c), so the difference comes from the environment, i.e. library versions. No committed script reproduces member 2's in-memory t_c table. |
| [`REPRO00_market_data_reproducibility`](research/REPRO00_market_data_reproducibility.md) | Guard tools/data_cache.py; 12 of 39 scripts ran offline; addendum 2026-11-28 | `tools/mr_daily_lab.py` | Public network: Yahoo (yfinance) for gonogo; tests/test_data_cache.py committed | exits 2 | Exits 2 printing the doc's end-to-end, stub-deleted message ('mr_daily fetch: only 0 rows, need >= 500 — 0 rows x 17 cols (header only)'), not its AFTER block, which is the poisoned-cache message for an existing /tmp stub. The /tmp stub is not re-created. tests/test_data_cache.py now has 22 tests (doc says 14). The 12/39 census was manual; no tool reproduces it. |
| [`SCREENER_value_growth_sentiment`](research/SCREENER_value_growth_sentiment.md) | No Status line; 'The screen is a research surface, not a signal' | `tools/screener_lab.py` | Public network: Yahoo (yfinance, feeds.finance.yahoo.com), en.wikipedia.org, feeds.bloomberg.com, reddit.com RSS, api.stocktwits.com; snapshot data/cache/screener_snapshot.json is gitignored | exits 0 but screens nothing: every download fails, and it writes an all-OFF snapshot from a 225-name fallback list (recorded, not changed: the snapshot feeds the public site) | Offline, refresh exits 0 and writes an all-OFF snapshot from a 225-name fallback list, not the S&P 500. The figures come from a time-varying live pull. The tone example prints +0.650 from 2 terms; the writeup says +0.600 from 3. |
| [`UI_surface_unification`](research/UI_surface_unification.md) | built, ported, measured, guarded | `tools/research_ui.py` | Committed: reads repository source files (tools/*.py, live/templates/dashboard.html) and tools/ui_tokens.py | runs; prints 8 surfaces · 1 distinct grounds · 8 theme-aware · 8 share tokens · 1 external host | The census has drifted since the writeup (7 surfaces, 2 external hosts). It now counts 8 surfaces (tools/build_bucket_proposal.py was added) and only cdn.plot.ly as an external host, so ctx.py no longer counts cdnjs. 'serve' was not run (it is a server). |
| [`WEB_HYGIENE_QUESTION`](research/WEB_HYGIENE_QUESTION.md) | decided: decision debate 2026-10-29 (D-4); Tiers 1-3 applied | `tools/ctx.py` | Committed: RESEARCH_WEB.md (the committed research web) read by tools/ctx.py | runs; prints PENDING ... (65) | The writeup records 61 pending after Tier 3 (604 nodes). The web has since grown to 611 nodes and 65 pending. D1, D3, D7 and the sampled closed H nodes are absent as claimed. web --lint gives 0 problems, 0 advisories. |

### Indexes and handoffs (5)

| Writeup | Its status | Tool | Inputs | Offline, 2026-11-28 | Note |
|---|---|---|---|---|---|
| [`HANDOFF_2026-07-24`](research/HANDOFF_2026-07-24.md) | SUPERSEDED IN PART (2026-07-25); session handoff of open threads | — | — | — | §9 commands run offline: epistemic_audit_lab.py report, and ca_announce_cohort_lab.py summary (prints 'deals: 11' as cited). §3's mr_daily_lab needs Yahoo. §6b's H27 bug (runner omits use_regime_filter) is fixed now; runner passes it. |
| [`HANDOFF_2026-07-25`](research/HANDOFF_2026-07-25.md) | Handoff 2026-07-25: epistemic audit, nodes F142-F159; supersedes 07-24 handoff | — | — | — | Dated history. Some facts are stale now: the 'no venv in a fresh container' note, and the data-dir count of 26 files, all JSON (the directory now also holds snapshot csv.gz files). |
| [`IDEAS_FRONTIER`](research/IDEAS_FRONTIER.md) | ideas frontier; favorites promoted only with lab + JSON + writeup; not a trading mandate | — | — | — | All four promoted artifacts and EVENT_INTELLIGENCE_FRONTIER_2026 json/md are committed. Source links are session-agent UUIDs that cannot be resolved from the repo. |
| [`README`](research/README.md) | Research compendium: index of every study; D6 answered no, a static mix | `tools/ctx.py` | Committed: RESEARCH_WEB.md (committed); uncertainty demo uses a synthetic trade stream | runs; prints D6 verdict (active 0.69 vs 60/40 0.86) | Index. Its figures belong to each study, and most study tools (power_study.py, mr_daily_lab.py) need Yahoo. `python -m src.backtest.uncertainty` also runs offline (synthetic smoke demo, Sharpe 0.967 on n=83). |
| [`SOVEREIGN_LEDGER_HANDOFF_2026`](research/SOVEREIGN_LEDGER_HANDOFF_2026.md) | research docs + interactive HTML mock only — no live-trader / config changes | — | Public network: only the static mock docs/research/SOVEREIGN_LEDGER_OPTIONS_MOCK.html (no CDN) is committed, and it is no longer self-contained: the demo walks were removed and the page now expects window.LEDGER and real closes injected by tools/research_ui.py at /screener/buckets (closes from git-ignored data/screener/prices.json, fetched from Yahoo by tools/stock_screener.py prices) | not run: long-running server (python3 -m http.server) | A handoff for PR #56 that lists Books I–III and the watchlist docs. The only command serves a static page and produces no research figures. The page has drifted from the handoff: opened with no injection (headless Chromium, offline) it throws 'LEDGER is not defined' and renders no bucket cards. The price cache the handoff calls 'not built yet' now exists (stock_screener.py prices). The working view is research_ui serve, then /screener/buckets. |

## Clean up

```bash
rm -rf "$WORK"
```
