# Tutorial 1 — A revised index announcement, and the stock that stopped trading

*Point-in-time event data in about ten minutes, offline, from a clean checkout.*

**You will:** rebuild two knowledge states of one Nasdaq-100 reconstitution from a committed
fixture, see which facts a backtest could have known on which day, then follow one deleted
stock (Seagen, `SGEN`) into the corporate-action outcome lab and resolve what its holders
actually received.
**You need:** `git`, Python 3.11 or newer, and a macOS or Linux shell (WSL on Windows). No
`pip install`, no API keys, no network after the clone. Every input is a small transformed
JSON fixture committed to the repository; every database you build is disposable and lives
outside the checkout.
**Studies:** [IX-01](../research/IX01_nasdaq_2023_revision_ledger.md) (revision-aware index
events) and [CA-00](../research/CA00_corporate_action_outcome_lab.md) (corporate-action
outcomes). **Evidence nodes:** `E101`, `F112`, `D13`, `H61` (IX-01); `E102`, `F113`, `F115`,
`D14` (CA-00).
**Checked by:** `tests/test_tutorials.py`, which runs every command block below in order and
compares the output with the expected blocks. It is not a claim that would pass if the tools
changed underneath it.

---

## Why this case

On **December 8, 2023 at 8:00 p.m. ET**, Nasdaq announced the annual Nasdaq-100
reconstitution: six additions and six deletions, effective before the December 18 open. On
**December 12 at 6:00 p.m. ET** it published an update: Take-Two (`TTWO`) would also be added
and Seagen (`SGEN`) removed, because Pfizer expected its acquisition of Seagen to close on
December 14. The original twelve changes stayed in force
([IX-01, "Decision"](../research/IX01_nasdaq_2023_revision_ledger.md#decision)).

A table of *final* index changes lists fourteen rows under one date. Backtest on it and your
strategy "knows" about TTWO and SGEN on December 8 — four days before anyone could. And it
treats SGEN as a stock that was deleted and kept trading, when in fact every share was
converted into **$229 in cash** on December 14 (Pfizer's
[Form 8-K](https://www.sec.gov/Archives/edgar/data/78003/000119312523294930/d553734d8k.htm)).
Those are two different errors: a **leak** (a fact used before its publication time) and a
**mislabelled outcome** (a cash claim treated as a continuing equity). This tutorial removes
both.

## 0. Set up

<!-- tutorial: skip -->
```bash
git clone https://github.com/huthargrave-lang/MONAD-quant.git
cd MONAD-quant
```

Run everything below from the repository root. `WORK` is a scratch directory for the
databases you will build; the tools refuse to write a database inside the repository, so the
checkout stays clean.

```bash
python3 --version
WORK="$(mktemp -d)"
```

## 1. Read the committed evidence

The fixture [`ix00_ndx_2023_revision_fixture.json`](../research/data/ix00_ndx_2023_revision_fixture.json)
holds transformed facts from Nasdaq's two press releases — no raw documents and no licensed
constituent history. Each revision carries **two clocks**: when it was published, and the first
regular-session open at which anyone could trade on it.

```bash
python3 -c '
import json
fixture = json.load(open("docs/research/data/ix00_ndx_2023_revision_fixture.json"))
for r in fixture["revisions"]:
    print(r["revision_id"], "published", r["published_at"], "| tradable", r["first_tradable_at"], "|", len(r["events"]), "new event versions")
'
```

<!-- tutorial: expected -->
```text
ndx-2023-12-r1 published 2023-12-08T20:00:00-05:00 | tradable 2023-12-11T09:30:00-05:00 | 12 new event versions
ndx-2023-12-r2 published 2023-12-12T18:00:00-05:00 | tradable 2023-12-13T09:30:00-05:00 | 2 new event versions
```

Revision `r2` adds two event versions; it does not restate the first twelve. That is the
append-only shape: a later publication can **assert** a new fact or **retract** an old one, but
it never overwrites a row.

## 2. Build the event ledger and ask what was known when

Build a disposable SQLite projection of the fixture, then query it as of each revision:

```bash
python3 tools/research_event_ledger.py build --db "$WORK/events.sqlite3"
for REV in ndx-2023-12-r1 ndx-2023-12-r2; do
  python3 tools/research_event_ledger.py as-of --db "$WORK/events.sqlite3" --revision "$REV" > "$WORK/$REV.json"
done
```

<!-- tutorial: expected -->
```text
.../events.sqlite3
```

Each `as-of` file is JSON: the revision's two clocks plus every event in force at that
knowledge state. Compare them:

```bash
python3 - "$WORK" <<'EOF'
import json, pathlib, sys
work = pathlib.Path(sys.argv[1])
state = {r: json.loads((work / f"ndx-2023-12-{r}.json").read_text()) for r in ("r1", "r2")}
for r, s in state.items():
    print(f"as of {r}: {len(s['events'])} events, first tradable {s['first_tradable_at']}")
known = {r: {(e["announced_symbol"], e["action"]) for e in s["events"]} for r, s in state.items()}
for symbol, action in sorted(known["r2"] - known["r1"]):
    print("new in r2:", symbol, action)
EOF
```

<!-- tutorial: expected -->
```text
as of r1: 12 events, first tradable 2023-12-11T09:30:00-05:00
as of r2: 14 events, first tradable 2023-12-13T09:30:00-05:00
new in r2: SGEN deletion
new in r2: TTWO addition
```

The query that matters is not "what was the final list?" but `events(batch, as_of_revision)`:
for each logical event, take the latest version whose revision is no later than the knowledge
state you ask about. A backtest that trades the December 11 open may use only the `r1` set;
TTWO and SGEN become usable at the December 13 open. The SQL is `events_as_of()` in
[`tools/research_event_ledger.py`](../../tools/research_event_ledger.py).

One event in full, so you can see what a row carries:

```bash
python3 -c '
import json, sys
state = json.load(open(sys.argv[1]))
print(json.dumps(next(e for e in state["events"] if e["announced_symbol"] == "SGEN"), indent=2, sort_keys=True))
' "$WORK/ndx-2023-12-r2.json"
```

<!-- tutorial: expected -->
```text
{
  "action": "deletion",
  "announced_symbol": "SGEN",
  "event_version_id": "ndx-2023-12-r2:v002",
  "identity_quality": "symbol_scoped_acquired_2023",
  "logical_event_id": "ndx-2023-12:SGEN:delete",
  "reason_code": "seagen_acquisition_expected_close",
  "revision_id": "ndx-2023-12-r2",
  "security_id": "symbol-scope:SGEN",
  "security_name": "Seagen Inc.",
  "transition_type": "corporate_action_replacement"
}
```

Note `security_id: symbol-scope:SGEN` and its `identity_quality`: the ID is a placeholder scoped
to the ticker, loudly labelled as such until a rights-cleared security master supplies durable
identifiers. SGEN's label also records that the company was acquired in 2023; SPLK, acquired
the next year, reads `symbol_scoped_acquired_2024`, and the other twelve events read
`symbol_scoped_pending_security_master`. A ticker is presentation, not identity — which
matters in step 3, where the corporate-action lab keys the same company by its SEC CIK instead.
`transition_type: corporate_action_replacement` already says this deletion was caused by a deal,
not by ranking.

## 3. Follow SGEN into the corporate-action outcome lab

SGEN's deletion is not an ordinary index removal. Build the CA-00 projection from its committed
fixture ([`ca00_corporate_action_fixture.json`](../research/data/ca00_corporate_action_fixture.json),
eight cases transformed from SEC filings) and look up the Seagen action:

```bash
python3 tools/corporate_action_outcome_lab.py build --db "$WORK/corporate-actions.sqlite3"
python3 tools/corporate_action_outcome_lab.py summary --db "$WORK/corporate-actions.sqlite3" --id cash-merger:SGEN:2023-12-14 > "$WORK/sgen.json"
python3 -c '
import json, sys
detail = json.load(open(sys.argv[1]))["detail"]
for key in ("label_type", "last_regular_trading_session", "effective_time", "outcome_formula",
            "post_effective_return_policy", "source_url", "source_time_quality"):
    print(f"{key}: {detail[key]}")
' "$WORK/sgen.json"
```

<!-- tutorial: expected -->
```text
.../corporate-actions.sqlite3
label_type: terminal_cash_value
last_regular_trading_session: 2023-12-13
effective_time: 2023-12-14
outcome_formula: terminal_value_per_subject_share = 229.00 USD
post_effective_return_policy: subject security has no continuing-equity return
source_url: https://www.sec.gov/Archives/edgar/data/78003/000119312523294930/d553734d8k.htm
source_time_quality: filing_date_only
```

Put the clocks from both studies on one line and the problem is plain. The update became
tradable at the **December 13** open; **December 13** was also SGEN's last regular session; the
merger was effective **December 14**; the index change was implemented at the **December 15**
close and effective at the **December 18** open. SGEN never traded at the implementation
close, so an "index-deletion return to implementation" is undefined for it. Its correct label is
a terminal cash value joined to its last tradable price.

`source_time_quality: filing_date_only` is a second warning: the completion 8-K confirms what
happened, but it is a *label* source, not a prediction clock. A merger-spread model needs the
earlier announcement chain ([CA-00, "Source clocks are labels, not predictors"](../research/CA00_corporate_action_outcome_lab.md#source-clocks-are-labels-not-predictors)).

## 4. Resolve the outcome

```bash
python3 tools/corporate_action_outcome_lab.py outcome --id cash-merger:SGEN:2023-12-14
```

<!-- tutorial: expected -->
```text
{
  "components": [
    {
      "leg_type": "cash",
      "security_id": null,
      "units_per_subject_share": null,
      "value_usd_per_subject_share": 229.0
    }
  ],
  "formula": "terminal_value_per_subject_share = 229.00 USD",
  "label_type": "terminal_cash_value",
  "logical_action_id": "cash-merger:SGEN:2023-12-14",
  "status": "resolved",
  "terminal_value_usd_per_subject_share": 229.0,
  "unresolved": []
}
```

The terminal **value** is known from the filing. A terminal **return** also needs SGEN's last
tradable price — and that is where free data fails. The committed coverage audit
([`ca00_free_provider_coverage.json`](../research/data/ca00_free_provider_coverage.json),
`F113`) records what Yahoo/yfinance supplied for every price role the eight cases need:

```bash
python3 -c '
import json
audit = json.load(open("docs/research/data/ca00_free_provider_coverage.json"))
print(audit["provider"], "| retrieved", audit["retrieved_at_utc"][0][:10])
print("price roles resolved:", audit["resolved_price_roles"], "of", audit["required_price_roles"])
for a in audit["action_decisions"]:
    print("{:<6} {:<24} missing: {}".format(a["event_symbol"], a["action_type"], a["missing"]))
'
```

<!-- tutorial: expected -->
```text
Yahoo Finance via yfinance 1.2.0 | retrieved 2026-07-24
price roles resolved: 7 of 12
SGEN   cash_merger              missing: ['subject_pre_effective']
ATVI   cash_merger              missing: ['subject_pre_effective']
SPLK   cash_merger              missing: ['subject_pre_effective']
TWTR   cash_merger              missing: ['subject_pre_effective']
XLNX   stock_merger             missing: ['subject_pre_effective']
GE     spinoff                  missing: []
BBBYQ  bankruptcy_cancellation  missing: []
FB     ticker_change            missing: []
```

All five acquired companies — the four cash deals and XLNX, bought for AMD shares — lost exactly
the price the label needs. A current-symbol data source selects against acquired predecessors —
the names a survivorship-free study most needs.

With a last tradable price, the return is mechanical. The `200` below is a **placeholder to show
the arithmetic, not a Seagen price**; supply a price from a source you are licensed to use:

```bash
python3 tools/corporate_action_outcome_lab.py outcome --id cash-merger:SGEN:2023-12-14 --pre-price 200 \
  | python3 -c 'import json, sys; r = json.load(sys.stdin); print(r["status"], r["terminal_value_usd_per_subject_share"], round(r["terminal_return"], 4))'
```

<!-- tutorial: expected -->
```text
resolved 229.0 0.145
```

## 5. Watch the lab refuse to guess

A case whose value runs through another security — successor shares, a spun-off child, the
same share under a new ticker — needs a market price for that leg, and the lab will not invent
one. Use it as a library across all eight cases with no prices supplied:

```bash
python3 - <<'EOF'
import sys
sys.path.insert(0, "tools")
import corporate_action_outcome_lab as ca

fixture = ca.load_fixture(ca.DEFAULT_FIXTURE)
for action in fixture["actions"]:
    result = ca.resolve_terminal_value(action, {})
    print(f'{action["logical_action_id"]:<34} {result["status"]:<10} {result["terminal_value_usd_per_subject_share"]}')
EOF
```

<!-- tutorial: expected -->
```text
cash-merger:SGEN:2023-12-14        resolved   229.0
cash-merger:ATVI:2023-10-13        resolved   95.0
cash-merger:SPLK:2024-03-18        resolved   157.0
cash-merger:TWTR:2022-10-27        resolved   54.2
stock-merger:XLNX:2022-02-14       unresolved None
spinoff:GE-GEV:2024-04-02          unresolved None
cancellation:BBBYQ:2023-09-29      resolved   0.0
ticker-change:FB-META:2022-06-09   unresolved None
```

- **XLNX** converted into 1.7234 AMD shares, so its value is `1.7234 × AMD price`; with no AMD
  price it stays unresolved. Pass one (again a placeholder) and it resolves:

  ```bash
  python3 tools/corporate_action_outcome_lab.py outcome --id stock-merger:XLNX:2022-02-14 --price cik:0000002488:common=100 \
    | python3 -c 'import json, sys; r = json.load(sys.stdin); print(r["status"], r["terminal_value_usd_per_subject_share"])'
  ```

  <!-- tutorial: expected -->
  ```text
  resolved 172.34
  ```

- **BBBYQ** resolves to exactly zero only because the issuer's effective-date 8-K states that the
  equity was cancelled *without consideration* and *has no value*; cancellation alone is refused
  as evidence of zero (`F115`,
  [the three-fact rule](../research/CA00_terminal_value_and_coverage.md#part-1--the-zero-value-rule-f115)).
- **FB → META** is the same security under a new ticker; its "outcome" is identity continuity,
  and the price it needs is the same share's.

## 6. Trace the conclusion to the evidence

Every claim above is a node in the research web. Read them offline:

```bash
python3 tools/ctx.py web F112 | head -2
```

<!-- tutorial: expected -->
```text
F112 — final-only index membership leaks revisions and conflates corporate-action outcomes
...
```

```bash
python3 tools/ctx.py why D14 | head -4
```

<!-- tutorial: expected -->
```text
why D14 — corporate-action research continues wealth through typed consideration legs
  evidence: 1 cited experiment(s)/source(s) + 0 corroborating support(s)
  grounded in (experiments):
    D14 → evidenced_by:E102
```

`F112` is the finding (final-only tables leak revisions and conflate outcomes), `E101`/`E102`
are the experiments that built the two ledgers, `D13` is the storage decision (fixtures are
authoritative, SQLite is a disposable projection), `D14` the outcome contract, `F113` the
coverage result, and `F115` the zero-value rule. `python3 tools/ctx.py web <ID>` prints any of
them with its links; `ctx why <ID>` walks back to the experiments it rests on.

## 7. Exercise — append a correction yourself (synthetic)

Index providers sometimes reverse a preliminary change. The ledger must record that as a new
event version, never by editing history. Try it with a **synthetic** third revision that
retracts the TTWO addition. *Nasdaq published no such revision; this exists only in your
scratch directory.*

```bash
python3 - "$WORK" <<'EOF'
import json, pathlib, sys
work = pathlib.Path(sys.argv[1])
fixture = json.loads(pathlib.Path("docs/research/data/ix00_ndx_2023_revision_fixture.json").read_text())
fixture["fixture_id"] = "tutorial-synthetic-retraction"
fixture["status"] = "SYNTHETIC tutorial exercise; revision r3 never happened"
ttwo = next(e for e in fixture["revisions"][1]["events"] if e["announced_symbol"] == "TTWO")
fixture["revisions"].append({
    "revision_id": "ndx-2023-12-r3-synthetic", "ordinal": 3,
    "revision_kind": "synthetic_correction",
    "published_at": "2023-12-13T18:00:00-05:00", "first_tradable_at": "2023-12-14T09:30:00-05:00",
    "source_url": "synthetic://tutorial-exercise", "source_time_quality": "synthetic",
    "hash_scope": "canonical normalized fixture revision",
    "supersedes_revision_id": "ndx-2023-12-r2",
    "events": [dict(ttwo, operation="retract", reason_code="synthetic_tutorial_retraction")],
})
(work / "synthetic-retraction.json").write_text(json.dumps(fixture, indent=2))
EOF
python3 tools/research_event_ledger.py build --db "$WORK/synthetic.sqlite3" --fixture "$WORK/synthetic-retraction.json" > /dev/null
for REV in ndx-2023-12-r2 ndx-2023-12-r3-synthetic; do
  python3 tools/research_event_ledger.py as-of --db "$WORK/synthetic.sqlite3" --revision "$REV" \
    | python3 -c 'import json, sys; s = json.load(sys.stdin); print(s["as_of_revision_id"], len(s["events"]), "TTWO" in {e["announced_symbol"] for e in s["events"]})'
done
```

<!-- tutorial: expected -->
```text
ndx-2023-12-r2 14 True
ndx-2023-12-r3-synthetic 13 False
```

The retraction removes TTWO from the *later* knowledge state while the `r2` state — what the
market knew on December 13 — is unchanged. The fixture validator
(`validate_fixture()` in `tools/research_event_ledger.py`) enforces the rest of the contract:
timezone-aware clocks, `first_tradable_at` after `published_at`, increasing publication order,
contiguous ordinals, and no duplicate event versions. Break one of them in your copy and rebuild
to see the refusal.

## 8. Optional — browse it, or re-run the coverage audit

These steps are not part of the offline walkthrough.

<!-- tutorial: skip -->
```bash
python3 tools/ctx.py serve --port 8787 --event-db "$WORK/events.sqlite3" --corporate-action-db "$WORK/corporate-actions.sqlite3"
```

Then open `http://127.0.0.1:8787/events?batch=ndx-2023-12&revision=ndx-2023-12-r1` and
`http://127.0.0.1:8787/corporate-actions?id=cash-merger:SGEN:2023-12-14`. Every route is
read-only and parameterized; unknown IDs return 404 (Ctrl-C stops the server).

The coverage audit itself **fetches from Yahoo** and needs network access and the `yfinance`
package (`pip install -r requirements.txt`). Its result can differ from the committed one as the
provider changes, which is the point of recording the retrieval date and fingerprint:

<!-- tutorial: skip -->
```bash
venv/bin/python tools/corporate_action_outcome_lab.py coverage --summary-only
```

## 9. Clean up

```bash
rm -rf "$WORK"
```

---

## What you can reuse

| Idea | Where it lives | Use it for |
|---|---|---|
| Two clocks per publication (`published_at`, `first_tradable_at`) | the fixture schema; `validate_fixture()` in [`research_event_ledger.py`](../../tools/research_event_ledger.py) | any announced event — index changes, guidance, ratings, filings |
| Append-only event versions with `assert`/`retract`, queried `as_of` a revision | `events_as_of()` (one window-function query) | replacing a "final table" with knowledge states |
| Bring your own fixture: `build --fixture A.json --fixture B.json` | `research_event_ledger.py build` | other providers and batches without touching the code |
| Typed outcome legs: cash, successor shares, spinoff distribution, cancellation, identity | `resolve_terminal_value()` / `resolve_terminal_return()` in [`corporate_action_outcome_lab.py`](../../tools/corporate_action_outcome_lab.py); decision `D14` | delisting-aware returns that do not set acquired names to zero or drop them |
| Fail closed: unresolved without the leg's price; zero only on stated no-consideration evidence | the same resolver and its validator; `F115` | keeping a backtest from inventing outcomes |
| Price-role coverage audits with a fingerprint per refresh | `coverage` subcommand; `F113` | testing any data source against the rows a study needs, not just "has data" |
| Commit small transformed fixtures; rebuild databases outside the repository | decision `D13` | publishing research data you have no right to redistribute in raw form |

## What this does not establish

From the studies' own limits ([IX-01](../research/IX01_nasdaq_2023_revision_ledger.md#what-it-does-not-establish),
[CA-00](../research/CA00_corporate_action_outcome_lab.md#what-it-does-not-establish)): that
revisions predict returns; any abnormal return for SGEN or a revision premium for TTWO (IX-01's
TTWO window is one security, descriptive only); a complete universe of corporate actions; price
correctness for any provider; merger-arbitrage profitability; a durable security master; or
permission to redistribute Nasdaq constituent history or vendor prices.

## Where to go next

- [`docs/METHODS.md` → Data contracts](../METHODS.md#2-data-contracts) — content-addressed
  snapshots and the public/private store this tutorial's fixtures follow.
- [CA-01](../research/CA01_sec_form25_state_machine.md) — the SEC completion/delisting state
  machine that grew out of CA-00's open child `H62`.
- [`docs/LESSONS.md`](../LESSONS.md) — what else the base learned that transfers.
- [Reproduction index](../REPRODUCE.md) — which other results you can re-run, with the data you
  have, and what each run actually shows.
