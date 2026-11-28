"""A study that cannot get its data must say so — exit 2 with the remedy, not a traceback.

The 2026-11-28 reproduction audit (docs/REPRODUCE.md; handoff in
docs/research/reviews/2026-11-28-overnight-handoff.md) ran every market-data study's entry
point offline from a clean clone, with an empty private /tmp. REPRO-00 had already made a
blocked fetch raise instead of poisoning the cache, but of the fifteen market-data entry points
first run, only 3 turned that into `data_cache.fail_cleanly`'s actionable exit-2 message (a
sixteenth, `ballast_blend_study`, was found later by the sweep below). The other 12 ended in a
raw traceback that reads like a defect in the study:

* nine let `data_cache.EmptyFetchError` escape `main()`;
* two raised a network error *inside* their fetch callback, which `load_cached_frame` passed
  through unconverted (`bond_ladder_study`, `correlation_regime_study`);
* one opened an input that was never committed (`live_backtest_reconciliation_study`).

Two read-only commands also reported success on nothing: `corporate_action_outcome_lab.py
coverage` printed "0 of 12 roles resolved" with exit 0 when no download reached Yahoo, and
`edgar_ledger.py verify` printed "0 problem(s)" for a ledger directory that does not exist.

The tests below pin the fix in both directions: the helpers behave as documented, every entry
point that consumes a `data_cache` loader routes its `__main__` through `run_guarded` (static
sweep, with a non-vacuity floor), and each such entry point, run with its fetches forced to
fail, exits 2 without a traceback (behavioral, network-independent: yfinance and HTTP reads are
disabled inside the subprocess, and caches on the machine are bypassed).
"""
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))

import data_cache  # noqa: E402

try:
    import pandas  # noqa: F401
    HAVE_PANDAS = True
except ImportError:  # the lean Pi venv
    HAVE_PANDAS = False


class FetchThatRaisesIsMissingDataTests(unittest.TestCase):
    def _load(self, fetch):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "panel.csv")
            try:
                data_cache.load_cached_frame(path, fetch, min_rows=10, label="probe")
            finally:
                self.assertFalse(os.path.exists(path), "a failed fetch wrote a cache")

    def test_a_network_error_inside_the_fetch_becomes_a_market_data_error(self):
        def fetch():
            raise ConnectionError("Failed to connect to server")
        with self.assertRaises(data_cache.FetchFailedError) as ctx:
            self._load(fetch)
        self.assertIsInstance(ctx.exception, data_cache.MarketDataError)
        self.assertIn("probe fetch failed: ConnectionError", str(ctx.exception))
        self.assertIn("Nothing was cached", str(ctx.exception))

    def test_a_missing_client_library_names_the_install_command(self):
        def fetch():
            raise ModuleNotFoundError("No module named 'yfinance'")
        with self.assertRaises(data_cache.FetchFailedError) as ctx:
            self._load(fetch)
        self.assertIn("pip install -r requirements.txt", str(ctx.exception))

    def test_an_empty_fetch_is_still_an_empty_fetch(self):
        with self.assertRaises(data_cache.EmptyFetchError):
            self._load(lambda: None)


class RunGuardedTests(unittest.TestCase):
    def test_the_return_value_passes_through(self):
        self.assertEqual(data_cache.run_guarded(lambda x: x + 1, 41), 42)

    def test_missing_data_exits_2_with_the_message(self):
        def main():
            raise data_cache.EmptyFetchError("probe fetch: only 0 rows")
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as ctx:
            data_cache.run_guarded(main)
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("no usable price data", err.getvalue())
        self.assertIn("probe fetch: only 0 rows", err.getvalue())

    def test_a_real_defect_still_raises(self):
        def main():
            raise ValueError("a bug, not missing data")
        with self.assertRaises(ValueError):
            data_cache.run_guarded(main)


class RequireInputsTests(unittest.TestCase):
    def test_every_missing_input_is_named_at_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            present = os.path.join(tmp, "here.csv")
            Path(present).write_text("x\n")
            with self.assertRaises(data_cache.MissingInputError) as ctx:
                data_cache.require_inputs(
                    [(present, "a present file"),
                     (os.path.join(tmp, "a.jsonl"), "first absent"),
                     (os.path.join(tmp, "b.csv"), "second absent")],
                    study="probe study")
        message = str(ctx.exception)
        self.assertIn("probe study needs 2 input(s)", message)
        self.assertIn("first absent", message)
        self.assertIn("second absent", message)
        self.assertNotIn("a present file", message)
        self.assertIn("docs/REPRODUCE.md", message)

    def test_nothing_happens_when_all_inputs_exist(self):
        with tempfile.NamedTemporaryFile() as handle:
            self.assertIsNone(data_cache.require_inputs([(handle.name, "x")], study="s"))


def _loader_modules():
    """Tools that fetch through `data_cache.load_cached_frame` themselves."""
    return {p.stem for p in TOOLS.glob("*.py")
            if "data_cache.load_cached_frame(" in p.read_text(encoding="utf-8", errors="ignore")}


#: `data_cache.<name>` used as code — not the file name `data_cache.py` in prose.
USES_DATA_CACHE = re.compile(r"\bdata_cache\.(?!py\b)[A-Za-z_]")


def _entry_points():
    """Every tool with a __main__ block that uses data_cache or imports a loader module."""
    loaders = _loader_modules()
    imports = re.compile(r"^\s*(?:import|from)\s+(" + "|".join(sorted(loaders)) + r")\b", re.M)
    found = {}
    for path in sorted(TOOLS.glob("*.py")):
        if path.name == "data_cache.py":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if 'if __name__ == "__main__"' not in text:
            continue
        if USES_DATA_CACHE.search(text) or (loaders and imports.search(text)):
            found[path.name] = text
    return found


class EveryDataConsumingEntryPointIsGuardedTests(unittest.TestCase):
    def test_the_sweep_finds_the_audited_entry_points(self):
        found = _entry_points()
        self.assertGreaterEqual(len(found), 15, sorted(found))
        for name in ("power_study_6040.py", "bond_ladder_study.py", "static_product_study.py",
                     "live_backtest_reconciliation_study.py", "overnight_gap_risk_study.py"):
            self.assertIn(name, found)

    def test_each_routes_missing_data_to_a_clean_exit(self):
        unguarded = [name for name, text in _entry_points().items()
                     if "run_guarded(" not in text and "fail_cleanly(" not in text]
        self.assertEqual(
            unguarded, [],
            "these entry points use a data_cache loader but would end in a raw traceback "
            "when their data is unavailable; end them with `data_cache.run_guarded(main)`: "
            "{}".format(unguarded))


#: Entry points the behavioral test runs with forced-offline fetches, and their argv.
#: Excluded, each for a stated reason:
#:   overnight_gap_risk_study.py — reads its own sha-pinned /tmp caches before any
#:     data_cache loader, so on a machine that has them it would run the full study;
#:   index_membership_event_pilot.py — fetches through yfinance directly (covered by the
#:     static sweep and by the forced-offline yfinance stub only if it ran; not needed);
#:   live_backtest_reconciliation_study.py — reads data/cache and a Pi export directly;
#:     where those exist it runs the full study. Its preflight is unit-tested above.
BEHAVIORAL_ARGV = {"mr_daily_lab.py": ["gonogo"]}
BEHAVIORAL_EXCLUDED = {"overnight_gap_risk_study.py", "index_membership_event_pilot.py",
                       "live_backtest_reconciliation_study.py"}

_OFFLINE_BOOTSTRAP = r"""
import os, runpy, sys, tempfile
tools, script = sys.argv[1], sys.argv[2]
sys.argv = [script] + sys.argv[3:]
sys.path.insert(0, tools)

def _offline(*args, **kwargs):
    raise ConnectionError("network disabled by tests/test_repro_entry_points.py")

import pandas

class _OfflineTicker:
    # Offline, yfinance's Ticker(...).history() raises a connection error ...
    def __init__(self, *args, **kwargs):
        pass
    def history(self, *args, **kwargs):
        _offline()

try:
    import yfinance
    # ... while yfinance.download() prints "Failed download" and returns an empty frame.
    yfinance.download = lambda *args, **kwargs: pandas.DataFrame()
    yfinance.Ticker = _OfflineTicker
except ImportError:
    pass
_read_csv = pandas.read_csv
def _no_http_read_csv(source, *args, **kwargs):
    if str(source).startswith(("http://", "https://")):
        _offline()
    return _read_csv(source, *args, **kwargs)
pandas.read_csv = _no_http_read_csv

import data_cache
_real_load = data_cache.load_cached_frame
_scratch = tempfile.mkdtemp()
def _bypass_machine_caches(path, fetch, **kwargs):
    # A cache on this machine must not let the study run for real: always fetch, into a
    # path that does not exist, through the real validated loader.
    return _real_load(os.path.join(_scratch, os.path.basename(path)), fetch, **kwargs)
data_cache.load_cached_frame = _bypass_machine_caches
runpy.run_path(script, run_name="__main__")
"""


@unittest.skipUnless(HAVE_PANDAS, "the market-data studies need pandas")
class EntryPointsExitCleanlyWhenOfflineTests(unittest.TestCase):
    def test_each_exits_2_without_a_traceback(self):
        names = sorted(set(_entry_points()) - BEHAVIORAL_EXCLUDED)
        self.assertGreaterEqual(len(names), 12, names)
        for name in names:
            with self.subTest(entry_point=name):
                proc = subprocess.run(
                    [sys.executable, "-c", _OFFLINE_BOOTSTRAP, str(TOOLS), str(TOOLS / name)]
                    + BEHAVIORAL_ARGV.get(name, []),
                    cwd=ROOT, capture_output=True, text=True, timeout=180,
                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
                self.assertEqual(proc.returncode, 2, proc.stderr[-2000:])
                self.assertIn("no usable price data", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr, proc.stderr[-2000:])


class CoverageAuditRefusesAFetchThatReachedNothingTests(unittest.TestCase):
    @staticmethod
    def _result(rows):
        attempt = {"symbol": "SGEN", "rows": rows, "error": None if rows else
                   "ConnectionError: Failed to connect"}
        query = {"role": "subject_pre_effective", "required_session": "2023-12-13",
                 "resolved": bool(rows), "selected_symbol": "SGEN" if rows else None,
                 "attempts": [attempt]}
        action = {"logical_action_id": "cash-merger:SGEN:2023-12-14", "event_symbol": "SGEN",
                  "action_type": "cash_merger", "roles_required": 1,
                  "roles_resolved": int(bool(rows)), "complete": bool(rows),
                  "queries": [query]}
        return {"actions": [action], "required_price_roles": 1,
                "resolved_price_roles": int(bool(rows))}

    def _run(self, rows):
        import corporate_action_outcome_lab as cal
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(cal, "audit_provider_coverage", return_value=self._result(rows)), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cal.main(["coverage", "--summary-only"])
        return code, out.getvalue(), err.getvalue()

    def test_all_attempts_empty_is_refused(self):
        code, out, err = self._run(rows=0)
        self.assertEqual(code, 2)
        self.assertEqual(out, "", "a failed fetch must not print a coverage result")
        self.assertIn("not a coverage result", err)
        self.assertIn("ConnectionError", err)

    def test_a_fetch_that_reached_data_still_reports(self):
        code, out, _ = self._run(rows=5)
        self.assertEqual(code, 0)
        self.assertIn('"resolved_price_roles": 1', out)


class LedgerVerifySaysWhenThereIsNothingToVerifyTests(unittest.TestCase):
    def test_a_missing_ledger_directory_is_spoken_not_passed_silently(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, str(TOOLS / "edgar_ledger.py"),
                 "--ledger", os.path.join(tmp, "absent"), "verify"],
                cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, "the exit code is deliberately unchanged")
        self.assertIn("no rows were verified", proc.stderr)
        self.assertIn("shards: 0 problem(s)", proc.stdout)



class SearchEntryPointsReportAnUnloadableSnapshotTests(unittest.TestCase):
    """domain_search / cef_search / daily_search: a data set the checkout lacks exits 2.

    The store's message already names the missing private data set and the restore
    command; before 2026-11-28 it arrived wrapped in a SnapshotError traceback.
    """

    @unittest.skipUnless(HAVE_PANDAS, "the search entry points need pandas")
    def test_an_absent_snapshot_exits_2_with_the_store_message(self):
        absent = "0" * 64
        for script, args in (("domain_search.py", ["cef_discount"]),
                             ("cef_search.py", []), ("daily_search.py", [])):
            with self.subTest(script=script):
                proc = subprocess.run(
                    [sys.executable, str(TOOLS / script)] + args
                    + ["--snapshot", absent, "--report-only"],
                    cwd=ROOT, capture_output=True, text=True, timeout=120,
                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
                self.assertEqual(proc.returncode, 2, proc.stderr[-1500:])
                self.assertIn("this run could not load its data", proc.stderr)
                self.assertIn("no DS data set", proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)

    def test_the_three_entry_points_share_the_wrapper(self):
        for script in ("domain_search.py", "cef_search.py", "daily_search.py"):
            with self.subTest(script=script):
                tail = (TOOLS / script).read_text(encoding="utf-8").rstrip().splitlines()[-1]
                self.assertIn("cli(", tail)


@unittest.skipUnless(HAVE_PANDAS, "bond_ladder_study imports pandas")
class BondLadderSelfcheckNeedsNoDataTests(unittest.TestCase):
    """`--selfcheck` checks two zero-coupon identities; it used to fetch Yahoo yields first."""

    def test_selfcheck_passes_with_every_fetch_disabled(self):
        proc = subprocess.run(
            [sys.executable, "-c", _OFFLINE_BOOTSTRAP, str(TOOLS),
             str(TOOLS / "bond_ladder_study.py"), "--selfcheck"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr[-1500:])
        self.assertIn("[selfcheck OK]", proc.stdout)


class CtxQuietOnAClosedPipeTests(unittest.TestCase):
    """`ctx web <ID> | head` is how the docs show a node; it must not print a traceback."""

    def test_a_closed_pipe_is_not_an_error(self):
        proc = subprocess.run(
            "{} {} web F112 | head -1".format(sys.executable, TOOLS / "ctx.py"),
            shell=True, cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertIn("F112", proc.stdout)
        self.assertNotIn("BrokenPipeError", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)


class ReadCommandsAskForTheBuildFirstTests(unittest.TestCase):
    """The fixture labs' read commands, pointed at a database never built, say how to build it.

    Before 2026-11-28 they died inside sqlite3 with "unable to open database file".
    """

    def test_each_read_command_exits_2_with_the_build_command(self):
        cases = (("research_event_ledger.py", ["as-of"]),
                 ("corporate_action_outcome_lab.py", ["summary"]),
                 ("sec_corporate_action_state_lab.py", ["html"]))
        with tempfile.TemporaryDirectory() as tmp:
            absent = os.path.join(tmp, "never-built.sqlite3")
            for script, args in cases:
                with self.subTest(script=script):
                    proc = subprocess.run(
                        [sys.executable, str(TOOLS / script)] + args + ["--db", absent],
                        cwd=ROOT, capture_output=True, text=True, timeout=60)
                    self.assertEqual(proc.returncode, 2, proc.stderr[-800:])
                    self.assertIn("build it first", proc.stderr)
                    self.assertIn("tools/{} build --db".format(script), proc.stderr)
                    self.assertNotIn("Traceback", proc.stderr)


class ThrowawayRepositoriesDoNotSignTests(unittest.TestCase):
    """Test repositories must not inherit a contributor's commit-signing setup.

    With `commit.gpgsign = true` and a signer that cannot run non-interactively, 56 tests in
    the modules below errored at `git commit` (measured 2026-11-28). tests/_git_isolation.py
    turns signing off for the run; every module that commits must import it.
    """

    def test_every_committing_test_module_imports_the_isolation(self):
        tests_dir = ROOT / "tests"
        committing = []
        for path in sorted(tests_dir.glob("test_*.py")):
            text = path.read_text(encoding="utf-8")
            if re.search(r"[\"']commit[\"']|git commit", text):
                committing.append(path.name)
                with self.subTest(module=path.name):
                    self.assertIn("_git_isolation", text,
                                  "{} commits in a throwaway repository but does not import "
                                  "tests/_git_isolation.py".format(path.name))
        self.assertGreaterEqual(len(committing), 10, committing)

    def test_the_isolation_sets_the_override_only_when_absent(self):
        import importlib
        sys.path.insert(0, str(ROOT))
        from tests import _git_isolation
        with mock.patch.dict(os.environ, {}, clear=True):
            importlib.reload(_git_isolation)
            self.assertEqual(os.environ["GIT_CONFIG_KEY_0"], "commit.gpgsign")
            self.assertEqual(os.environ["GIT_CONFIG_VALUE_0"], "false")
        with mock.patch.dict(os.environ, {"GIT_CONFIG_COUNT": "1",
                                          "GIT_CONFIG_KEY_0": "user.name",
                                          "GIT_CONFIG_VALUE_0": "x"}, clear=True):
            importlib.reload(_git_isolation)
            self.assertEqual(os.environ["GIT_CONFIG_KEY_0"], "user.name",
                             "a caller's own GIT_CONFIG_COUNT override must be left alone")


if __name__ == "__main__":
    unittest.main()
