# 🧭 AGENT INDEX — start here (don't read the whole codebase)

You are working on **MONAD-quant** — a quantitative finance research base (evidence graph,
research compendium, governance tools, Context Kit) whose trading engine is the reference test
bench. Get oriented in ~30 seconds, then drill in only where routed.

## Step 1 — query, don't read
Most facts are a command away (read-only, stdlib-only):

```bash
venv/bin/python tools/ctx.py route "<your task>"   # which files to read + tools to run
venv/bin/python tools/ctx.py where <symbol>        # file:line of a def/class/config key
venv/bin/python tools/ctx.py find <text-or-regex>  # search code BODIES for behavior → enclosing symbol + governing finding
venv/bin/python tools/ctx.py claims                # behavior-asserting bridges: is each code claim GUARDED by a test?
venv/bin/python tools/ctx.py stale [--limit N]     # SEMANTIC staleness: current findings the web has quietly moved past
venv/bin/python tools/ctx.py drift                 # cross-store consistency (web vs bridges vs ledger); UNREADABLE stores reported, never assumed clean
venv/bin/python tools/ctx.py delta [--since X]     # git-based 'what changed' in the web/manifest since a base rev (default HEAD~12)
venv/bin/python tools/ctx.py tree [path]           # AST repomap: each module → docstring + class/def names
venv/bin/python tools/ctx.py summary [area]        # per-area rollup of the repomap (one line/module)
venv/bin/python tools/ctx.py covers <symbol>       # which test(s) exercise a symbol (direct + area tests)
venv/bin/python tools/ctx.py schema                # state.db tables/columns/counts
venv/bin/python tools/ctx.py config <KEY>          # a config value + where it's set
venv/bin/python tools/ctx.py perf                  # headline + the HONEST confirmed-fill edge
venv/bin/python tools/ctx.py audit                 # content drift: config %-comments that disagree with the value
venv/bin/python tools/ctx.py status                # live deploy/runtime state
venv/bin/python tools/ctx.py recent [N]            # recent commits + changed files
venv/bin/python tools/ctx.py map [area]            # the manifest (or one area)
venv/bin/python tools/ctx.py docs                  # doc-ownership topology from context_docs; flags STALE/dangling refs
venv/bin/python tools/ctx.py web [node]            # walk the research idea-web (findings→hypotheses→evidence)
venv/bin/python tools/ctx.py neighbors <node>      # unified-graph neighbors (idea + code bridges) by edge type
venv/bin/python tools/ctx.py walk <node> [--edge T --depth N]  # BFS the idea graph (e.g. follow a supersedes chain)
venv/bin/python tools/ctx.py why <node>            # grounding experiments + decisions a node bears on (provenance path)
venv/bin/python tools/ctx.py contradicts <node>    # what overturns this node / what it overturns
venv/bin/python tools/ctx.py frontier "<task>" [--budget N]  # task-shaped packet: seeds + corrections, not a fixed summary
venv/bin/python tools/ctx.py graph [--json|--html]  # the whole unified map (idea web ∪ code graph); --html = interactive browser map
venv/bin/python tools/ctx.py serve [--host H --port N]  # serve the live context map as a read-only web app (stdlib; 0.0.0.0 for Tailscale); / = map, /api/graph.json = data
venv/bin/python tools/ctx.py health                # context-map health score: coverage + freshness + bridge/lint integrity
venv/bin/python tools/ctx.py related <node|query>  # semantic search: nodes most similar to a node or free-text (TF-IDF)
venv/bin/python tools/ctx.py uncaptured            # strategy/research commits since the web last moved — what to capture via note.py
venv/bin/python tools/ctx.py init [--write]        # scaffold the context layer for a fresh repo (the kit's portability entrypoint)
venv/bin/python tools/ctx.py --repo <path> <cmd>   # any subcommand against ANOTHER checkout (top-level option; worked example: examples/minimal-research-web/README.md)
python3 tests/tutorial_check.py [FILE]             # run a tutorial (docs/tutorials/NN-*.md) or docs/REPRODUCE.md end to end against its expected output
python3 tests/doc_links.py --front-door            # broken relative links / heading anchors in the reader-facing docs (README, LESSONS, METHODS, the index, tutorials, ...)
venv/bin/python tools/note.py add --kind F --title "..." --body "..." [--link ID:type] [--commit]   # capture a finding into the web (dry-run by default)
venv/bin/python tools/note.py supersede <OLD> --by <NEW> [--reason <code>] [--commit]   # mark a node superseded (write-fenced, lint-gated)
venv/bin/python tools/note.py link <SRC> <TGT> --type <edge> [--commit]   # add ONE typed edge to an existing node (e.g. F140 H27 --type supports)
venv/bin/python tools/trial_ledger.py stats        # trials attempted per family (every backtest, losers included) — the count results are deflated by
venv/bin/python tools/trial_ledger.py verify [--require-closed] [--against REF]  # ledger hash chains + append-only history (CI-gated)
venv/bin/python tools/trial_ledger.py deflate '<run_id>#<trial>'  # Deflated Sharpe of one trial against everything its family tried
venv/bin/python tools/prereg.py template | register <spec.json> [--commit]  # freeze a hypothesis's claim, bar and holdout BEFORE testing it (immutable)
venv/bin/python tools/refute.py object|resolve|status <H> ...  # file or answer an objection; open ones BLOCK admission, upheld ones REJECT
venv/bin/python tools/admit.py <H> [--dry-run]    # THE admission gate: deterministic chain, immutable verdict; the only way a hypothesis becomes an edge
venv/bin/python tools/domain_search.py <domain> --snapshot <DS sha> [--panel <sha>] [--grid G] [--report-only]  # counted daily-strategy grid vs its domain benchmark (etf_alloc, cef_discount, crypto_trend): active Sharpe, SPA, DSR, eras, look-ahead
venv/bin/python tools/daily_search.py --snapshot <DS sha> [--grid v1|events|auctions] [--report-only]  # = domain_search etf_alloc (vs the static 60/40)
venv/bin/python tools/cef_search.py --snapshot <DS sha> --panel <CEFNAV sha> [--grid v1|taxloss|banded]  # = domain_search cef_discount (vs the equal-weight CEF universe)
venv/bin/python tools/cef_picks.py <H> [--fresh]  # what a registered CEF hypothesis would hold now (paper tracking; no trials)
venv/bin/python tools/edge_scorecard.py           # the edge hunt at a glance: registered vs admitted, objections, trials per admission
venv/bin/python tools/reevaluate_web.py triage|next|decide  # re-evaluate Findings that predate the gate (market claims first); feeds research_backlog
venv/bin/python tools/ctx.py brief <area> --task ".."  # ≤900-tok orientation packet (best first move)
venv/bin/python tools/ctx.py impact <file|symbol|config.KEY>  # blast radius + ⛔ if it hits the live boundary
venv/bin/python tools/ctx.py can_edit <file>       # edit gate ALLOW/WARN/DENY (exit 0/2/1, scriptable)
venv/bin/python tools/ctx.py usages <symbol>       # all references to a symbol, classified
venv/bin/python tools/ctx.py defs <file>           # symbol outline of one file
venv/bin/python tools/ctx.py events [N]            # the trader's own error/event narrative (redacted)
venv/bin/python tools/ctx.py reverts [area]        # what we already tried & abandoned (mined from git)
venv/bin/python tools/ctx.py tests <area>          # which test files cover an area
```

Machine-readable routing/invariants live in **`context_map.json`** (kept honest by
`tests/test_context_map.py`, which fails CI if it drifts from `config.py`).

## Step 2 — task → where to look (quick table)

| Task | Read (minimal) | Run | Don't touch |
|---|---|---|---|
| Strategy / signals / params | `CLAUDE.md` §, `config.py`, `src/signals/`, `src/strategy/engine.py` | `python sweep.py TICKER` | live trader paths |
| Live trader behavior | `OPERATIONS.md`, `live/trader.py::_on_bar_inner`, `live/CONTEXT.md` | `ctx status` | strategy logic |
| IBKR / brackets / orders | `live/broker.py`, `OPERATIONS.md` | `tools/diagnose_brackets.py` | order logic w/o approval |
| Dashboard / UI | `live/dashboard.py`, `templates/dashboard.html`, `src/analysis/run_window.py` | `ops/dashboard_smoke_test.sh` | `live/state.py` writers |
| Ops / systemd / deploy | `OPERATIONS.md`, `ops/README.md`, `ops/systemd/` | `ctx status` | enabling trader autostart w/o approval |
| DB / schema / data model | `live/state.py::init_db` | `ctx schema` | committing raw `.db` |
| Performance / "is it real" | `RESEARCH_WEB.md` (honest edge) | `ctx perf`, `ctx web --live` | CLAUDE.md headlines (superseded) |
| Research / edge / which params | `RESEARCH_WEB.md` | `ctx web`, `tools/walkforward_eval.py` | trusting holdout-selected sweep numbers (biased) |

(Or just `ctx route "<task>"`.)

## Step 3 — the docs, layered (read only what you're routed to)

- **`AGENT_INDEX.md`** (this) + **`context_map.json`** + **`CONTEXT_KIT.md`** — navigation/router.
  (`AGENT_CONTEXT_PLAN.md` is the *executed* design plan — history, not a router; it still
  names the manifest `context_map.yaml`. Run `ctx docs` for the generated ownership table.)
- **Area context (1 screen each):** `live/CONTEXT.md`, `src/CONTEXT.md`, `ops/README.md`.
- **Deep "why":** `CLAUDE.md` / `AGENTS.md` (strategy/model). **Deep "how it runs":** `OPERATIONS.md` (live/ops).
- **The research base itself:** `README.md` (programs + selected results), `docs/research/README.md`
  (compendium), `CONTRIBUTING.md` (how a study is frozen, counted, recorded, admitted),
  `docs/REFERENCE_ENGINE.md` (the engine as a documented test bench).
- **For an outside reader** (send them here, not through the engine's history):
  `docs/tutorials/` (runnable, offline, checked by `tests/test_tutorials.py`),
  `docs/REPRODUCE.md` (what each study's command needs — committed fixtures, a live fetch or a
  private snapshot — and what a run shows), and the "Find a study by the problem it solves" table
  in `docs/research/README.md`; then `docs/LESSONS.md`, `docs/METHODS.md`, `docs/GLOSSARY.md`.

## Non-negotiable invariants (also asserted in CI)
- **Paper only.** API port **7497**; the live port **7496 must never be used**. `config.LIVE_PAPER_MODE=True`, symbol **TQQQ**.
- **Don't modify live trading/order/strategy logic** without explicit approval — the trader auto-starts from `development`.
- **Never commit** `.env`, raw `*.db`, logs, credentials, or **account IDs**. Push via **SSH**, never to `main`.
- **Heads-up:** the engine's old headline **+35%** is an exit-accounting artifact and the honest confirmed-fill edge is ~flat (`F43`; run `ctx perf`). That is a recorded research result — cite it, don't re-litigate it or quote the old number as live.

## Convention
Prefer a `ctx`/tool call over reading a file for any computable fact, and cite `file:line` so the next agent can jump there.
