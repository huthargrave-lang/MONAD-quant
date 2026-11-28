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

A second pass the same day, run while classifying every writeup for the index, found fifteen
more entry points ending in a traceback: eight study tools raised `SnapshotError` for an absent
private data set, six SEC labs opened a never-committed EDGAR cache, and `commodity_atlas` hit an
`IndexError` on an empty download; `atm_424b5_lab --financing-pressure` exited 0 having priced
nothing. `BEHAVIORAL_CASES` runs each with every path it could touch under a temporary directory.
"""
import contextlib
import io
import json
import os
import re
import shlex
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

    def test_a_defect_inside_the_fetch_keeps_its_traceback(self):
        """A renamed column is a bug to fix, not "no network": it must not be relabelled."""
        def fetch():
            raise KeyError("None of ['date'] are in the columns")
        with self.assertRaises(KeyError):
            self._load(fetch)

    def test_the_clients_own_errors_count_as_unreachable(self):
        class YFRateLimitError(Exception):
            pass
        YFRateLimitError.__module__ = "yfinance.exceptions"
        def fetch():
            raise YFRateLimitError("Too Many Requests")
        with self.assertRaises(data_cache.FetchFailedError):
            self._load(fetch)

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

    def test_a_missing_private_snapshot_exits_2_with_the_store_message(self):
        sys.path.insert(0, str(ROOT))
        from src.research.data_store import SnapshotUnavailableError

        def main():
            raise SnapshotUnavailableError("no DS data set 18cef1625c3c ... restore the store with "
                                           "`tools/data_inventory.py import <archive>`")
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as ctx:
            data_cache.run_guarded(main)
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("could not load its data", err.getvalue())
        self.assertIn("tools/data_inventory.py import", err.getvalue())

    def test_a_snapshot_defect_still_raises(self):
        """Only an absent or altered data set is the environment; an invalid universe or a
        non-finite value is a defect and must keep its traceback (third review)."""
        sys.path.insert(0, str(ROOT))
        from src.research.data_store import SnapshotError

        def main():
            raise SnapshotError("non-finite value inf cannot be stored")
        with self.assertRaises(SnapshotError):
            data_cache.run_guarded(main)

    def test_a_garbled_or_truncated_store_file_is_unavailable(self):
        """Bytes that are not a whole gzip stream are an altered file: exit 2, not BadGzipFile.
        Exercised through data_store.read itself, the path every loader takes."""
        sys.path.insert(0, str(ROOT))
        import gzip
        from src.research import data_store
        sha = "ab" * 32
        for name, raw in (("garbled", b"x"), ("truncated", gzip.compress(b"a,b\n1,2\n" * 50)[:20])):
            with self.subTest(file=name), tempfile.TemporaryDirectory() as data, \
                    tempfile.TemporaryDirectory() as private:
                (Path(data) / data_store.observations_name("DS", sha)).write_bytes(raw)
                with self.assertRaises(data_store.SnapshotUnavailableError):
                    data_store.read("DS", sha, data_dir=data, private_dir=private)

    def test_an_empty_vendor_reply_is_unavailable(self):
        sys.path.insert(0, str(ROOT))
        if not HAVE_PANDAS:
            self.skipTest("needs pandas")
        import pandas as pd
        from src.research import daily_data, data_store

        class _Empty:
            def __init__(self, *a, **k):
                pass

            def history(self, *a, **k):
                return pd.DataFrame()
        fake = type(sys)("yfinance")
        fake.Ticker = _Empty
        with mock.patch.dict(sys.modules, {"yfinance": fake}):
            with self.assertRaises(data_store.SnapshotUnavailableError):
                daily_data.yahoo_raw("SPY", "2020-01-01", "2020-02-01")

    def test_an_altered_cef_etf_inputs_file_is_unavailable(self):
        sys.path.insert(0, str(ROOT))
        import shutil
        from src.research import cef_etf_tilt, data_store
        sha = "0bea95e6d65bf08824036d35b7846f80ebe24892a9a8647231f268f79d74f644"
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "CEFETF-{}.json".format(sha)
            shutil.copy(ROOT / "docs/research/data" / copy.name, copy)
            copy.write_text(copy.read_text() + " ")
            with self.assertRaises(data_store.SnapshotUnavailableError):
                cef_etf_tilt.load_inputs(sha, data_dir=Path(tmp))
            copy.unlink()
            with self.assertRaises(data_store.SnapshotUnavailableError):
                cef_etf_tilt.load_inputs(sha, data_dir=Path(tmp))

    def test_a_missing_input_is_not_reported_as_price_data(self):
        def main():
            raise data_cache.MissingInputError("probe needs 1 input(s) that are not in this checkout")
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as ctx:
            data_cache.run_guarded(main)
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("inputs are not in this checkout", err.getvalue())
        self.assertNotIn("no usable price data", err.getvalue())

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


#: `data_cache.<name>` used as code — not the file name `data_cache.py` in prose — or the
#: on-demand `_data_cache().<name>` of a lab the tests load by file path.
USES_DATA_CACHE = re.compile(r"\bdata_cache\.(?!py\b)[A-Za-z_]|\b_data_cache\(\)\.[A-Za-z_]")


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
                     if "run_guarded(" not in text[text.rfind('if __name__ == "__main__"'):]]
        self.assertEqual(
            unguarded, [],
            "these entry points use a data_cache loader but would end in a raw traceback "
            "when their data is unavailable (fail_cleanly inside one code path is not enough: "
            "every subcommand must be covered); end them with `data_cache.run_guarded(main)`: "
            "{}".format(unguarded))


#: Entry points the behavioral test runs with forced-offline fetches. Each case is (argv, the
#: message its stderr must carry); an entry point with no case runs with no argument and must
#: say "no usable price data". "{tmp}" is a fresh directory per case: every path a case could
#: read or write points into it, so a machine that still holds the original run's caches
#: cannot make a case run for real or overwrite a committed artifact.
PRICE, ABSENT, SNAPSHOT = "no usable price data", "not in this checkout", "could not load its data"
_DS_18CEF = "18cef1625c3c1697170f1eb87e5743d8fd702b2d3d3bdf12bb9ea30ea6383b6a"
BEHAVIORAL_CASES = {
    "mr_daily_lab.py": [(["gonogo"], PRICE), (["gonogolong"], PRICE), (["all"], PRICE)],
    "commodity_atlas.py": [(["--out", "{tmp}/atlas.json"], PRICE)],
    "atm_424b5_lab.py": [
        (["--financing-pressure", "--corrected-output", "{tmp}/corrected.json"], PRICE),
        (["--response", "{tmp}/absent.json", "--bundle", "{tmp}/absent-bundle",
          "--output", "{tmp}/out.json"], ABSENT)],
    "form4_discovery_lab.py": [(["--response", "{tmp}/absent.json", "--output", "{tmp}/o.json"], ABSENT)],
    "nt_late_filer_lab.py": [(["--response", "{tmp}/absent.json", "--output", "{tmp}/o.json"], ABSENT)],
    "sec_announce_population_lab.py": [
        (["build", "--search-response", "{tmp}/absent.json", "--output", "{tmp}/o.json"], ABSENT)],
    "sec_failed_action_lab.py": [
        (["build", "--search-response", "{tmp}/absent.json", "--raw-cache", "{tmp}/absent-cache",
          "--output", "{tmp}/o.json"], ABSENT)],
    "sec_fund_exit_lab.py": [
        (["build", "--form25-cache", "{tmp}/absent-a", "--fund-cache", "{tmp}/absent-b",
          "--output", "{tmp}/o.json"], ABSENT)],
    "beta_timing_control.py": [(["run", "--acknowledge-live", "H404701", "H404702",
                                 "--json", "{tmp}/b.json"], SNAPSHOT)],
    "convexity_control.py": [(["run", "--acknowledge-live", "H404701", "H404702",
                               "--json", "{tmp}/c.json"], SNAPSHOT)],
    "cef_capacity.py": [(["H404702", "--since", "2016-01-01", "--json", "{tmp}/c.json"], SNAPSHOT)],
    "cef_etf_report.py": [(["report", "--snapshot",
                            "c6ac870abc780a67af8e214e46b1ce1c039d790522f3e78dd488529bb5a5f88b",
                            "--panel", "0bea95e6d65bf08824036d35b7846f80ebe24892a9a8647231f268f79d74f644",
                            "--json", "{tmp}/r.json"], SNAPSHOT)],
    "forward_watch.py": [(["report", "H366201"], SNAPSHOT)],
    "credit_sleeve_mix.py": [(["--json", "{tmp}/c.json"], SNAPSHOT)],
    "miner_tilt_replication.py": [(["--snapshot", "33bafcfd05e348e11eb5a1e9c719c1365d87530670348e34211cad7e116fd035",
                                    "--gdx-snapshot", "6f18a1b701ffd141cc54f9413c822b8f7698a0ce597be63f5fb7fd6e1506ae5b",
                                    "--spa-worst-p", "0.096", "--json", "{tmp}/m.json"], SNAPSHOT)],
    "sleeve_break_even.py": [(["--json", "{tmp}/s.json"], SNAPSHOT)],
}
#: Read the private store first: where it holds the data set, the case would run the study
#: (and record counted trials), so it is skipped there.
NEEDS_ABSENT_STORE = {name for name, cases in BEHAVIORAL_CASES.items()
                      if any(expected == SNAPSHOT for _, expected in cases)}
#: Refuse a dirty tree before loading anything (their protocols replay only from a commit).
NEEDS_CLEAN_TREE = {"beta_timing_control.py", "convexity_control.py"}
#: Excluded, each for a stated reason:
#:   overnight_gap_risk_study.py — reads its own sha-pinned /tmp caches before any
#:     data_cache loader, so on a machine that has them it would run the full study;
#:   index_membership_event_pilot.py — fetches through yfinance directly (covered by the
#:     static sweep and by the forced-offline yfinance stub only if it ran; not needed);
#:   live_backtest_reconciliation_study.py — reads data/cache and a Pi export directly;
#:     where those exist it runs the full study. Its preflight is tested on its own below.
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

def _empty_download(tickers=None, *args, **kwargs):
    # ... while yfinance.download() prints "Failed download" and returns an empty frame
    # that still carries its (field, ticker) columns.
    names = tickers.split() if isinstance(tickers, str) else list(tickers or [])
    fields = ["Adj Close", "Close", "High", "Low", "Open", "Volume"]
    return pandas.DataFrame(columns=pandas.MultiIndex.from_product(
        [fields, names], names=["Price", "Ticker"]))

try:
    import yfinance
    yfinance.download = _empty_download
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
_scratch = os.environ.get("REPRO_CASE_DIR") or tempfile.mkdtemp()
def _bypass_machine_caches(path, fetch, **kwargs):
    # A cache on this machine must not let the study run for real: always fetch, into a
    # path that does not exist, through the real validated loader.
    return _real_load(os.path.join(_scratch, os.path.basename(path)), fetch, **kwargs)
data_cache.load_cached_frame = _bypass_machine_caches
runpy.run_path(script, run_name="__main__")
"""


@unittest.skipUnless(HAVE_PANDAS, "the market-data studies need pandas")
class EntryPointsExitCleanlyWhenOfflineTests(unittest.TestCase):
    @staticmethod
    def _private_store_holds_data():
        store = ROOT / "local_research_data"
        return store.is_dir() and any(store.iterdir())

    @staticmethod
    def _tree_is_dirty():
        sys.path.insert(0, str(ROOT))
        from src.research import trials
        return bool(trials.code_state().get("dirty"))

    @staticmethod
    def _status():
        """Every file under the checkout with its size and mtime. `git status --ignored` cannot
        see a new file inside an ignored directory or an overwrite of an ignored file (fourth
        review); this can. .git, venv and bytecode caches are left out."""
        snap = {}
        for dirpath, dirnames, filenames in os.walk(ROOT):
            dirnames[:] = [d for d in dirnames if d not in (".git", "venv", "__pycache__")]
            for name in filenames:
                path = os.path.join(dirpath, name)
                try:
                    st = os.stat(path)
                except OSError:
                    continue
                snap[os.path.relpath(path, ROOT)] = (st.st_size, st.st_mtime_ns)
        return snap

    def test_each_exits_2_without_a_traceback(self):
        names = sorted(set(_entry_points()) - BEHAVIORAL_EXCLUDED)
        self.assertGreaterEqual(len(names), 27, names)
        for name in names:
            for argv, expected in BEHAVIORAL_CASES.get(name, [([], PRICE)]):
                with self.subTest(entry_point=name, argv=argv):
                    if name in NEEDS_ABSENT_STORE and self._private_store_holds_data():
                        self.skipTest("local_research_data/ holds data: {} would run".format(name))
                    if name in NEEDS_CLEAN_TREE and self._tree_is_dirty():
                        self.skipTest("{} refuses a dirty tree before loading data".format(name))
                    before = self._status()
                    with tempfile.TemporaryDirectory() as tmp:
                        proc = subprocess.run(
                            [sys.executable, "-c", _OFFLINE_BOOTSTRAP, str(TOOLS), str(TOOLS / name)]
                            + [a.replace("{tmp}", tmp) for a in argv],
                            cwd=ROOT, capture_output=True, text=True, timeout=180,
                            env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", REPRO_CASE_DIR=tmp,
                                     TMPDIR=tmp))   # temporary files land in the case dir, where they are seen
                        written = sorted(os.listdir(tmp))   # loader caches land here too
                    self.assertEqual(proc.returncode, 2, proc.stderr[-2000:])
                    self.assertIn(expected, proc.stderr)
                    if expected == SNAPSHOT:   # the store's own message, not some other SnapshotError
                        self.assertIn("tools/data_inventory.py import", proc.stderr)
                    self.assertNotIn("Traceback", proc.stderr, proc.stderr[-2000:])
                    self.assertEqual(written, [], "a run that could not get its data wrote output")
                    after = self._status()
                    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
                    self.assertEqual(changed, [], "the run changed the checkout")

    def test_each_guarded_entry_point_imports_data_cache_under_python_P(self):
        """`python -P` (and -I) drop the script's own directory from sys.path; a bare
        `import data_cache` in __main__ then fails before the guard can help (third review)."""
        for name, text in sorted(_entry_points().items()):
            main_block = text[text.rfind('if __name__ == "__main__"'):]
            if "import data_cache" not in main_block or "argparse" not in text:
                continue
            with self.subTest(entry_point=name):
                proc = subprocess.run([sys.executable, "-P", str(TOOLS / name), "--help"], cwd=ROOT,
                                      capture_output=True, text=True, timeout=60)
                self.assertEqual(proc.returncode, 0, proc.stderr[-1500:])

    def test_every_case_names_an_entry_point_the_sweep_finds(self):
        found = set(_entry_points())
        self.assertEqual(sorted(set(BEHAVIORAL_CASES) - found), [],
                         "BEHAVIORAL_CASES names tools the sweep no longer finds")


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

    def _run(self, rows, provider_answers=False):
        import corporate_action_outcome_lab as cal
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(cal, "audit_provider_coverage", return_value=self._result(rows)), \
                mock.patch.object(cal, "_provider_answers", return_value=provider_answers), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cal.main(["coverage", "--summary-only"])
        return code, out.getvalue(), err.getvalue()

    def test_a_genuine_all_empty_result_is_reported_when_the_provider_answers(self):
        """Every predecessor missing is possible; refuse only when nothing reached the provider."""
        code, out, err = self._run(rows=0, provider_answers=True)
        self.assertEqual(code, 0)
        self.assertIn('"resolved_price_roles": 0', out)
        self.assertIn("control query", err)

    def test_the_control_probe_reads_a_failed_download_as_no_answer(self):
        import corporate_action_outcome_lab as cal
        def offline(symbol, start, end):
            raise ConnectionError("no route")
        self.assertFalse(cal._provider_answers(offline))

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
            "{} {} web F112 | head -1".format(shlex.quote(sys.executable),
                                               shlex.quote(str(TOOLS / "ctx.py"))),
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

    def _isolation(self):
        sys.path.insert(0, str(ROOT))
        from tests import _git_isolation
        return _git_isolation

    def test_the_isolation_turns_signing_off_in_a_clean_environment(self):
        iso = self._isolation()
        with mock.patch.dict(os.environ, {}, clear=True):
            iso.apply()
            self.assertEqual(os.environ["GIT_CONFIG_COUNT"], "2")
            self.assertEqual((os.environ["GIT_CONFIG_KEY_0"], os.environ["GIT_CONFIG_VALUE_0"]),
                             ("commit.gpgsign", "false"))
            self.assertEqual((os.environ["GIT_CONFIG_KEY_1"], os.environ["GIT_CONFIG_VALUE_1"]),
                             ("tag.gpgsign", "false"))

    def test_the_isolation_appends_after_a_callers_own_entries(self):
        """A cloud session or devcontainer already using GIT_CONFIG_COUNT (this one sets 3)
        must still get signing off — skipping in that case left 14 errors in one module."""
        iso = self._isolation()
        mine = {"GIT_CONFIG_COUNT": "2",
                "GIT_CONFIG_KEY_0": "credential.interactive", "GIT_CONFIG_VALUE_0": "false",
                "GIT_CONFIG_KEY_1": "commit.gpgsign", "GIT_CONFIG_VALUE_1": "true"}
        with mock.patch.dict(os.environ, mine, clear=True):
            iso.apply()
            self.assertEqual(os.environ["GIT_CONFIG_COUNT"], "4")
            self.assertEqual(os.environ["GIT_CONFIG_KEY_0"], "credential.interactive",
                             "a caller's own entries must be kept")
            self.assertEqual((os.environ["GIT_CONFIG_KEY_2"], os.environ["GIT_CONFIG_VALUE_2"]),
                             ("commit.gpgsign", "false"), "the later entry must win")

    def test_importing_it_twice_appends_once(self):
        iso = self._isolation()
        with mock.patch.dict(os.environ, {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "a.b",
                                          "GIT_CONFIG_VALUE_0": "c"}, clear=True):
            iso.apply()
            iso.apply()  # as when it is imported both as tests._git_isolation and _git_isolation
            self.assertEqual(os.environ["GIT_CONFIG_COUNT"], "3")

    #: Counts git itself refuses ("bogus count", "too many entries", a missing key): the module
    #: must leave them exactly as they are, so git's own error stays visible.
    REFUSED_BY_GIT = ("1 ", "1\n", "-1", "\u0661", "1_0", "x", "2147483648", "99999999999", "2", "2147483647")

    def test_an_environment_git_refuses_is_left_exactly_as_it_was(self):
        iso = self._isolation()
        for raw in self.REFUSED_BY_GIT:
            env = {"GIT_CONFIG_COUNT": raw, "GIT_CONFIG_KEY_0": "user.name", "GIT_CONFIG_VALUE_0": "t"}
            with self.subTest(count=raw), mock.patch.dict(os.environ, env, clear=True):
                iso.apply()  # returns at once even for a huge count: it stops at the first gap
                self.assertEqual(dict(os.environ), env)

    def test_git_refuses_each_of_those_counts_too(self):
        """The model above is git's: each count it leaves alone, git rejects on its own."""
        for raw in self.REFUSED_BY_GIT:
            env = {"PATH": os.environ.get("PATH", ""), "HOME": tempfile.gettempdir(),
                   "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_COUNT": raw,
                   "GIT_CONFIG_KEY_0": "user.name", "GIT_CONFIG_VALUE_0": "t"}
            with self.subTest(count=raw):
                proc = subprocess.run(["git", "config", "--get", "user.name"], env=env,
                                      capture_output=True, text=True)
                self.assertNotEqual(proc.returncode, 0, proc.stdout)

    def test_a_count_git_reads_as_zero_gets_the_overrides(self):
        iso = self._isolation()
        for raw in ("", "0", "-0", "+0", " 0"):
            with self.subTest(count=raw), mock.patch.dict(os.environ, {"GIT_CONFIG_COUNT": raw}, clear=True):
                iso.apply()
                self.assertEqual(os.environ["GIT_CONFIG_COUNT"], "2")
                self.assertEqual(os.environ["GIT_CONFIG_KEY_0"], "commit.gpgsign")

    def test_git_itself_reads_signing_as_off(self):
        """The real check: a git process started under the override sees commit.gpgsign false,
        whatever the global configuration says."""
        iso = self._isolation()
        with tempfile.TemporaryDirectory() as home:
            Path(home, ".gitconfig").write_text("[commit]\n\tgpgsign = true\n", encoding="utf-8")
            env = {"HOME": home, "PATH": os.environ.get("PATH", ""), "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "user.name", "GIT_CONFIG_VALUE_0": "t"}
            with mock.patch.dict(os.environ, env, clear=True):
                iso.apply()
                out = subprocess.run(["git", "config", "--get", "commit.gpgsign"],
                                     capture_output=True, text=True, check=True, cwd=home)
            self.assertEqual(out.stdout.strip(), "false")


class AtmFinancingPressureRefusesToWriteLessTests(unittest.TestCase):
    """A partial download must not replace the committed financing-pressure artifact.

    The third review found the empty-panel guard checked only the panel's shape: SPY plus one
    unpriceable ticker passed it, and the run wrote zero (or one) priced episodes over the
    committed artifact, which records 76.
    """

    def setUp(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("atm_lab_under_test", TOOLS / "atm_424b5_lab.py")
        self.lab = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.lab)
        discovery = json.loads((ROOT / "docs/research/data/atm_424b5_discovery.json").read_text())
        self.event = self.lab.episode_events(discovery["submissions"])[0]

    def _panel(self, late):
        import pandas as pd
        days = pd.bdate_range("2023-12-01", "2024-08-30")
        first = pd.Timestamp(self.event["file_date"]) + pd.Timedelta(days=30 if late else -5)
        ticker = {d.date().isoformat(): 5.0 for d in days if d > first}
        return {"SPY": {d.date().isoformat(): 400.0 for d in days}, self.event["ticker"]: ticker}, "h"

    def _run(self, late, output):
        err = io.StringIO()
        with mock.patch.object(self.lab, "download_adjusted_closes", return_value=self._panel(late)), \
                contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaises(SystemExit) as ctx:
            self.lab._data_cache().run_guarded(
                self.lab.main, ["--financing-pressure", "--corrected-output", str(output)])
        return ctx.exception.code, err.getvalue()

    @unittest.skipUnless(HAVE_PANDAS, "the lab prices with pandas")
    def test_nothing_priced_exits_2_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "corrected.json"
            code, err = self._run(late=True, output=out)
            self.assertEqual(code, 2, err)
            self.assertIn("none of the", err)
            self.assertFalse(out.exists())

    @unittest.skipUnless(HAVE_PANDAS, "the lab prices with pandas")
    def test_a_shorter_panel_does_not_replace_the_record(self):
        """All 76 episodes priced, but SPY stops 25 sessions after the last entry: the 60-session
        horizon would fall from 76 observations to 24 (fourth review)."""
        import pandas as pd
        committed = ROOT / "docs/research/data/atm_financing_pressure_corrected_2024q1.json"
        rec = json.loads(committed.read_text())
        days = pd.bdate_range("2023-12-01", "2024-08-30")
        spy_end = max(pd.Timestamp(r["entry_date"]) for r in rec["rows"]) + pd.offsets.BDay(25)
        panel = {"SPY": {d.date().isoformat(): 400.0 + i * 0.01 for i, d in enumerate(days) if d <= spy_end}}
        for t in {r["ticker"] for r in rec["rows"]}:
            panel[t] = {d.date().isoformat(): 5.0 + i * 0.001 for i, d in enumerate(days)}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "corrected.json"
            out.write_text(committed.read_text())
            err = io.StringIO()
            with mock.patch.object(self.lab, "download_adjusted_closes", return_value=(panel, "h")), \
                    contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()), \
                    self.assertRaises(SystemExit) as ctx:
                self.lab._data_cache().run_guarded(
                    self.lab.main, ["--financing-pressure", "--corrected-output", str(out)])
            self.assertEqual(ctx.exception.code, 2, err.getvalue())
            self.assertIn("fewer sessions at horizon(s) 60", err.getvalue())
            self.assertEqual(out.read_text(), committed.read_text())

    @unittest.skipUnless(HAVE_PANDAS, "the lab prices with pandas")
    def test_fewer_priced_episodes_do_not_replace_the_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "corrected.json"
            committed = ROOT / "docs/research/data/atm_financing_pressure_corrected_2024q1.json"
            out.write_text(committed.read_text())
            code, err = self._run(late=False, output=out)
            self.assertEqual(code, 2, err)
            self.assertIn("already records 76", err)
            self.assertEqual(out.read_text(), committed.read_text())


class StudyTenNamesItsMissingInputsTests(unittest.TestCase):
    """live_backtest_reconciliation_study's own preflight, not just the helper it calls."""

    @unittest.skipUnless(HAVE_PANDAS, "the study imports pandas")
    def test_run_where_its_inputs_are_absent_it_exits_2_naming_them(self):
        with tempfile.TemporaryDirectory() as tmp:  # its inputs are relative to the cwd
            proc = subprocess.run(
                [sys.executable, str(TOOLS / "live_backtest_reconciliation_study.py")],
                cwd=tmp, capture_output=True, text=True, timeout=120)
        self.assertEqual(proc.returncode, 2, proc.stderr[-1500:])
        self.assertIn("needs 3 input(s)", proc.stderr)
        self.assertIn("pi_export_2026-06-26", proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()
