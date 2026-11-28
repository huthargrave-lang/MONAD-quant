"""Validated on-disk caches for the market-data research labs.

WHY THIS EXISTS
---------------
Every market-data lab in `tools/` memoises its price panel to a `/tmp` CSV with the
same shape::

    if os.path.exists(CACHE):
        return pd.read_csv(CACHE, index_col=0, parse_dates=True)
    raw = yf.download(...)
    px = raw["Close"][UNIV].dropna(how="all")
    px.to_csv(CACHE)          # <-- unconditional
    return px

That is a **self-perpetuating poison trap** on any host without market-data access.
`yfinance` does not raise when the fetch is blocked — it returns an *empty* frame. So
the lab writes a header-only CSV, and every later run takes the `os.path.exists`
branch and trusts it forever. Observed here, byte for byte::

    $ cat /tmp/mr_daily_close.csv
    ,DIA,GLD,HYG,IEF,IWM,QQQ,SPY,TLT,XLB,XLE,XLF,XLI,XLK,XLP,XLU,XLV,XLY   # 69 bytes, 0 rows

The failure then surfaces far from its cause, as an arithmetic accident on an empty
frame — `IndexError: index -1 is out of bounds for axis 0 with size 0` deep inside a
statistics routine — which tells the reader nothing about what actually went wrong.
Deleting the stub is the entire fix, and nothing in the traceback suggests it.

This matters more than a normal ergonomics bug because of what depends on it. No
`.csv` appears in any of this repo's visible commits (the checkout is shallow, so
that is "none visible", not provably "none ever") and `.gitignore` blanket-ignores
`*.csv`. Every market-data figure in the research web therefore rests on an
uncommitted `/tmp` file, and a reader attempting to reproduce one on a fresh
network-restricted checkout hits this trap first.

WHAT THIS MODULE GUARANTEES
---------------------------
1. A cache is **never written unless it validates** — an empty or truncated fetch
   raises instead of poisoning the path for every future run.
2. A cache that is already poisoned is **detected on read**, and the error names the
   file and the one-line remedy instead of failing later as bad arithmetic.
3. Writes are **atomic** (temp file + `os.replace`), so an interrupted run cannot
   leave a half-written panel that validates on shape but is wrong.

Deliberately NOT handled: staleness and provenance. This module cannot tell you
whether a valid-looking panel came from the vendor you think, on the date you think.
That needs the frozen-fixture + SHA-256 manifest discipline the SEC labs already use
(D13/F63), which is a different and larger job.
"""
from __future__ import annotations

import os
import tempfile
from typing import Callable, Optional, Sequence


class MarketDataError(RuntimeError):
    """Base: the labs could not obtain a usable price panel."""


class EmptyFetchError(MarketDataError):
    """A fetch returned nothing usable — almost always no network access.

    Raised INSTEAD of writing the result, so the cache path stays clean.
    """


class PoisonedCacheError(MarketDataError):
    """The cache file on disk is a stub, written by an earlier failed fetch."""


def missing_artifacts(specs) -> list:
    """Which required committed artifacts are absent.

    `specs` is a sequence of (path, description, declared_sha256_or_None).

    Exists because a study that needs several fixtures otherwise dies on the FIRST
    one with a bare `FileNotFoundError`, so the maintainer discovers the gap one
    file per run. Reporting all of them at once turns four rounds of whack-a-mole
    into one message.
    """
    return [(p, what, sha) for p, what, sha in specs if not os.path.exists(p)]


def format_missing_artifacts(missing, *, repo_relative_to: Optional[str] = None) -> str:
    """A message naming every absent artifact and its declared hash.

    The declared SHA-256 matters: it means a regenerated file can be VERIFIED
    against what the study originally consumed, so these are recoverable-if-refetched
    rather than lost.
    """
    lines = ["missing {} required research artifact(s):".format(len(missing))]
    for path, what, sha in missing:
        shown = path
        if repo_relative_to and path.startswith(repo_relative_to):
            shown = path[len(repo_relative_to):].lstrip("/")
        lines.append("  - {}  ({})".format(shown, what))
        if sha:
            lines.append("      declared sha256: {}".format(sha))
    lines.append("")
    lines.append(
        "These are fixtures the study expected in the repository, not caches, and they were never committed: they cannot be regenerated "
        "offline, and no private-store export holds them. A blanket `*.csv` rule in .gitignore silently dropped them when "
        "they were first added (`git add` on an ignored path is a no-op); the rule "
        "now has an exception for docs/research/data/*.csv, so re-adding them "
        "works. Each declared sha256 is the one the study recorded for that input (for the gap study: the raw source "
        "panel it was derived from), so a refetched source can be checked; the derived file's own hash was not recorded."
    )
    return "\n".join(lines)


def fail_cleanly(exc: BaseException) -> "None":
    """Report a MarketDataError as an actionable message and exit 2.

    A missing or poisoned panel is an ENVIRONMENT problem, not a defect in the
    study. Before this existed, only `tips_sleeve_study` said so; every other lab
    surfaced it as an unrelated `IndexError`/`ZeroDivisionError` on an empty frame,
    or exited 0 having silently done nothing.
    """
    import sys

    # An input the checkout lacks is not a price-data problem; say which it is.
    lead = ("this study's inputs are not in this checkout — it cannot run."
            if isinstance(exc, MissingInputError) else "no usable price data — this study cannot run.")
    print("{}\n\n{}".format(lead, exc), file=sys.stderr)
    raise SystemExit(2)


def describe_frame(frame) -> str:
    """Shape summary that works for an empty frame (where `.index[-1]` explodes)."""
    try:
        rows, cols = frame.shape
    except Exception:
        return "<unreadable frame>"
    if rows == 0:
        return "0 rows x {} cols (header only)".format(cols)
    return "{} rows x {} cols, {} .. {}".format(
        rows, cols, frame.index[0], frame.index[-1])


def validate_frame(frame,
                   *,
                   min_rows: int,
                   required_cols: Optional[Sequence[str]] = None,
                   source: str,
                   error: type = MarketDataError) -> None:
    """Raise `error` unless `frame` is a usable price panel.

    `min_rows` is a floor, not a guess: pass something a real panel comfortably
    clears (a few hundred daily bars) so a partial fetch is caught too, not just a
    completely empty one.
    """
    if frame is None:
        raise error("{}: no data at all (None)".format(source))
    rows = getattr(frame, "shape", (0, 0))[0]
    if rows < min_rows:
        raise error(
            "{}: only {} rows, need >= {} — {}".format(
                source, rows, min_rows, describe_frame(frame)))
    if required_cols:
        missing = [c for c in required_cols if c not in frame.columns]
        if missing:
            raise error("{}: missing columns {}".format(source, missing))
        empty = [c for c in required_cols if frame[c].notna().sum() < min_rows]
        if empty:
            raise error(
                "{}: columns present but empty/short: {}".format(source, empty))


def write_frame_atomic(frame, path: str) -> None:
    """Write to a temp file in the same directory, then rename over `path`.

    A crash mid-write leaves the temp file, never a truncated cache.
    """
    directory = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(directory, exist_ok=True)
    handle, tmp = tempfile.mkstemp(
        prefix=os.path.basename(path) + ".", suffix=".tmp", dir=directory)
    os.close(handle)
    try:
        frame.to_csv(tmp)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def load_cached_frame(path: str,
                      fetch: Callable[[], object],
                      *,
                      min_rows: int,
                      required_cols: Optional[Sequence[str]] = None,
                      label: Optional[str] = None,
                      read_csv: Optional[Callable[[str], object]] = None):
    """Return a validated price panel, from `path` if usable else by calling `fetch`.

    On a cache miss the fetched frame is validated BEFORE it is written, so a
    blocked or partial fetch raises `EmptyFetchError` and leaves no stub behind.
    On a cache hit an unusable file raises `PoisonedCacheError` naming the remedy.
    """
    label = label or os.path.basename(path)

    if os.path.exists(path):
        if read_csv is None:
            import pandas as pd

            def read_csv(p):  # noqa: E306 - tiny local default
                return pd.read_csv(p, index_col=0, parse_dates=True)
        try:
            cached = read_csv(path)
        except Exception as exc:
            raise PoisonedCacheError(
                "{}: cache at {} is unreadable ({}). Delete it and re-run with "
                "market-data access:\n    rm {}".format(label, path, exc, path)
            ) from exc
        try:
            validate_frame(cached, min_rows=min_rows, required_cols=required_cols,
                           source="{} cache {}".format(label, path),
                           error=PoisonedCacheError)
        except PoisonedCacheError as exc:
            raise PoisonedCacheError(
                "{}\n\nThis is a POISONED CACHE: an earlier run fetched no data "
                "(usually no network access) and wrote the empty result here, and "
                "every run since has trusted it. Nothing downstream is wrong — "
                "delete the stub and re-run with market-data access:\n"
                "    rm {}".format(exc, path)
            ) from None
        return cached

    fetched = call_fetch(fetch, label)
    validate_frame(fetched, min_rows=min_rows, required_cols=required_cols,
                   source="{} fetch".format(label), error=EmptyFetchError)
    write_frame_atomic(fetched, path)
    return fetched


# ── Entry-point guard (2026-11-28 reproduction audit) ─────────────────────────
# REPRO-00 made a blocked fetch raise instead of poisoning the cache. The audit for
# docs/REPRODUCE.md then ran every market-data study's entry point offline from a clean
# clone: 3 printed `fail_cleanly`'s actionable message, 12 ended in a raw traceback —
# nine `EmptyFetchError`s that no entry point caught, two network errors raised *inside*
# a fetch (which `load_cached_frame` passed through unconverted), and one
# `FileNotFoundError` for an input that was never committed. The three pieces below close
# those paths; `tests/test_repro_entry_points.py` sweeps the entry points so a new study
# cannot reopen them.


class FetchFailedError(MarketDataError):
    """The fetch itself raised: no route to the provider, a refused host, or a missing client.

    Distinct from `EmptyFetchError` (the fetch returned, but with nothing usable). Either
    way nothing is cached.
    """


class MissingInputError(MarketDataError):
    """A study input that the repository does not hold — a private export, a sweep cache."""


def _provider_failure(exc: BaseException) -> bool:
    """Did the fetch fail to *reach* its data, rather than mishandle what came back?

    Transport failures are OSErrors (refused or reset connections, DNS, TLS, timeouts,
    urllib's URLError, curl_cffi's errors); yfinance raises its own errors for a symbol it
    cannot price or a rate limit. Anything else — a KeyError on a renamed column, a bug in
    the parsing code — is a defect and must keep its traceback.
    """
    if isinstance(exc, OSError):
        return True
    return (type(exc).__module__ or "").split(".")[0] == "yfinance"


def call_fetch(fetch: Callable[[], object], label: str):
    """Call `fetch`; a failure to reach the data becomes FetchFailedError.

    For labs that fetch outside `load_cached_frame` (two panels from one download,
    for example) but still want the same clean exit. A missing client library becomes
    the install hint; any other exception propagates unchanged.
    """
    try:
        return fetch()
    except MarketDataError:
        raise
    except ImportError as exc:
        raise FetchFailedError(
            "{} fetch: a required package is not installed ({}). Install the research "
            "environment and re-run:\n    pip install -r requirements.txt -r "
            "requirements-dev.txt".format(label, exc)) from exc
    except Exception as exc:  # noqa: BLE001 — narrowed just below
        if not _provider_failure(exc):
            raise
        raise FetchFailedError(
            "{} fetch failed: {}: {}\n\nThe data provider could not be reached or "
            "refused the request — usually no network access, or the host is not "
            "allowed. Nothing was cached; re-run with market-data access.".format(
                label, type(exc).__name__, str(exc).strip().splitlines()[0][:300]
                if str(exc).strip() else "")) from exc


def require_inputs(specs, *, study: str) -> None:
    """Raise `MissingInputError` naming every absent `(path, description)` at once.

    For inputs that were never committed (unlike `missing_artifacts`, whose message is
    about fixtures dropped by a `.gitignore` rule): the study cannot be re-run from a
    clone, and the message says so instead of a bare `FileNotFoundError`.
    """
    missing = [(path, what) for path, what in specs if not os.path.exists(path)]
    if not missing:
        return
    lines = ["{} needs {} input(s) that are not in this checkout:".format(
        study, len(missing))]
    lines += ["  - {}  ({})".format(path, what) for path, what in missing]
    lines += ["", "They are not committed to the repository, so this study cannot be "
              "re-run from a clone; its committed writeup and research-web nodes are "
              "the record. docs/REPRODUCE.md lists what each study needs."]
    raise MissingInputError("\n".join(lines))


def _snapshot_error():
    """`SnapshotUnavailableError` when the research package is importable; else nothing to catch."""
    try:
        from src.research.data_store import SnapshotUnavailableError
    except ImportError:
        return ()
    return SnapshotUnavailableError


def run_guarded(main: Callable[..., object], *args, **kwargs):
    """Call a study's entry point; data the checkout cannot supply exits 2 with the reason.

    Use as the whole `__main__` block::

        if __name__ == "__main__":
            import data_cache
            raise SystemExit(data_cache.run_guarded(main))

    A `MarketDataError` (no usable price data, a poisoned cache, an input never committed)
    goes through `fail_cleanly`. A `SnapshotUnavailableError` (a private data set absent from
    local_research_data/, or bytes that do not hash to their name) prints the store's own
    message, which names the restore command, as `tools/domain_search.py` does; until
    2026-11-28 eight study tools ended there in a raw traceback. Any other exception,
    including every other `SnapshotError` (an invalid universe, a non-finite value), is a
    defect and propagates with its traceback.
    """
    import sys

    snapshot_error = _snapshot_error()
    try:
        return main(*args, **kwargs)
    except MarketDataError as exc:
        fail_cleanly(exc)
    except snapshot_error as exc:
        print("this run could not load its data:\n\n{}".format(exc), file=sys.stderr)
        raise SystemExit(2)
