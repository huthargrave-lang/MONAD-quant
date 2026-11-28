#!/usr/bin/env python3
"""
trial_ledger — inspect, verify and repair the append-only trial ledger.

The ledger itself (``docs/research/trials/``) is written only by
``src/research/trials.py``; this CLI never writes a trial. It reads, and its one
mutating command (``seal``) closes a run whose process died, under the rules in
``trials.seal``.

  venv/bin/python tools/trial_ledger.py stats                  # trials per family
  venv/bin/python tools/trial_ledger.py verify                 # every shard's invariants
  venv/bin/python tools/trial_ledger.py verify --require-closed --against origin/development
  venv/bin/python tools/trial_ledger.py show TR-20260922T170000Z-ab12cd34
  venv/bin/python tools/trial_ledger.py deflate 'TR-20260922T170000Z-ab12cd34#17'
  venv/bin/python tools/trial_ledger.py seal TR-20260922T170000Z-ab12cd34

``verify`` exits 1 on any violation, so CI can gate on it.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from src.research import trials  # noqa: E402


def _resolve(run: str):
    name = run if run.endswith(".jsonl") else f"{run}.jsonl"
    path = trials.LEDGER_DIR / os.path.basename(name)
    if not path.is_file():
        sys.exit(f"no such run: {path}")
    return path


def cmd_stats(args) -> int:
    counts = trials.family_counts()
    if args.json:
        print(json.dumps(counts, indent=2, sort_keys=True))
        return 0
    if not counts:
        print("ledger is empty")
        return 0
    cols = ("runs", "intents", "ok", "error", "abandoned", "orphans", "invalid_runs")
    width = max(len(f) for f in counts)
    print(f"{'family':<{width}}  " + "  ".join(f"{c:>9}" for c in cols))
    for fam in sorted(counts):
        print(f"{fam:<{width}}  " + "  ".join(f"{counts[fam].get(c, 0):>9}" for c in cols))
    print("\nintents = trials attempted (errors, abandonments and crash orphans included).")
    return 0


def cmd_verify(args) -> int:
    reports = trials.verify_ledger(require_closed=args.require_closed)
    bad = [r for r in reports if not r.ok]
    for r in bad:
        for e in r.errors:
            print(f"FAIL {r.path.name}: {e}")
    history = []
    if args.against:
        history = trials.verify_append_only(args.against)
        for p in history:
            print(f"FAIL history: {p}")
    print(f"{len(reports)} shard(s) checked, {len(bad)} invalid"
          + (f"; append-only vs {args.against}: {len(history)} violation(s)" if args.against else ""))
    return 1 if bad or history else 0


def cmd_show(args) -> int:
    r = trials.verify_shard(_resolve(args.run))
    print(f"run        {r.run_id}\nfamily     {r.family}\nhypothesis {r.hypothesis}")
    print(f"closed     {r.closed} ({r.close_status})\nintents    {r.intents}")
    print(f"outcomes   {json.dumps(r.outcomes, sort_keys=True)}\norphans    {r.orphans}")
    for e in r.errors:
        print(f"FAIL       {e}")
    return 0 if r.ok else 1


def cmd_deflate(args) -> int:
    from src.research.deflation import deflate_candidate
    try:
        d = deflate_candidate(args.candidate)
    except (ValueError, trials.LedgerError) as exc:
        print(f"REFUSED: {exc}")
        return 1
    e, r, m = d.effective, d.result, d.moments
    print(f"candidate   {d.candidate}\nfamily      {d.family}")
    print(f"trials      {d.trials_recorded} recorded, {d.trials_with_returns} with returns, "
          f"{e.n_distinct} distinct")
    print(f"effective N {d.n_trials:.2f}  (clusters {e.n_clusters}, Li-Ji {e.n_li_ji:.2f}, "
          f"+{d.unknown_specs_added} unknown-result specs)")
    print(f"Sharpe      {d.annualized_sharpe:+.3f} annualized over {m.n_obs} days "
          f"(skew {m.skew:+.2f}, kurtosis {m.kurtosis:.2f})")
    print(f"SR0         {d.annualized_sr0:+.3f} annualized: what the best of {d.n_trials:.1f} "
          f"zero-edge tries is expected to show")
    print(f"DSR         {r.dsr:.4f}  = P(true Sharpe > SR0)")
    if m.n_obs < 30:
        print(f"WARNING     only {m.n_obs} daily observations: a DSR this thin is not evidence "
              f"(the admission gate fails anything under 30)")
    return 0


def cmd_seal(args) -> int:
    try:
        print(trials.seal(_resolve(args.run)))
    except trials.LedgerError as exc:
        print(f"REFUSED: {exc}")
        return 1
    return 0


def _member_label(rec) -> str:
    """What a trial tested, from its recorded spec: `class {params}` for a daily strategy."""
    p = (rec.spec or {}).get("params") or {}
    if isinstance(p, dict) and "class" in p:
        return f"{p['class']} " + json.dumps(p.get("params"), sort_keys=True, separators=(",", ":"))
    return json.dumps(p, sort_keys=True, separators=(",", ":"))[:80]


def by_key_members(members) -> set:
    return {m.key for m in members}


def _no_active_variance(active, scale: float) -> bool:
    """True when the active series is constant up to rounding (a member equal to the
    benchmark, or offset from it by a constant): its Sharpe is then meaningless. Measured
    against ``scale``, the benchmark's own volatility, because the float noise left by
    summing the same returns in another order is ~1e-18 whatever the active mean is."""
    sd = float(active.std(ddof=1))
    return not sd > 1e-9 * max(float(scale), 1e-12)     # a NaN (under two sessions) is flat too


def _diagnostic(run_id: str, cache: dict) -> str | None:
    """The diagnostic a run's run_open records ('diagnostic: leave out convertibles',
    'diagnostic: weights'), or None. A diagnostic changes what is measured (the universe, the
    weights), so it is judged only against the benchmark run of the same diagnostic. The other
    roles measure the same thing: 'reference', 'cost_stress' (its cost multiple is checked
    separately) and 'beta-exposure control: exact replay of ...', which tools/domain_search.py
    latest() itself picks as a benchmark when it is the newest."""
    if run_id not in cache:
        with open(trials.LEDGER_DIR / f"{run_id}.jsonl", encoding="utf-8") as fh:
            role = (json.loads(fh.readline()).get("context") or {}).get("role")
        cache[run_id] = str(role) if role is not None and str(role).startswith("diagnostic") else None
    return cache[run_id]


def _verdict_series(reference_family: str) -> str:
    """'' when the benchmark's domain is judged on the plain active series (the default),
    else what it is judged on, e.g. '-vol_matched' (src/research/daily_domains.py)."""
    try:
        from src.research.daily_domains import DOMAINS
        from src.research.daily_trials import family_name
    except ImportError:
        return ""
    for name, domain in DOMAINS.items():
        try:
            if family_name(name, reference=True) != reference_family:
                continue
        except KeyError:
            continue
        if (domain.primary, domain.sign) != ("active", 1):
            return ("-" if domain.sign < 0 else "") + domain.primary
    return ""


def cmd_relative(args) -> int:
    """Judge recorded search trials against a recorded benchmark trial from the ledger alone.

    The statistics a daily search is judged by (``src/research/allocation_stats.py``): each
    member's active series (member minus benchmark, session by session), Hansen's SPA over
    all of them at the standard mean block lengths, and the active DSR of the best member,
    with N = effective active series + the declared prior search. Only committed return
    series are read, so a clone without the private price snapshot can re-check a verdict.
    """
    from src.research import allocation_stats as stats
    from src.research.daily_trials import stored_returns

    everything = list(trials.iter_trials())
    by_key = {r.key: r for r in everything}
    ref = by_key.get(args.reference)
    if ref is None:
        print(f"REFUSED: no trial {args.reference!r} in the ledger")
        return 1
    members, tried = [], []
    for item in args.members:
        found = ([by_key[item]] if item in by_key else
                 [r for r in everything if r.run_id == item])
        found = [r for r in found if r.key != ref.key]      # the benchmark is never its own member
        if not found:
            print(f"REFUSED: {item!r} names no trial or run in the ledger other than the benchmark")
            return 1
        tried += found
        members += [r for r in found if r.status == "ok"]
    members = list({r.key: r for r in members}.values())
    import re as _re
    if not _re.fullmatch(r".+_reference\.v\d+", ref.family):
        print(f"REFUSED: {ref.key} ({ref.family}) is not a trial of a recorded *_reference family, "
              "so it is not a benchmark")
        return 1
    # Comparable only on the benchmark's own terms (tools/domain_search.py report(): same cost
    # multiple, snapshot, NAV panel and window), and only against the members' own reference.
    # Every trial given is checked, whatever its status, since a failed one still counts in N.
    def terms(rec):
        spec = rec.spec or {}
        data = spec.get("data") or {}
        return ((spec.get("params") or {}).get("cost_multiple"),
                tuple(data.get(k) for k in ("snapshot", "nav_panel", "start", "end")))
    other = [r.key for r in tried if terms(r) != terms(ref)]
    if other:
        print("REFUSED: these trials ran at another cost multiple or on other data than the "
              "benchmark, so they are not comparable: " + ", ".join(other))
        return 1
    foreign = sorted({r.family for r in tried
                      if _re.subn(r"\.v(\d+)$", r"_reference.v\1", r.family) != (ref.family, 1)})
    if foreign:
        print(f"REFUSED: {ref.key} ({ref.family}) is not the recorded benchmark of "
              + ", ".join(foreign))
        return 1
    # A diagnostic is judged only against the benchmark run of the same diagnostic (a
    # leave-one-out benchmark shares the grid's terms but not its universe), and never stands
    # in for the domain's benchmark; each run's run_open records whether it is one.
    diagnostics = {}
    wanted = _diagnostic(ref.run_id, diagnostics)
    unpaired = sorted({r.run_id for r in tried if _diagnostic(r.run_id, diagnostics) != wanted})
    if unpaired:
        print(f"REFUSED: {ref.key}'s run is " + (f"the {wanted!r} diagnostic" if wanted else
                                                 "not a diagnostic")
              + ", and a diagnostic is judged only against the benchmark of the same diagnostic: "
              + ", ".join(f"{run} ({_diagnostic(run, diagnostics) or 'not a diagnostic'})"
                          for run in unpaired))
        return 1
    # A point re-run later supersedes its earlier runs: report() keeps the latest ok trial per
    # point (its label) on the same terms. A later run elsewhere in the ledger is named.
    point = lambda r: (r.family, _member_label(r), terms(r))
    latest = {}
    for r in sorted(members, key=lambda r: (r.run_id, r.key)):
        latest[point(r)] = r
    superseded = len(members) - len(latest)
    dropped = {r.key for r in members} - {r.key for r in latest.values()}
    members = list(latest.values())
    later = sorted({o.key for m in members for o in everything
                    if o.status == "ok" and o.run_id > m.run_id and o.key not in by_key_members(members)
                    and point(o) == point(m) and _diagnostic(o.run_id, diagnostics) == wanted})
    # A spec that only ever errored or was abandoned is a result nobody saw: it still counts
    # toward the DSR's N, as in tools/domain_search.py report() (never the benchmark's own).
    unknown = ({r.spec_hash for r in tried if r.status != "ok"}
               - {r.spec_hash for r in tried if r.status == "ok"} - {ref.spec_hash})
    series = trials.load_returns(members + [ref])
    if ref.key not in series:
        print(f"REFUSED: the benchmark {ref.key} has no committed return series")
        return 1
    bench = stored_returns(series[ref.key])
    active, missing, misaligned = {}, [], []
    for rec in members:
        if rec.key not in series:
            missing.append(rec.key)
            continue
        s = stored_returns(series[rec.key])
        if not s.index.equals(bench.index):
            misaligned.append(rec.key)
            continue
        active[rec.key] = stats.active_series(s, bench)
    if misaligned:
        print("REFUSED: these trials were scored on other sessions than the benchmark (a different "
              "window or data set), so they are not comparable: " + ", ".join(misaligned))
        return 1
    if not active:
        print("REFUSED: no member has a committed return series")
        return 1
    # A member equal to the benchmark up to a constant has no active variance: its Sharpe is
    # rounding noise, so it is left out of every statistic (as an exactly flat one already is).
    flat = sorted(k for k, a in active.items() if _no_active_variance(a, bench.std(ddof=1)))
    if args.candidate in flat or len(flat) == len(active):
        print(f"REFUSED: {args.candidate if args.candidate in flat else 'every member'} differs "
              "from the benchmark by a constant (no active variance), so there is nothing to test")
        return 1
    active = {k: a for k, a in active.items() if k not in flat}
    prior, prior_note = args.prior, "given"
    if prior is None:
        # The prior search each run declared when its grid was frozen, from its run_open row:
        # every run given, whether or not its members have a series or variance.
        declared = {}
        for run_id in sorted({r.run_id for r in tried}):
            with open(trials.LEDGER_DIR / f"{run_id}.jsonl", encoding="utf-8") as fh:
                ctx = (json.loads(fh.readline()).get("context") or {})
            if isinstance(ctx.get("prior_search_trials"), int):
                declared[run_id] = ctx["prior_search_trials"]
        if declared:
            latest = max(declared)
            prior, prior_note = declared[latest], f"recorded in {latest}'s run_open"
        else:
            prior, prior_note = 0, "none recorded in these runs and none given (--prior)"
    verdict_series = _verdict_series(ref.family)
    sharpe = {k: stats.annualized_sharpe(a) for k, a in active.items()}
    best = max(sharpe, key=sharpe.get)
    if args.candidate:
        if args.candidate not in active:
            print(f"REFUSED: the candidate {args.candidate!r} is not a member with a series"
                  + (" (a later run of the same point superseded it)" if args.candidate in dropped else ""))
            return 1
        best = args.candidate
    runs = sorted({by_key[k].run_id for k in active})
    print(f"benchmark   {ref.key}  ({ref.family})")
    if verdict_series:
        print(f"NOTE        this family is judged on the {verdict_series} series "
              f"(src/research/daily_domains.py); the figures below are the plain active series, "
              f"not its verdict")
    print(f"members     {len(active)} trial(s) from {len(runs)} run(s), {len(bench)} sessions "
          f"{bench.index[0]:%Y-%m-%d}..{bench.index[-1]:%Y-%m-%d}"
          + (f"; {len(missing)} without a committed series left out" if missing else "")
          + (f"; {superseded} superseded re-run(s) of the same point left out" if superseded else ""))
    if later:
        print("NOTE        later runs of these points exist in the ledger and were not given: "
              + ", ".join(later))
    if flat:
        print("NOTE        left out as equal to the benchmark up to a constant (no active "
              "variance): " + ", ".join(flat))
    if args.all:
        for k in sorted(active, key=lambda k: -sharpe[k]):
            print(f"  {sharpe[k]:+6.2f}  {active[k].mean() * stats.PERIODS_PER_YEAR:+7.2%}/yr  {k}  "
                  f"{_member_label(by_key[k])}")
    role = "candidate " if args.candidate else "best      "
    print(f"{role}  {best}  active Sharpe {sharpe[best]:+.2f}  ({_member_label(by_key[best])})")
    spa = stats.familywise(active, best)
    print("SPA         family p " + " / ".join(f"{t['spa_pvalue']:.2f}" for t in spa)
          + " at mean blocks " + " / ".join(str(t["mean_block"]) for t in spa) + " sessions"
          + ("; candidate p " + " / ".join(f"{t['candidate_pvalue']:.4f}" for t in spa)
             if args.candidate else ""))
    print(f"prior       {prior} ({prior_note})")
    d = stats.deflate_active(active, best, calendar=bench.index, prior_trials=prior,
                             unknown_specs=len(unknown))
    print(f"active DSR  {d.dsr:.4f}  (SR0 {d.sr0_ann:.2f}; N {d.n_trials:.1f} = {d.n_effective:.1f} "
          f"effective + {d.prior_trials} declared prior + {d.unknown_specs} unknown-result)")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("stats", help="trials attempted per family")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_stats)
    v = sub.add_parser("verify", help="check shard invariants (and history with --against)")
    v.add_argument("--require-closed", action="store_true",
                   help="an unclosed run is a violation (use in CI: committed runs must be closed)")
    v.add_argument("--against", metavar="REF",
                   help="also check nothing present at merge-base(HEAD, REF) was edited or removed")
    v.set_defaults(fn=cmd_verify)
    sh = sub.add_parser("show", help="summarise one run")
    sh.add_argument("run")
    sh.set_defaults(fn=cmd_show)
    de = sub.add_parser("deflate", help="Deflated Sharpe of one trial against its whole family")
    de.add_argument("candidate", help="<run_id>#<trial>")
    de.set_defaults(fn=cmd_deflate)
    se = sub.add_parser("seal", help="close a run whose process died")
    se.add_argument("run")
    se.set_defaults(fn=cmd_seal)
    re_ = sub.add_parser("relative", help="judge recorded search trials against a recorded "
                         "benchmark trial: active Sharpe, familywise SPA, active DSR")
    re_.add_argument("reference", help="the benchmark trial, <run_id>#<trial>")
    re_.add_argument("members", nargs="+", help="search runs (every ok trial) or single trials")
    re_.add_argument("--prior", type=int, default=None,
                     help="prior search to add to the DSR's N (default: what the runs' run_open "
                          "rows declared, prior_search_trials)")
    re_.add_argument("--all", action="store_true", help="also list every member's active Sharpe")
    re_.add_argument("--candidate", metavar="RUN#TRIAL",
                     help="judge this member (a registered hypothesis) instead of the best one")
    re_.set_defaults(fn=cmd_relative)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
