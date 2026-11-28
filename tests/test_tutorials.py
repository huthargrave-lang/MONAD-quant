"""Tutorials are executable: every command block runs and prints what the prose says.

`docs/tutorials/` is the first thing an outside researcher is pointed at, so a tutorial whose
commands have drifted from the tools is worse than none — it fails on the reader's first visit.
`tests/tutorial_check.py` runs each tutorial's ```bash blocks in order in one shell at the
repository root and compares them with the ```text blocks marked `<!-- tutorial: expected -->`.

The tests below run every tutorial, then show the checker is not vacuous: wrong output, a
command that writes into the checkout, a skipped block, and a tutorial with nothing to compare
are each handled the way the docstring of the tool promises. The last group keeps the tutorials
reachable from the two front doors (README.md and the research compendium).
"""
import io
import subprocess
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tests import tutorial_check  # noqa: E402

TUTORIALS = sorted((ROOT / "docs" / "tutorials").glob(tutorial_check.TUTORIAL_GLOB))


def _quiet_check(path, root=ROOT):
    buf = io.StringIO()
    with redirect_stdout(buf):
        ok = tutorial_check.check(path, root=root)
    return ok, buf.getvalue()


def _has_ref(ref):
    """Whether this clone has `ref` (a single-branch clone or a fork may lack origin/development)."""
    return subprocess.run(["git", "rev-parse", "--verify", "-q", ref], cwd=ROOT,
                          capture_output=True).returncode == 0


NEEDS_REF = "origin/development"
NO_REF_REASON = ("this clone has no origin/development ref (single-branch clone or fork); the "
                 "documents run `trial_ledger.py verify --against origin/development`. CI and a "
                 "normal clone have it; `git fetch origin development` adds it.")


def _write(tmp, name, text):
    path = Path(tmp) / name
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")
    return path


class EveryTutorialRunsTests(unittest.TestCase):
    def test_there_is_at_least_one_tutorial(self):
        self.assertTrue(TUTORIALS, "docs/tutorials/ holds no NN-*.md tutorial")

    def test_each_tutorial_runs_and_matches_its_expected_output(self):
        for path in TUTORIALS:
            with self.subTest(tutorial=path.name):
                if NEEDS_REF in path.read_text(encoding="utf-8") and not _has_ref(NEEDS_REF):
                    self.skipTest(NO_REF_REASON)
                ok, report = _quiet_check(path)
                self.assertTrue(ok, report)

    def test_each_tutorial_compares_real_output(self):
        for path in TUTORIALS:
            with self.subTest(tutorial=path.name):
                tutorial = tutorial_check.parse(path)
                compared = [b for b in tutorial.runnable if b.expected is not None]
                self.assertGreaterEqual(len(compared), 3,
                                        "a tutorial should pin at least three outputs")


class TheReproductionIndexRunsTests(unittest.TestCase):
    """docs/REPRODUCE.md's offline entries carry expected output; keep them true.

    Entries that need a live public fetch or a private snapshot are marked skip, so this
    asserts only what a clean checkout can verify — which is exactly the index's claim.
    """

    INDEX = ROOT / "docs" / "REPRODUCE.md"

    def test_its_offline_blocks_run_and_match(self):
        if not _has_ref(NEEDS_REF):
            self.skipTest(NO_REF_REASON)
        ok, report = _quiet_check(self.INDEX)
        self.assertTrue(ok, report)

    def test_it_pins_real_outputs_and_skips_what_needs_outside_data(self):
        index = tutorial_check.parse(self.INDEX)
        self.assertGreaterEqual(sum(1 for b in index.runnable if b.expected is not None), 6)
        self.assertGreaterEqual(sum(1 for b in index.blocks if b.skip), 3)

    def test_every_writeup_with_a_reproduce_line_is_classified(self):
        """A writeup that tells readers how to reproduce it must say, in the index, with what.

        The appendix of docs/REPRODUCE.md lists each writeup whose header carries a
        `**Reproduce...:**` command, by tool, with its input tier. A new one must be added
        there (CONTRIBUTING step 5 asks every Reproduce line to name its inputs).
        """
        import re
        index = self.INDEX.read_text(encoding="utf-8")
        missing_docs, missing_tools = [], set()
        for doc in sorted((ROOT / "docs" / "research").glob("*.md")):
            head = "\n".join(doc.read_text(encoding="utf-8", errors="ignore").splitlines()[:15])
            commands = re.findall(r"\*\*Reproduce[^*]*:\*\*\s*`([^`]+)`", head)
            if not commands:
                continue
            if "research/{}".format(doc.name) not in index:
                missing_docs.append(doc.name)
            for command in commands:
                tool = re.search(r"tools/[\w]+\.py", command)
                if tool and "`{}`".format(tool.group(0)) not in index:
                    missing_tools.add(tool.group(0))
        self.assertGreaterEqual(len(re.findall(r"\(research/[\w]+\.md\)", index)), 50)
        self.assertEqual(missing_docs, [],
                         "writeups with a Reproduce line that docs/REPRODUCE.md's appendix "
                         "does not classify: {}".format(missing_docs))
        self.assertEqual(sorted(missing_tools), [],
                         "tools named by a Reproduce line but absent from the appendix")

    def test_every_writeup_is_classified_somewhere(self):
        """A reader's question about any study — can I re-run it, with what? — must have an answer
        in the index: an entry, appendix A (writeups with a Reproduce line) or appendix B (the
        rest). A new writeup under docs/research/ must be added to one of them."""
        index = self.INDEX.read_text(encoding="utf-8")
        # The data-set table also links writeups, but naming a data set is not classifying a
        # writeup: search only the entries and the two appendices.
        entries_and_appendices = index[index.index("## Point-in-time events and corporate actions"):
                                       index.index("## Clean up")]
        index = entries_and_appendices
        missing = [doc.name for doc in sorted((ROOT / "docs" / "research").glob("*.md"))
                   if "research/{}".format(doc.name) not in index]
        self.assertEqual(missing, [], "writeups docs/REPRODUCE.md does not classify: {}".format(missing))

    def test_every_private_data_set_is_mapped_to_what_it_unlocks(self):
        """The 'What each private data set unlocks' table must list every private data set the
        inventory knows, so a reader holding one can find what it re-runs."""
        import re
        out = subprocess.run([sys.executable, str(ROOT / "tools" / "data_inventory.py")],
                             cwd=ROOT, capture_output=True, text=True).stdout
        private = re.findall(r"^(\w+)\s+([0-9a-f]{12})\s+\S+ MB\s+private", out, re.M)
        self.assertGreaterEqual(len(private), 25, out[-500:])
        index = self.INDEX.read_text(encoding="utf-8")
        missing = ["{}-{}".format(kind, sha[:8]) for kind, sha in private
                   if "`{}-{}`".format(kind, sha[:8]) not in index]
        self.assertEqual(missing, [], "private data sets the index does not map: {}".format(missing))

    def test_every_skipped_block_says_what_it_needs(self):
        """A block the check does not run must tell the reader why, in the visible text."""
        for block in tutorial_check.parse(self.INDEX).blocks:
            if block.skip:
                last = block.code.strip().splitlines()[-1]
                self.assertRegex(last, r"#\s*(public network|private snapshot|not obtainable)",
                                 "skipped block at line {} does not say what it needs".format(
                                     block.line))


class TheCheckerIsNotVacuousTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        subprocess.run(["git", "init", "-q", self.tmp], check=True)

    def test_wrong_expected_output_fails(self):
        path = _write(self.tmp, "t.md", """
            ```bash
            echo 12
            ```

            <!-- tutorial: expected -->
            ```text
            14
            ```
        """)
        ok, report = _quiet_check(path, root=Path(self.tmp))
        self.assertFalse(ok)
        self.assertIn("does not match", report)

    def test_a_failing_command_fails_and_stops_the_run(self):
        path = _write(self.tmp, "t.md", """
            ```bash
            echo before
            false
            ```

            <!-- tutorial: expected -->
            ```text
            before
            ```

            ```bash
            echo never
            ```
        """)
        ok, report = _quiet_check(path, root=Path(self.tmp))
        self.assertFalse(ok)
        self.assertIn("exited 1", report)
        self.assertIn("not reached", report)

    def test_a_crash_upstream_of_a_pipe_fails(self):
        """`tool | head -1` must not pass because head succeeded after tool crashed."""
        path = _write(self.tmp, "t.md", """
            ```bash
            python3 -c 'print("first line"); raise SystemExit(3)' | head -1
            ```

            <!-- tutorial: expected -->
            ```text
            first line
            ```
        """)
        ok, report = _quiet_check(path, root=Path(self.tmp))
        self.assertFalse(ok)
        self.assertIn("exited 3", report)

    def test_writing_into_the_checkout_fails(self):
        path = _write(self.tmp, "t.md", """
            ```bash
            touch left-behind.txt && echo done
            ```

            <!-- tutorial: expected -->
            ```text
            done
            ```
        """)
        ok, report = _quiet_check(path, root=Path(self.tmp))
        self.assertFalse(ok)
        self.assertIn("changed the checkout", report)

    def test_skipped_blocks_are_not_run(self):
        path = _write(self.tmp, "t.md", """
            <!-- tutorial: skip -->
            ```bash
            exit 7
            ```

            ```bash
            echo ran
            ```

            <!-- tutorial: expected -->
            ```text
            ran
            ```
        """)
        ok, report = _quiet_check(path, root=Path(self.tmp))
        self.assertTrue(ok, report)

    def test_state_carries_from_block_to_block(self):
        path = _write(self.tmp, "t.md", """
            ```bash
            VALUE=forty-two
            ```

            ```bash
            echo "$VALUE"
            ```

            <!-- tutorial: expected -->
            ```text
            forty-two
            ```
        """)
        ok, report = _quiet_check(path, root=Path(self.tmp))
        self.assertTrue(ok, report)

    def test_a_tutorial_with_nothing_to_compare_fails(self):
        path = _write(self.tmp, "t.md", """
            ```bash
            echo hello
            ```
        """)
        ok, report = _quiet_check(path, root=Path(self.tmp))
        self.assertFalse(ok)
        self.assertIn("vacuous", report)

    def test_an_expected_block_without_a_command_is_rejected(self):
        path = _write(self.tmp, "t.md", """
            <!-- tutorial: expected -->
            ```text
            orphan
            ```
        """)
        with self.assertRaises(ValueError):
            tutorial_check.parse(path)

    def test_one_failing_file_does_not_hide_the_others(self):
        """`tutorial_check.py` with no argument checks every tutorial; a failure in the first
        (tutorial 2 run without the venv, say) must not stop the later ones from reporting."""
        bad = _write(self.tmp, "01-bad.md", """
            ```bash
            echo 12
            ```

            <!-- tutorial: expected -->
            ```text
            14
            ```
        """)
        good = _write(self.tmp, "02-good.md", """
            ```bash
            echo 13
            ```

            <!-- tutorial: expected -->
            ```text
            13
            ```
        """)
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = tutorial_check.main([str(bad), str(good)])
        self.assertEqual(code, 1)
        self.assertIn("02-good.md", buf.getvalue(), "the second file was never checked")

    def test_a_file_that_does_not_parse_does_not_hide_the_others(self):
        bad = _write(self.tmp, "01-unclosed.md", """
            ```bash
            echo never closed
        """)
        good = _write(self.tmp, "02-good.md", """
            ```bash
            echo 13
            ```

            <!-- tutorial: expected -->
            ```text
            13
            ```
        """)
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = tutorial_check.main([str(bad), str(good)])
        self.assertEqual(code, 1)
        self.assertIn("01-unclosed.md", buf.getvalue())
        self.assertIn("unclosed code fence", buf.getvalue())
        self.assertIn("PASS", buf.getvalue(), "the parseable file after it was never checked")


class WildcardSemanticsTests(unittest.TestCase):
    def test_the_whole_output_must_match(self):
        self.assertTrue(tutorial_check.matches("a\nb\n", "a\nb\n"))
        self.assertFalse(tutorial_check.matches("a\n", "a\nb\n"))
        self.assertFalse(tutorial_check.matches("a\nb\n", "a\n"))

    def test_a_dots_line_spans_any_number_of_lines(self):
        self.assertTrue(tutorial_check.matches("a\n...\nz\n", "a\nz\n"))
        self.assertTrue(tutorial_check.matches("a\n...\nz\n", "a\nb\nc\nz\n"))
        self.assertFalse(tutorial_check.matches("a\n...\nz\n", "a\nb\n"))

    def test_inline_dots_span_text_within_one_line(self):
        self.assertTrue(tutorial_check.matches(".../events.sqlite3\n", "/tmp/x/events.sqlite3\n"))
        self.assertFalse(tutorial_check.matches(".../events.sqlite3\n", "/tmp/x/other.db\n"))
        self.assertFalse(tutorial_check.matches("a...b\n", "a\nb\n"))

    def test_trailing_whitespace_is_ignored_but_content_is_not(self):
        self.assertTrue(tutorial_check.matches("x\n", "x   \n"))
        self.assertFalse(tutorial_check.matches("x\n", "y\n"))


class TutorialsAreReachableTests(unittest.TestCase):
    def test_the_index_lists_every_tutorial(self):
        index = (ROOT / "docs" / "tutorials" / "README.md").read_text(encoding="utf-8")
        for path in TUTORIALS:
            with self.subTest(tutorial=path.name):
                self.assertIn(path.name, index)

    def test_readme_and_compendium_link_the_first_tutorial(self):
        first = TUTORIALS[0].name
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        compendium = (ROOT / "docs" / "research" / "README.md").read_text(encoding="utf-8")
        self.assertIn("docs/tutorials/" + first, readme)
        self.assertIn("../tutorials/" + first, compendium)

    def test_the_readme_links_it_near_the_top(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        position = readme.find("docs/tutorials/")
        self.assertNotEqual(position, -1)
        self.assertLess(position, readme.find("## What is in the base"),
                        "the tutorial link should sit in the README's opening, not deep in it")


if __name__ == "__main__":
    unittest.main()
