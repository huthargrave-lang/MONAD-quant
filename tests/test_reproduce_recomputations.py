"""docs/REPRODUCE.md R22: the recorded daily verdicts that recompute from the committed ledger.

The index claims 25 findings' statistics are printed again by `tools/trial_ledger.py relative`
from committed return series alone, and tables what each command prints. Two of the commands
carry expected output that tests/tutorial_check.py holds; the other 23 sat in an unexecuted
block whose figures were checked once, by hand. This runs every command and holds its output
to the table, so the table is a tested claim rather than a dated one.

It also holds the table, the command list and the "Shows" count to each other, and re-runs the
vol-matched recipe with the `F404737` parameters the prose gives, against the prose's figures.
"""

from __future__ import annotations

import contextlib
import io
import re
import shlex
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "docs" / "REPRODUCE.md"

try:
    import numpy  # noqa: F401
    import pandas  # noqa: F401
    HAVE_STACK = True
except ImportError:  # pragma: no cover - the CI install has both
    HAVE_STACK = False


def _section() -> str:
    text = INDEX.read_text(encoding="utf-8")
    start = text.index("### R22.")
    return text[start:text.index("\n---\n", start)]


def _commands(section: str) -> dict[str, list[str]]:
    """The final `text` block: '# F...' headers, each followed by one command."""
    start = section.rindex("```text\n# F") + len("```text\n")
    block = section[start:section.index("```", start)]
    commands, finding = {}, None
    for line in block.splitlines():
        if line.startswith("# "):
            finding = line[2:].strip()
        elif line.strip():
            assert finding and finding not in commands, f"one command per finding: {line}"
            commands[finding] = shlex.split(line)
    return commands


def _table(section: str) -> dict[str, tuple[str, str]]:
    """Finding -> (Printed column, Reproduces? column)."""
    rows = {}
    for line in section.splitlines():
        m = re.match(r"\| `(F\d+)` \| `[^`]+` \| ([^|]+) \|", line)
        if m:
            rows[m.group(1)] = (m.group(2).strip(), line.rstrip().rstrip("|").rsplit("|", 1)[1].strip())
    return rows


def _printed(out: str) -> str:
    """Reduce a `relative` report to the table's form:
    'best +0.13; SPA 0.88 / 0.86 / 0.86; DSR 0.0009 (SR0 0.83)', with a candidate's p in
    parentheses after the family's."""
    head = re.search(r"^(best|candidate)\s+\S+\s+active Sharpe ([+-]\d+\.\d\d)\s", out, re.M)
    spa = re.search(r"^SPA\s+family p (\S+) / (\S+) / (\S+) at mean blocks[^\n;]*"
                    r"(?:; candidate p (\S+) / (\S+) / (\S+))?$", out, re.M)
    dsr = re.search(r"^active DSR\s+(\S+)\s+\(SR0 (\S+);", out, re.M)
    if not (head and spa and dsr):
        return f"<unparsed: {out!r}>"
    text = f"{head[1]} {head[2]}; SPA {spa[1]} / {spa[2]} / {spa[3]}"
    if spa[4]:
        text += f" (candidate {spa[4]} / {spa[5]} / {spa[6]})"
    return text + f"; DSR {dsr[1]} (SR0 {dsr[2]})"


class TheIndexAgreesWithItselfTests(unittest.TestCase):
    """Cheap: no ledger is read."""

    def test_every_finding_in_the_table_has_one_command_and_no_other(self):
        section = _section()
        self.assertEqual(sorted(_table(section)), sorted(_commands(section)))
        self.assertEqual(len(_commands(section)), 25)

    def test_the_shows_count_is_the_tables(self):
        section = _section()
        verdicts = [r for _, r in _table(section).values()]
        yes = sum(1 for r in verdicts if r.startswith("yes"))
        prose = " ".join(section.split())
        claim = f"**Shows:** {yes} of the {len(verdicts)} verdicts recompute"
        self.assertTrue(claim in prose, f"R22's prose does not say {claim!r}")
        self.assertEqual(len(verdicts) - yes, sum(1 for r in verdicts if r.startswith("partly")))

    def test_every_command_is_a_relative_run_with_its_prior_given(self):
        for finding, argv in _commands(_section()).items():
            with self.subTest(finding=finding):
                self.assertEqual(argv[:3], ["venv/bin/python", "tools/trial_ledger.py", "relative"])
                self.assertIn("--prior", argv)


_WORKER: dict = {}


def _worker_init() -> None:
    """Read the ledger (and verify its hash chain) once per worker, not once per command: it
    cannot change between commands, and the chain has its own tests (R14)."""
    for path in (ROOT, ROOT / "tools"):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    import trial_ledger
    _WORKER["tool"] = trial_ledger
    _WORKER["records"] = list(trial_ledger.trials.iter_trials())


def _run(argv: list[str]) -> tuple[int, str]:
    if not _WORKER:
        _worker_init()
    tool, records = _WORKER["tool"], _WORKER["records"]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), mock.patch.object(
            tool.trials, "iter_trials", side_effect=lambda *a, **k: iter(records)):
        code = tool.main(argv[2:])   # from "relative" on
    return code, buf.getvalue()


@unittest.skipUnless(HAVE_STACK, "needs numpy and pandas")
class EveryR22CommandPrintsWhatTheTableSaysTests(unittest.TestCase):
    """25 runs of Hansen's SPA at 5,000 bootstrap draws each: about two minutes of CPU, spread
    over up to four worker processes."""

    def test_each_command_reproduces_its_row(self):
        from concurrent.futures import ProcessPoolExecutor
        import os
        section = _section()
        table = _table(section)
        commands = _commands(section)
        order = sorted(commands, key=lambda f: -len(commands[f]))   # the large families first
        with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1),
                                 initializer=_worker_init) as pool:
            results = dict(zip(order, pool.map(_run, [commands[f] for f in order])))
        for finding in commands:
            code, out = results[finding]
            with self.subTest(finding=finding):
                self.assertEqual(code, 0, out)
                self.assertNotIn("REFUSED", out)
                self.assertEqual(_printed(out), table[finding][0], out)


@unittest.skipUnless(HAVE_STACK, "needs numpy and pandas")
class TheLeveredTrendRecipeTests(unittest.TestCase):
    """The prose gives F404737's figures from the F404738 recipe with one line changed."""

    def test_the_recipe_with_the_levered_trend_terms_prints_the_prose_figures(self):
        section = _section()
        prose = " ".join(section.split())
        fence = "venv/bin/python - <<'EOF'\n"
        start = section.index(fence, section.index("The vol-matched recomputation for `F404738`"))
        recipe = section[start + len(fence):section.index("\nEOF\n", start)]
        old = re.search(r"^benchmark, search, sign = .+$", recipe, re.M)[0]
        new = re.search(r"`(benchmark, search, sign = [^`]+)`", prose)[1]
        self.assertNotEqual(old, new)
        out = subprocess.run([sys.executable, "-c", recipe.replace(old, new)], cwd=ROOT,
                             capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr)
        sharpes = re.findall(r"vol-matched Sharpe ([+-]\d\.\d\d)$", out.stdout, re.M)
        claimed = re.search(r"prints, in ascending order, (.+?) \(the writeup's", prose)[1]
        self.assertEqual(sharpes, [n.replace("−", "-") for n in re.findall(r"[−+-]\d\.\d\d", claimed)],
                         out.stdout)
        spa = re.search(r"^SPA: (\S+) / (\S+) / (\S+)$", out.stdout, re.M)
        self.assertIsNotNone(spa, out.stdout)
        claim = f"and SPA {spa[1]} / {spa[2]} / {spa[3]}."
        self.assertTrue(claim in prose, f"R22's prose does not say {claim!r}")


if __name__ == "__main__":
    unittest.main()
