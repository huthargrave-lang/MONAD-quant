"""
Tests for pre-registration (src/research/prereg.py, tools/prereg.py).

A registration is only worth anything if it cannot be loosened, overwritten or edited
after the evidence arrives, and if the trials it is judged by cannot be relabelled out
of its family. Each of those is pinned here.
"""
import copy
import datetime as dt
import json
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from src.research import prereg, trials  # noqa: E402
import prereg as prereg_cli  # noqa: E402  (tools/prereg.py)

#: The real hourly source (729 days) cannot serve a v2 price window (prereg.MIN_PRICE_
#: WINDOW_DAYS); these tests exercise registration as if a 2000-day audited source existed.
#: TheV2PriceProfileIsShut pins the real interlock.
SOURCE_DAYS = 2000
_source = mock.patch("src.data.fetcher.MAX_HOURLY_LOOKBACK_DAYS", SOURCE_DAYS)


def setUpModule():
    _source.start()


def tearDownModule():
    _source.stop()


SPEC = {
    "hypothesis": "H9001",
    "family": "long_only_rsi_vwap_mr_hourly:TQQQ",
    "claim": "Hourly RSI/VWAP dips on TQQQ mean-revert enough to beat costs after the search.",
    "profile": "price_strategy",
    "universe": ["TQQQ"],
    # Relative to today: registrations in these tests happen at the real clock, and a
    # window must still be re-fetchable when the forward window matures (see
    # test_a_development_window_the_gate_could_not_refetch_is_refused).
    "development_window": {"start": (dt.date.today() - dt.timedelta(days=1500)).isoformat(),
                           "end": (dt.date.today() - dt.timedelta(days=1)).isoformat()},
    "metric": "familywise_spa",
    "threshold": 0.95,
    "gate_rules": 2,
    "familywise_alpha": 0.05,
    "prior_search_trials": 0,
    "min_trades": 30,
    "holdout": {"kind": "forward_paper", "min_days": 180, "min_trades": 30, "min_psr": 0.9},
    "cost_model": {"round_trip_cost_pct": 0.0007},
}


def _spec(**changes):
    s = copy.deepcopy(SPEC)
    s.update(changes)
    return s


class Validation(unittest.TestCase):
    def test_the_reference_spec_is_valid(self):
        self.assertEqual(prereg.validate(SPEC), [])

    def test_no_bar_below_the_repo_floor(self):
        self.assertTrue(prereg.validate(_spec(threshold=0.9)))
        self.assertTrue(prereg.validate(_spec(min_trades=10)))
        self.assertTrue(prereg.validate(_spec(holdout={"kind": "forward_paper", "min_days": 10,
                                                       "min_trades": 5, "min_psr": 0.8})))
        self.assertTrue(prereg.validate(_spec(holdout={"kind": "forward_paper", "min_days": 179,
                                                       "min_trades": 30, "min_psr": 0.9})))
        self.assertTrue(prereg.validate(_spec(holdout={"kind": "forward_paper", "min_days": 180,
                                                       "min_trades": 30, "min_psr": 0.89})))

    def test_profile_decides_the_holdout(self):
        self.assertTrue(prereg.validate(_spec(holdout={"kind": "sealed_issuers", "vault": "v1"})))
        ok = prereg.validate(_spec(profile="event_study",
                                   holdout={"kind": "sealed_issuers", "vault": "v1"}))
        self.assertEqual(ok, [])
        self.assertTrue(prereg.validate(_spec(profile="event_study")))

    def test_missing_and_unknown_fields(self):
        s = _spec()
        del s["claim"]
        self.assertTrue(prereg.validate(s))
        self.assertTrue(prereg.validate(_spec(sneaky=1)))

    def test_bad_window_and_ids(self):
        self.assertTrue(prereg.validate(_spec(development_window={"start": "2026-01-01",
                                                                  "end": "2024-01-01"})))  # reversed
        self.assertTrue(prereg.validate(_spec(hypothesis="F3")))
        self.assertTrue(prereg.validate(_spec(family="has space")))


class TheV2PriceProfileIsShut(unittest.TestCase):
    """Decision debate 2026-10-06 (price trigger): the v2 familywise gate is size-validated
    from prereg.MIN_PRICE_SESSIONS scored sessions, and the real hourly source cannot serve
    a window that long, so no v2 price registration validates."""

    def test_a_short_window_is_refused(self):
        errs = prereg.validate(_spec(development_window={"start": "2024-01-02", "end": "2026-01-02"}))
        self.assertTrue(any(f"at least {prereg.MIN_PRICE_WINDOW_DAYS} days" in e for e in errs), errs)

    def test_the_calendar_floor_fills_the_session_floor_in_the_leanest_year(self):
        self.assertGreaterEqual(prereg.MIN_PRICE_WINDOW_DAYS / 365.25 * 250, prereg.MIN_PRICE_SESSIONS)

    def test_with_the_real_source_nothing_validates(self):
        with mock.patch("src.data.fetcher.MAX_HOURLY_LOOKBACK_DAYS", 729):
            errs = prereg.validate(SPEC)
        self.assertTrue(any("no gate rules 2 price registration can be registered" in e
                            for e in errs), errs)
        _source.stop()
        try:
            self.assertTrue(prereg.validate(SPEC), "the real source must refuse every v2 price spec")
        finally:
            _source.start()


class Registration(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_register_then_load_round_trips_with_a_stable_hash(self):
        path, h = prereg.register(SPEC, prereg_dir=self.dir, check_web=False,
                                  now=dt.date.today().isoformat() + "T00:00:00Z")
        record, h2 = prereg.load("H9001", prereg_dir=self.dir)
        self.assertEqual(h, h2)
        self.assertEqual(record["registered_at"], dt.date.today().isoformat() + "T00:00:00Z")
        self.assertIn("sha", record["registered_from"])

    def test_development_evidence_must_predate_registration(self):
        with self.assertRaises(prereg.PreregError):
            prereg.register(SPEC, prereg_dir=self.dir, check_web=False,
                            now=(dt.date.today() - dt.timedelta(days=30)).isoformat() + "T00:00:00Z")

    def test_a_development_window_the_gate_could_not_refetch_is_refused(self):
        """Hourly bars are served for SOURCE_DAYS; the gate re-runs the development window
        when the forward window matures, so the window must still be fetchable then."""
        with self.assertRaises(prereg.PreregError):
            # matures 2025-11-29; bars before 2020-06-07 are gone by then
            prereg.register(_spec(development_window={"start": "2020-01-02", "end": "2025-06-01"}),
                            prereg_dir=self.dir, check_web=False, now="2025-06-02T00:00:00Z")
        prereg.register(_spec(development_window={"start": "2021-01-04", "end": "2025-06-01"}),
                        prereg_dir=self.dir, check_web=False, now="2025-06-02T00:00:00Z")

    def test_never_overwrites(self):
        prereg.register(SPEC, prereg_dir=self.dir, check_web=False)
        with self.assertRaises(prereg.PreregError):
            prereg.register(_spec(threshold=0.99), prereg_dir=self.dir, check_web=False)

    def test_hand_edit_is_detected(self):
        path, _ = prereg.register(SPEC, prereg_dir=self.dir, check_web=False)
        record = json.loads(path.read_text())
        record["threshold"] = 0.5
        path.write_text(json.dumps(record, indent=2))
        with self.assertRaises(prereg.PreregError):
            prereg.load("H9001", prereg_dir=self.dir)

    def test_hypothesis_must_exist_and_be_current_in_the_web(self):
        with self.assertRaises(prereg.PreregError):
            prereg.register(_spec(hypothesis="H999999"), prereg_dir=self.dir)
        with self.assertRaises(prereg.PreregError):  # H62 is superseded in the web
            prereg.register(_spec(hypothesis="H62"), prereg_dir=self.dir)
        prereg.register(_spec(hypothesis="H1"), prereg_dir=self.dir)  # current

    def test_cli_is_dry_run_by_default(self):
        spec_file = self.dir / "spec.json"
        spec_file.write_text(json.dumps(_spec(hypothesis="H1")))
        orig = prereg.PREREG_DIR
        prereg.PREREG_DIR = self.dir / "prereg"
        try:
            self.assertEqual(prereg_cli.main(["register", str(spec_file)]), 0)
            self.assertFalse((self.dir / "prereg").exists())
            self.assertEqual(prereg_cli.main(["register", str(spec_file), "--commit"]), 0)
            self.assertTrue((self.dir / "prereg" / "H1.json").exists())
            self.assertEqual(prereg_cli.main(["verify"]), 0)
        finally:
            prereg.PREREG_DIR = orig


class LedgerRespectsTheRegistration(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self._orig = prereg.PREREG_DIR
        prereg.PREREG_DIR = self.dir / "prereg"
        prereg.register(SPEC, check_web=False)

    def tearDown(self):
        prereg.PREREG_DIR = self._orig
        self._tmp.cleanup()

    def test_trials_cannot_be_relabelled_out_of_the_registered_family(self):
        with self.assertRaises(trials.LedgerError):
            trials.open_run(producer="t", family="fresh:TQQQ", hypothesis="H9001",
                            ledger_dir=self.dir / "trials")
        with trials.open_run(producer="t", family=SPEC["family"], hypothesis="H9001",
                             ledger_dir=self.dir / "trials"):
            pass


class History(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        for args in (["init", "-q", "-b", "base"], ["config", "user.email", "t@e.com"],
                     ["config", "user.name", "t"]):
            self.git(*args)
        self.path, _ = prereg.register(SPEC, prereg_dir=self.repo / prereg.PREREG_REL,
                                       check_web=False)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "reg")
        self.git("checkout", "-q", "-b", "work")

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True)

    def test_untouched_passes_edit_and_delete_fail(self):
        self.assertEqual(prereg.verify_history("base", repo=self.repo), [])
        self.path.write_text(self.path.read_text().replace("0.95", "0.99"))
        self.assertTrue(prereg.verify_history("base", repo=self.repo))
        self.path.unlink()
        self.assertTrue(any("deleted" in p for p in prereg.verify_history("base", repo=self.repo)))

try:  # commit signing off for throwaway test repositories (tests/_git_isolation.py)
    from tests import _git_isolation  # noqa: F401,E402
except ImportError:  # run as a script from tests/
    import _git_isolation  # noqa: F401,E402


if __name__ == "__main__":
    unittest.main()
