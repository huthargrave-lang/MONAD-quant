"""
Tests for the trial ledger (src/research/trials.py) and its CLI (tools/trial_ledger.py).

The ledger's job is to make the trial count honest: every attempt is written before
its result exists, nothing written can be edited or removed without detection, and
a crash never erases a trial. These tests pin each of those properties, including
the adversarial ones (tampering, reordering, deletion, history rewrite).
"""
import gzip
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))

from src.research import trials  # noqa: E402
from src.research.trials import LedgerError, open_run  # noqa: E402
import trial_ledger  # noqa: E402


def _series(n=5, seed=0):
    rng = np.random.default_rng(seed)
    return pd.Series(rng.normal(0, 0.01, n), index=pd.date_range("2024-01-01", periods=n, freq="h"))


class LedgerCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name) / "trials"

    def tearDown(self):
        self._tmp.cleanup()

    def run_(self, **kw):
        kw.setdefault("producer", "test")
        kw.setdefault("family", "fam:test")
        return open_run(ledger_dir=self.dir, **kw)

    def rows(self, path):
        return [json.loads(l) for l in Path(path).read_text().splitlines()]

    def only_shard(self):
        shards = trials.shard_paths(self.dir)
        self.assertEqual(len(shards), 1)
        return shards[0]


class TestCanonicalEncoding(unittest.TestCase):
    def test_key_order_and_numpy_types_do_not_change_the_hash(self):
        a = {"b": np.int64(3), "a": np.float64(0.5), "c": (1, 2), "t": pd.Timestamp("2024-01-01")}
        b = {"t": "2024-01-01T00:00:00", "c": [1, 2], "a": 0.5, "b": 3}
        self.assertEqual(trials.spec_hash(a), trials.spec_hash(b))

    def test_any_value_change_changes_the_hash(self):
        self.assertNotEqual(trials.spec_hash({"rsi": 38}), trials.spec_hash({"rsi": 39}))

    def test_nonfinite_rejected_in_specs(self):
        with self.assertRaises(LedgerError):
            trials.spec_hash({"x": float("nan")})

    def test_unknown_types_rejected_not_stringified(self):
        with self.assertRaises(LedgerError):
            trials.spec_hash({"x": object()})
        with self.assertRaises(LedgerError):
            trials.spec_hash({1: "non-string key"})

    def test_metric_nonfinite_round_trips(self):
        enc = json.loads(trials.canonical_json({"s": math.nan, "u": math.inf, "d": -math.inf, "x": 1.5},
                                               nonfinite="encode"))
        dec = trials.decode_metrics(enc)
        self.assertTrue(math.isnan(dec["s"]))
        self.assertEqual((dec["u"], dec["d"], dec["x"]), (math.inf, -math.inf, 1.5))

    def test_returns_reject_nan_and_non_numbers(self):
        with self.assertRaises(LedgerError):
            trials.canonical_returns([("2024-01-01", float("nan"))])
        with self.assertRaises(LedgerError):
            trials.canonical_returns([("2024-01-01", "0.1")])
        with self.assertRaises(LedgerError):
            trials.canonical_returns([0.1, 0.2])

    def test_series_and_pairs_encode_identically(self):
        s = _series(3)
        pairs = [(ts, float(v)) for ts, v in s.items()]
        self.assertEqual(trials.canonical_returns(s), trials.canonical_returns(pairs))


class TestWriter(LedgerCase):
    def test_full_run_is_valid_and_counted(self):
        with self.run_(hypothesis="H7", context={"ticker": "QQQ"}) as run:
            for i in range(3):
                with run.trial(params={"rsi": 30 + i}, data={"data_hash": "abc"}) as t:
                    t.complete(metrics={"sharpe": 0.1 * i}, returns=_series(4, seed=i))
        r = trials.verify_shard(self.only_shard())
        self.assertEqual(r.errors, [])
        self.assertEqual((r.closed, r.close_status, r.intents, r.orphans), (True, "complete", 3, 0))
        self.assertEqual(r.outcomes, {"ok": 3})
        self.assertEqual(r.hypothesis, "H7")

    def test_intent_is_durable_before_the_result_is_computed(self):
        with self.run_() as run:
            t = run.begin(params={"k": 1})
            rows = self.rows(run.path)
            self.assertEqual([x["type"] for x in rows], ["run_open", "intent"])
            t.complete(metrics={"sharpe": 1.0})

    def test_exception_in_trial_records_error_and_run_aborts(self):
        with self.assertRaises(ZeroDivisionError):
            with self.run_() as run:
                with run.trial(params={"k": 1}):
                    1 / 0
        rows = self.rows(self.only_shard())
        outcome = [x for x in rows if x["type"] == "outcome"][0]
        self.assertEqual(outcome["status"], "error")
        self.assertIn("ZeroDivisionError", outcome["error"])
        self.assertEqual(rows[-1]["status"], "aborted")
        self.assertEqual(trials.verify_shard(self.only_shard()).errors, [])

    def test_trial_left_without_outcome_is_abandoned_not_dropped(self):
        with self.run_() as run:
            with run.trial(params={"k": 1}):
                pass
            run.begin(params={"k": 2})  # never completed
        r = trials.verify_shard(self.only_shard())
        self.assertEqual(r.outcomes, {"abandoned": 2})
        self.assertEqual(r.intents, 2)

    def test_double_outcome_refused(self):
        with self.run_() as run:
            t = run.begin(params={"k": 1})
            t.complete(metrics={})
            with self.assertRaises(LedgerError):
                t.complete(metrics={})

    def test_bad_family_and_hypothesis_refused(self):
        with self.assertRaises(LedgerError):
            open_run(producer="p", family="has space", ledger_dir=self.dir)
        with self.assertRaises(LedgerError):
            open_run(producer="p", family="ok", hypothesis="F3", ledger_dir=self.dir)

    def test_identical_returns_stored_once_and_bundle_is_content_addressed(self):
        s = _series(4)
        with self.run_() as run:
            for k in range(2):
                run.begin(params={"k": k}).complete(metrics={}, returns=s)
        close = self.rows(self.only_shard())[-1]
        bundle = trials.read_bundle(self.dir / trials.ARTIFACTS, close["bundle_sha"])
        self.assertEqual(len(bundle), 1)

    def test_bundle_bytes_are_deterministic(self):
        self.dir.mkdir(parents=True)
        sha = trials.write_bundle(self.dir, {"x": [["t", 1.0]]})
        path = self.dir / f"{sha}.json.gz"
        first = path.read_bytes()
        path.unlink()
        trials.write_bundle(self.dir, {"x": [["t", 1.0]]})
        self.assertEqual(first, path.read_bytes())

    def test_code_state_recorded(self):
        with self.run_() as run:
            pass
        code = self.rows(self.only_shard())[0]["code"]
        self.assertIn("sha", code)
        self.assertIn("dirty", code)


class TestNamedSeries(LedgerCase):
    """ENGINE_VERSION 3 price trials record named daily series beside their trade returns
    (gate rules v2 scores the mark-to-market basis). They share the run's bundle and its
    verification; a row without them is unchanged."""

    def test_named_series_round_trip_and_are_verified(self):
        mtm, expo = _series(4, 1), _series(4, 2).abs()
        with self.run_() as run:
            run.begin(params={"k": 0}).complete(metrics={}, returns=_series(3, 0),
                                                series={"mtm_pnl": mtm, "exposure": expo})
            run.begin(params={"k": 1}).complete(metrics={}, returns=_series(3, 3))
        path = self.only_shard()
        self.assertTrue(trials.verify_shard(path).ok)
        outcomes = [r for r in self.rows(path) if r["type"] == "outcome"]
        self.assertEqual(sorted(outcomes[0]["series_shas"]), ["exposure", "mtm_pnl"])
        self.assertNotIn("series_shas", outcomes[1])
        recs = trials.iter_trials(self.dir)
        self.assertEqual(recs[1].series_shas, {})
        got = trials.load_series(recs, "mtm_pnl", ledger_dir=self.dir)
        self.assertEqual(list(got), [recs[0].key])
        np.testing.assert_allclose(got[recs[0].key].to_numpy(), mtm.to_numpy())
        self.assertEqual(trials.load_series(recs, "absent", ledger_dir=self.dir), {})

    def test_a_series_missing_from_the_bundle_is_caught(self):
        with self.run_() as run:
            run.begin(params={"k": 0}).complete(metrics={}, series={"mtm_pnl": _series(4, 1)})
        path = self.only_shard()
        bundle = next((self.dir / trials.ARTIFACTS).glob("*.json.gz"))
        data = json.loads(gzip.decompress(bundle.read_bytes()))
        inner = data["returns"] if "returns" in data else data
        inner.clear()
        bundle.write_bytes(gzip.compress(json.dumps(data).encode()))
        self.assertFalse(trials.verify_shard(path).ok)

    def test_a_series_name_must_be_an_identifier(self):
        with self.run_() as run:
            t = run.begin(params={"k": 0})
            with self.assertRaises(LedgerError):
                t.complete(metrics={}, series={"MTM pnl": _series(2)})
            t.complete(metrics={})


class TestTamperDetection(LedgerCase):
    def _make(self):
        with self.run_() as run:
            for k in range(3):
                run.begin(params={"k": k}).complete(metrics={"sharpe": float(k)}, returns=_series(3, k))
        return self.only_shard()

    def _lines(self, path):
        return path.read_text().splitlines(keepends=True)

    def test_edited_metric_breaks_the_chain(self):
        path = self._make()
        path.write_text(path.read_text().replace('"sharpe":0.0', '"sharpe":9.0'))
        self.assertTrue(any("chain" in e for e in trials.verify_shard(path).errors))

    def test_deleted_losing_trial_detected(self):
        path = self._make()
        lines = self._lines(path)
        del lines[1:3]  # the first intent and its outcome
        path.write_text("".join(lines))
        self.assertFalse(trials.verify_shard(path).ok)

    def test_reordered_rows_detected(self):
        path = self._make()
        lines = self._lines(path)
        lines[1], lines[3] = lines[3], lines[1]
        path.write_text("".join(lines))
        self.assertFalse(trials.verify_shard(path).ok)

    def test_tampered_bundle_detected(self):
        path = self._make()
        bundle = next((self.dir / trials.ARTIFACTS).glob("*.json.gz"))
        data = json.loads(gzip.decompress(bundle.read_bytes()))
        key = next(iter(data["returns"]))
        data["returns"][key][0][1] = 0.5
        bundle.write_bytes(gzip.compress(json.dumps(data).encode()))
        self.assertTrue(any("does not match" in e for e in trials.verify_shard(path).errors))

    def test_spec_edited_with_rehashed_chain_still_caught_by_spec_hash(self):
        # An attacker who recomputes the chain still cannot change a spec without its hash.
        path = self._make()
        rows = self.rows(path)
        rows[1]["spec"]["params"]["k"] = 99
        prev = trials.genesis(path.stem)
        out = []
        for row in rows:
            row["prev"] = prev
            line = trials.canonical_json(row, nonfinite="encode")
            prev = __import__("hashlib").sha256(line.encode()).hexdigest()
            out.append(line + "\n")
        path.write_text("".join(out))
        self.assertTrue(any("spec_hash" in e for e in trials.verify_shard(path).errors))


class TestCrashAndSeal(LedgerCase):
    def _crash(self, torn=b""):
        ctx = self.run_()
        run = ctx.__enter__()
        run.begin(params={"k": 1}).complete(metrics={"sharpe": 1.0}, returns=_series(3))
        dying = run.begin(params={"k": 2})  # dies while computing this one
        run._fh.close()             # process death: no close row, flock released
        # In a real crash the token dies with the process; in this one test process it
        # would leak into the next test, so the simulated death clears it too.
        trials._clear_token(dying)
        if torn:
            with open(run.path, "ab") as f:
                f.write(torn)
        return run.path

    def test_orphan_counts_as_a_trial(self):
        path = self._crash()
        r = trials.verify_shard(path)
        self.assertEqual((r.intents, r.orphans, r.closed), (2, 1, False))
        self.assertEqual(trials.family_counts(self.dir)["fam:test"]["intents"], 2)

    def test_require_closed_flags_unclosed_run(self):
        self._crash()
        reports = trials.verify_ledger(self.dir, require_closed=True)
        self.assertFalse(reports[0].ok)

    def test_seal_closes_and_keeps_the_count(self):
        path = self._crash()
        trials.seal(path)
        r = trials.verify_shard(path)
        self.assertEqual(r.errors, [])
        self.assertEqual((r.close_status, r.intents, r.orphans), ("crashed", 2, 1))

    def test_seal_drops_only_a_torn_tail(self):
        path = self._crash(torn=b'{"v":1,"seq":4,"prev":"x","ty')
        self.assertTrue(trials.verify_shard(path).torn_tail)
        msg = trials.seal(path)
        self.assertIn("dropped 1 torn row", msg)
        r = trials.verify_shard(path)
        self.assertEqual(r.errors, [])
        self.assertEqual(r.intents, 2)

    def test_empty_shard_is_reported_and_not_sealable(self):
        self.dir.mkdir(parents=True)
        path = self.dir / f"{trials.new_run_id()}.jsonl"
        path.write_bytes(b'{"v":1,"seq":0,"pr')  # torn run_open
        self.assertFalse(trials.verify_shard(path).ok)
        with self.assertRaises(LedgerError):
            trials.seal(path)

    def test_seal_refuses_a_live_run(self):
        with self.run_() as run:
            with self.assertRaises(LedgerError):
                trials.seal(run.path)

    def test_seal_refuses_a_closed_run(self):
        with self.run_():
            pass
        with self.assertRaises(LedgerError):
            trials.seal(self.only_shard())


class TestAppendOnlyHistory(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self.git("init", "-q", "-b", "base")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        self.ledger = self.repo / trials.LEDGER_REL
        with open_run(producer="t", family="f", ledger_dir=self.ledger, repo=self.repo) as run:
            run.begin(params={"k": 1}).complete(metrics={}, returns=_series(3))
        self.shard = run.path
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")
        self.git("checkout", "-q", "-b", "work")

    def tearDown(self):
        self._tmp.cleanup()

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True)

    def check(self):
        return trials.verify_append_only("base", repo=self.repo)

    def test_untouched_history_passes(self):
        self.assertEqual(self.check(), [])

    def test_new_run_is_fine(self):
        with open_run(producer="t", family="f", ledger_dir=self.ledger, repo=self.repo) as run:
            run.begin(params={"k": 2}).complete(metrics={})
        self.assertEqual(self.check(), [])

    def test_deleted_shard_is_a_violation(self):
        self.shard.unlink()
        self.assertTrue(any("deleted" in p for p in self.check()))

    def test_rewritten_shard_is_a_violation(self):
        self.shard.write_text(self.shard.read_text().replace('"k":1', '"k":2'))
        self.assertTrue(any("rewritten" in p for p in self.check()))

    def test_changed_artifact_is_a_violation(self):
        art = next((self.ledger / trials.ARTIFACTS).glob("*.json.gz"))
        art.write_bytes(art.read_bytes() + b"x")
        self.assertTrue(any("changed since" in p and "artifacts" in p for p in self.check()))

    def test_docs_beside_the_ledger_stay_editable(self):
        readme = self.ledger / "README.md"
        readme.write_text("v1\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "readme")
        self.git("branch", "-f", "base")
        readme.write_text("rewritten\n")
        self.assertEqual(self.check(), [])

    def test_committed_then_deleted_on_the_branch_is_caught(self):
        """Round-2 red team (5b'/3b'): a record committed on the branch, then removed
        before merge, is absent from the merge-base too, so only a walk sees it."""
        with open_run(producer="t", family="f", ledger_dir=self.ledger, repo=self.repo) as run:
            run.begin(params={"k": 9}).complete(metrics={})
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "a losing run")
        run.path.unlink()
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "tidy up")
        self.assertTrue(any("deleted" in p and "this branch" in p for p in self.check()))

    def test_committed_then_rewritten_in_the_working_tree_is_caught(self):
        with open_run(producer="t", family="f", ledger_dir=self.ledger, repo=self.repo) as run:
            run.begin(params={"k": 9}).complete(metrics={})
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "run")
        run.path.write_text(run.path.read_text().replace('"k":9', '"k":8'))
        self.assertTrue(any("rewritten" in p for p in self.check()))

    def test_unknown_ref_fails_loudly(self):
        self.assertTrue(trials.verify_append_only("no-such-ref", repo=self.repo))

    def test_code_state_sees_dirty_tree_but_not_its_own_ledger(self):
        clean = trials.code_state(self.repo)
        self.assertEqual((clean["dirty"], clean["error"]), (False, None))
        with open_run(producer="t", family="f", ledger_dir=self.ledger, repo=self.repo):
            pass
        self.assertFalse(trials.code_state(self.repo)["dirty"])
        (self.repo / "new_lab.py").write_text("print(1)\n")
        dirty = trials.code_state(self.repo)
        self.assertTrue(dirty["dirty"])
        self.assertRegex(dirty["diff_sha256"], r"^[0-9a-f]{64}$")

    def test_a_runs_new_data_is_named_with_its_hash_not_counted_as_code(self):
        """A snapshot written just before a run opens (manifest and payload) is data: the
        code stays clean, and the record names each file with the hash of its bytes, until
        the data is committed."""
        sha = "ab" * 32
        data = self.repo / trials.DATA_REL
        data.mkdir(parents=True)
        (data / f"DS-{sha}.json").write_text('{"sha": "%s"}\n' % sha)
        (data / f"DS-{sha}.csv.gz").write_bytes(gzip.compress(b"date,ticker,close\n"))
        state = trials.code_state(self.repo)
        self.assertEqual((state["dirty"], state["diff_sha256"], state["error"]), (False, None, None))
        self.assertEqual(state["new_data"], {
            f"docs/research/data/DS-{sha}{ext}": hashlib.sha256((data / f"DS-{sha}{ext}").read_bytes()).hexdigest()
            for ext in (".csv.gz", ".json")})
        self.assertFalse(trials.committed_clean(state))
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "data")
        state = trials.code_state(self.repo)
        self.assertEqual((state["dirty"], state["new_data"]), (False, {}))
        self.assertTrue(trials.committed_clean(state))

    def test_only_content_addressed_files_directly_in_the_data_directory_are_data(self):
        sha = "cd" * 32
        for rel in ("docs/research/data/notes.json",          # not content-addressed
                    f"docs/research/data/sub/DS-{sha}.json",   # below the data directory
                    f"src/DS-{sha}.json",                       # a data name in the code tree
                    f"docs/research/data/DS-{sha[:-1]}.json",   # 63 hex digits
                    f"docs/research/data/ds-{sha}.json"):       # not a store prefix
            with self.subTest(rel=rel):
                path = self.repo / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("{}\n")
                state = trials.code_state(self.repo)
                self.assertEqual((state["dirty"], state["new_data"]), (True, {}))
                self.assertFalse(trials.committed_clean(state))
                path.unlink()

    def test_a_committed_data_file_rewritten_is_dirty_code(self):
        """Content-addressed files never change, so a tracked one that differs from HEAD is
        a modified tree (a manifest can steer a run), not new data."""
        path = self.repo / trials.DATA_REL / f"CEFNAV-{'ef' * 32}.json"
        path.parent.mkdir(parents=True)
        path.write_text('{"category": {"PHYS": "gold"}}\n')
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "data")
        path.write_text('{"category": {"PHYS": "silver"}}\n')
        state = trials.code_state(self.repo)
        self.assertEqual((state["dirty"], state["new_data"]), (True, {}))
        self.assertFalse(trials.committed_clean(state))

    def test_a_record_from_before_new_data_keeps_its_meaning(self):
        """Old records carry no ``new_data``; their ``dirty`` already covered data."""
        old = {"sha": "a" * 40, "dirty": False, "diff_sha256": None, "error": None}
        self.assertTrue(trials.committed_clean(old))
        self.assertFalse(trials.committed_clean({**old, "dirty": True}))
        self.assertFalse(trials.committed_clean({**old, "sha": None}))
        self.assertFalse(trials.committed_clean(None))


class TestCli(LedgerCase):
    def setUp(self):
        super().setUp()
        self._orig = trials.LEDGER_DIR
        trials.LEDGER_DIR = self.dir

    def tearDown(self):
        trials.LEDGER_DIR = self._orig
        super().tearDown()

    def test_verify_exit_codes(self):
        with self.run_() as run:
            run.begin(params={"k": 1}).complete(metrics={})
        self.assertEqual(trial_ledger.main(["verify", "--require-closed"]), 0)
        path = self.only_shard()
        path.write_text(path.read_text().replace('"k":1', '"k":7'))
        self.assertEqual(trial_ledger.main(["verify"]), 1)

    def test_stats_and_show_run(self):
        with self.run_() as run:
            run.begin(params={"k": 1}).complete(metrics={})
        self.assertEqual(trial_ledger.main(["stats", "--json"]), 0)
        self.assertEqual(trial_ledger.main(["show", run.run_id]), 0)


class RelativeAgainstABenchmarkTests(unittest.TestCase):
    """`trial_ledger.py relative` re-judges a recorded search from the committed ledger alone."""

    BENCHMARK = "TR-20261006T005053Z-9336581d#0"   # the static 60/40 reference (F404704)
    SEARCH = "TR-20261006T005054Z-9e4bbccf"        # the 27-point ETF-timing grid

    def _run(self, *argv):
        import contextlib
        import io
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = trial_ledger.main(["relative", *argv])
        return code, out.getvalue()

    def test_the_recorded_etf_timing_verdict_recomputes(self):
        code, out = self._run(self.BENCHMARK, self.SEARCH, "--prior", "30")
        self.assertEqual(code, 0, out)
        self.assertIn("members     27 trial(s) from 1 run(s), 4861 sessions", out)
        self.assertIn("best        TR-20261006T005054Z-9e4bbccf#13  active Sharpe +0.02", out)
        self.assertIn("SPA         family p 0.90 / 0.90 / 0.90 at mean blocks 20 / 63 / 126", out)
        self.assertIn("active DSR  0.0003  (SR0 0.81; N 39.0 = 9.0 effective + 30 declared prior"
                      " + 0 unknown-result)", out)

    def test_a_registered_candidate_is_judged_instead_of_the_best(self):
        """F404706 records H404701's registered point, not the family's top member."""
        code, out = self._run("TR-20261006T012341Z-86834435#0", "TR-20261006T012346Z-0af751b2",
                              "--prior", "4", "--candidate", "TR-20261006T012346Z-0af751b2#0")
        self.assertEqual(code, 0, out)
        self.assertIn("candidate   TR-20261006T012346Z-0af751b2#0  active Sharpe +1.05", out)
        self.assertIn("active DSR  1.0000  (SR0 0.23; N 8.0", out)
        self.assertIn("candidate p 0.0000 / 0.0000 / 0.0000", out)

    def test_a_candidate_outside_the_members_is_refused(self):
        code, out = self._run(self.BENCHMARK, self.SEARCH, "--candidate", "TR-20261006T012346Z-0af751b2#0")
        self.assertEqual(code, 1)
        self.assertIn("not a member", out)
        self.assertNotIn("superseded", out)   # it was never a member, so it was not superseded

    def test_the_prior_each_run_declared_is_read_from_the_ledger(self):
        code, out = self._run(self.BENCHMARK, self.SEARCH)
        self.assertEqual(code, 0, out)
        self.assertIn("prior       30 (recorded in TR-20261006T005054Z-9e4bbccf's run_open)", out)
        self.assertIn("N 39.0 = 9.0 effective + 30 declared prior", out)

    def test_a_family_judged_on_another_series_is_flagged(self):
        """levered_trend is judged on the vol-matched series: plain active figures are not its verdict."""
        code, out = self._run("TR-20261008T152822Z-80310298#0", "TR-20261008T152830Z-b81f40c2")
        self.assertEqual(code, 0, out)
        self.assertIn("judged on the vol_matched series", out)

    def test_members_at_another_cost_multiple_are_refused(self):
        """A 2x-cost benchmark against a 1x member would push F366204's SPA p under 0.05."""
        code, out = self._run("TR-20261009T073554Z-595fcf48#0", "TR-20261009T073545Z-b39f895c")
        self.assertEqual(code, 1, out)
        self.assertIn("another cost multiple or on other data", out)

    def test_the_benchmark_is_never_its_own_member(self):
        code, out = self._run(self.BENCHMARK, self.BENCHMARK)
        self.assertEqual(code, 1, out)
        self.assertIn("other than the benchmark", out)

    def test_a_superseded_rerun_of_the_same_spec_is_left_out(self):
        """F366204: the look-ahead run a23cff09 was re-run as b39f895c; only the latter counts."""
        code, out = self._run("TR-20261009T073344Z-da2b0d8d#0", "TR-20261009T073345Z-a23cff09",
                              "TR-20261009T073545Z-b39f895c")
        self.assertEqual(code, 0, out)
        self.assertIn("1 superseded re-run(s) of the same point left out", out)
        self.assertIn("best        TR-20261009T073545Z-b39f895c#0  active Sharpe +0.57", out)

    def test_another_familys_benchmark_is_refused(self):
        code, out = self._run("TR-20261008T153153Z-6f16b963#0", "TR-20261008T153036Z-4d90226a")
        self.assertEqual(code, 1, out)
        self.assertIn("is not the recorded benchmark of", out)

    def test_a_benchmark_outside_a_reference_family_is_refused(self):
        """Hourly families carry no .vN suffix; one grid point is not another's benchmark."""
        code, out = self._run("TR-20260923T034707Z-49728e9d#0", "TR-20260923T034707Z-49728e9d#3")
        self.assertEqual(code, 1, out)
        self.assertIn("not a trial of a recorded *_reference family", out)

    def test_a_reference_family_run_given_as_a_member_is_refused(self):
        """The benchmark's own aborted earlier attempt must not join N as an unknown result."""
        code, out = self._run("TR-20261009T073344Z-da2b0d8d#0", "TR-20261009T073545Z-b39f895c",
                              "TR-20261009T073311Z-e33a7969")
        self.assertEqual(code, 1, out)
        self.assertIn("is not the recorded benchmark of cef_etf_tilt_reference.v1", out)

    def test_a_constant_difference_has_no_active_variance(self):
        import numpy as np
        import pandas as pd
        scale = 0.01                               # a benchmark's daily volatility
        offset = pd.Series([-0.00075] * 50) + 4e-19 * pd.Series(range(50))
        self.assertTrue(trial_ledger._no_active_variance(offset, scale))
        # The same 60/40 summed in another order: zero-mean float noise, not an active series.
        rng = np.random.default_rng(0)
        x, y = pd.Series(rng.normal(4e-4, .012, 4000)), pd.Series(rng.normal(1e-4, .004, 4000))
        noise = (0.6 * (x - y) + y) - (0.6 * x + 0.4 * y)
        self.assertLess(noise.abs().max(), 1e-16)
        self.assertTrue(trial_ledger._no_active_variance(noise, scale))
        self.assertFalse(trial_ledger._no_active_variance(pd.Series([0.001, -0.002, 0.0005, 0.003]), scale))
        self.assertTrue(trial_ledger._no_active_variance(pd.Series([0.001]), scale))   # one session

    # F366204's tilt and its leave-one-out diagnostics share terms and family; each run's
    # run_open says whether it is a diagnostic, and a diagnostic has its own benchmark.
    def test_a_leave_one_out_benchmark_is_not_the_searchs_benchmark(self):
        code, out = self._run("TR-20261009T073647Z-1dcde94a#0", "TR-20261009T073545Z-b39f895c",
                              "--prior", "24")
        self.assertEqual(code, 1, out)
        self.assertIn("is the 'diagnostic: leave out convertibles' diagnostic", out)
        self.assertIn("TR-20261009T073545Z-b39f895c (not a diagnostic)", out)

    def test_diagnostic_runs_are_not_judged_against_the_reference(self):
        code, out = self._run("TR-20261009T073344Z-da2b0d8d#0", "TR-20261009T073545Z-b39f895c",
                              "TR-20261009T073646Z-1193e223", "TR-20261009T073648Z-df41be78",
                              "--prior", "24")
        self.assertEqual(code, 1, out)
        self.assertIn("TR-20261009T073646Z-1193e223 (diagnostic: leave out convertibles)", out)
        self.assertIn("TR-20261009T073648Z-df41be78 (diagnostic: leave out em_income)", out)

    def test_a_diagnostic_is_judged_against_its_own_benchmark(self):
        code, out = self._run("TR-20261009T073647Z-1dcde94a#0", "TR-20261009T073646Z-1193e223",
                              "--prior", "24")
        self.assertEqual(code, 0, out)
        self.assertIn("best        TR-20261009T073646Z-1193e223#0  active Sharpe +0.51", out)

    def test_an_exact_replay_of_the_benchmark_judges_as_the_benchmark_does(self):
        """tools/domain_search.py latest() itself picks F366204's beta-exposure replay of its
        benchmark when it is the newest; it reproduces the recorded verdict."""
        code, out = self._run("TR-20261009T114609Z-c92160d2#0", "TR-20261009T073545Z-b39f895c",
                              "--prior", "24")
        self.assertEqual(code, 0, out)
        self.assertIn("best        TR-20261009T073545Z-b39f895c#0  active Sharpe +0.57", out)
        self.assertIn("SPA         family p 0.05 / 0.06 / 0.05", out)
        self.assertIn("active DSR  0.9674", out)

    def test_later_diagnostic_runs_are_not_named_but_replays_are(self):
        code, out = self._run("TR-20261009T073344Z-da2b0d8d#0", "TR-20261009T073545Z-b39f895c",
                              "--prior", "24")
        self.assertEqual(code, 0, out)
        self.assertIn("TR-20261009T083439Z-0e5c4ce9#0", out)     # a beta-exposure replay of the point
        self.assertNotIn("TR-20261009T073644Z-43f2a862", out)    # the weights diagnostic

    @staticmethod
    def _toy_record(run, t, fam, cls, params, cost=1.0):
        return trials.TrialRecord(
            run_id=run, trial=t, family=fam, hypothesis=None, producer="p", code={},
            spec_hash=f"{run}{t}", status="ok", metrics={}, returns_sha="x", bundle_sha="b",
            opened_at=run,
            spec={"params": {"class": cls, "params": params, "cost_multiple": cost},
                  "data": {"snapshot": "S", "start": "2015-01-01", "end": "2022-01-01"}})

    def _toy(self, runs, series, *argv):
        """`relative` over a synthetic ledger: ``runs`` maps a run id to (its run_open
        context, its trial records); ``series`` maps a trial key to its daily returns."""
        import contextlib
        import io
        from unittest import mock
        records = [r for _, recs in runs.values() for r in recs]
        with tempfile.TemporaryDirectory() as d:
            for run_id, (context, _) in runs.items():
                (Path(d) / f"{run_id}.jsonl").write_text(json.dumps(
                    {"type": "run_open", "run_id": run_id, "context": context}) + "\n", encoding="utf-8")
            out = io.StringIO()
            with mock.patch.object(trials, "LEDGER_DIR", Path(d)), \
                    mock.patch.object(trials, "iter_trials", side_effect=lambda *a, **k: iter(records)), \
                    mock.patch.object(trials, "load_returns", side_effect=lambda rs, *a, **k: {
                        r.key: series[r.key] for r in rs if r.key in series}), \
                    contextlib.redirect_stdout(out):
                code = trial_ledger.main(["relative", *argv])
        return code, out.getvalue()

    def test_a_member_flat_against_the_benchmark_is_left_out_of_every_statistic(self):
        rng = np.random.default_rng(1)
        idx = pd.bdate_range("2015-01-01", periods=2000)
        bench = pd.Series(rng.normal(3e-4, 0.01, len(idx)), index=idx)
        R, A, B = ("TR-20990101T000000Z-aaaaaaaa", "TR-20990101T000001Z-bbbbbbbb",
                   "TR-20990101T000002Z-cccccccc")
        ref = self._toy_record(R, 0, "toy_reference.v1", "bench", {})
        real, low = (self._toy_record(A, 0, "toy.v1", "tilt", {"k": 1}),
                     self._toy_record(A, 1, "toy.v1", "tilt", {"k": 2}))
        high = self._toy_record(B, 0, "toy.v1", "tilt", {"k": 3})
        series = {ref.key: bench, real.key: bench + rng.normal(2e-4, 0.002, len(idx)),
                  low.key: bench - 0.00075 + 4e-19 * np.arange(len(idx)),
                  high.key: bench + 0.00075 + 4e-19 * np.arange(len(idx))}
        runs = {R: ({"role": "reference"}, [ref]), A: ({}, [real, low]),
                B: ({"prior_search_trials": 9}, [high])}
        _, alone = self._toy({R: runs[R], A: ({}, [real])}, series, ref.key, A, "--prior", "9")
        code, out = self._toy(runs, series, ref.key, A, B)
        self.assertEqual(code, 0, out)
        self.assertIn(f"left out as equal to the benchmark up to a constant (no active variance): "
                      f"{low.key}, {high.key}", out)
        self.assertIn(f"best        {real.key}", out)
        # Every member of B is flat, but B declared the prior search, so it still counts.
        self.assertIn(f"prior       9 (recorded in {B}'s run_open)", out)
        dsr = lambda text: next(l for l in text.splitlines() if l.startswith("active DSR"))
        self.assertEqual(dsr(out), dsr(alone))
        code, out = self._toy(runs, series, ref.key, A, B, "--candidate", high.key)
        self.assertEqual(code, 1, out)
        self.assertIn(f"REFUSED: {high.key} differs from the benchmark by a constant", out)
        code, out = self._toy({R: runs[R], B: runs[B]}, series, ref.key, B)
        self.assertEqual(code, 1, out)
        self.assertIn("REFUSED: every member differs from the benchmark by a constant", out)

    def test_a_cost_stress_run_is_judged_against_a_reference_runs_benchmark_at_its_cost(self):
        """tools/domain_search.py stress() reuses an existing 2x benchmark, here one a
        reference run recorded, and records its own members under the role cost_stress."""
        rng = np.random.default_rng(2)
        idx = pd.bdate_range("2015-01-01", periods=1500)
        bench = pd.Series(rng.normal(3e-4, 0.01, len(idx)), index=idx)
        R, S = "TR-20990101T000000Z-aaaaaaaa", "TR-20990101T000003Z-dddddddd"
        ref = self._toy_record(R, 1, "toy_reference.v1", "bench", {}, cost=2.0)
        member = self._toy_record(S, 0, "toy.v1", "tilt", {"k": 1}, cost=2.0)
        code, out = self._toy({R: ({"role": "reference"}, [ref]), S: ({"role": "cost_stress"}, [member])},
                              {ref.key: bench, member.key: bench + rng.normal(1e-4, 0.002, len(idx))},
                              ref.key, S, "--prior", "0")
        self.assertEqual(code, 0, out)
        self.assertIn(f"best        {member.key}", out)

    def test_an_unknown_benchmark_is_refused(self):
        code, out = self._run("TR-nothing#0", self.SEARCH)
        self.assertEqual(code, 1)
        self.assertIn("REFUSED", out)

    def test_a_member_scored_on_other_sessions_is_refused(self):
        """Two series on different windows are not comparable; the tool must not intersect them."""
        code, out = self._run(self.BENCHMARK, "TR-20261006T034817Z-5245a64f#3")  # a CEF-discount trial
        self.assertEqual(code, 1, out)
        self.assertIn("not comparable", out)  # other data, or other sessions


try:  # commit signing off for throwaway test repositories (tests/_git_isolation.py)
    from tests import _git_isolation  # noqa: F401,E402
except ImportError:  # run as a script from tests/
    import _git_isolation  # noqa: F401,E402


if __name__ == "__main__":
    unittest.main()
