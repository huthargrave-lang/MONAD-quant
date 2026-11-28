"""docs/REPRODUCE.md R22: the recorded daily verdicts that recompute from the committed ledger.

The index claims 25 findings' statistics are printed again by `tools/trial_ledger.py relative`
from committed return series alone, and tables what each command prints. Two of the commands
carry expected output that tests/tutorial_check.py holds; the other 23 sat in an unexecuted
block whose figures were checked once, by hand. This runs every command and holds its output
to the table, so the table is a tested claim rather than a dated one.

It also holds the section's prose to the table and the ledger (the counts and findings named in
"Shows", the SR0 list, the priors), runs the vol-matched recipe against its expected block, and
holds the vol-matched figures in the table and prose to that block.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import shlex
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "docs" / "REPRODUCE.md"
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}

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


def _prose(section: str) -> str:
    return " ".join(section.split())


def _commands(section: str) -> dict[str, list[str]]:
    """The final `text` block: '# F...' headers, each followed by one command."""
    start = section.rindex("```text\n# F") + len("```text\n")
    block = section[start:section.index("```", start)]
    commands, finding = {}, None
    for line in block.splitlines():
        if line.startswith("# "):
            finding = line[2:].strip()
        elif line.strip():
            if not finding or finding in commands:   # not `assert`: it must hold under -O
                raise ValueError(f"one command per finding: {line}")
            commands[finding] = shlex.split(line)
    return commands


def _table(section: str) -> dict[str, tuple[str, str, str]]:
    """Finding -> (Family column, Printed column, Reproduces? column), one row per finding."""
    rows = {}
    for line in section.splitlines():
        m = re.match(r"\| `(F\d+)` \| `([^`]+)` \| ([^|]+) \|", line)
        if m:
            if m.group(1) in rows:
                raise ValueError(f"two table rows for {m.group(1)}")
            rows[m.group(1)] = (m.group(2), m.group(3).strip(),
                                line.rstrip().rstrip("|").rsplit("|", 1)[1].strip())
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


def _recipe_output(section: str) -> dict[str, dict]:
    """The vol-matched recipe's expected output, by finding: {'sharpe': {label: value},
    'spa': (p, p, p)}. tests/tutorial_check.py holds that block to what the recipe prints."""
    marker = "<!-- tutorial: expected -->\n```text\n"
    start = section.index(marker + "F404737\n") + len(marker)
    out, current = {}, None
    for line in section[start:section.index("```", start)].splitlines():
        if re.fullmatch(r"F\d+", line):
            current = out.setdefault(line, {"sharpe": {}, "spa": None})
        elif "vol-matched Sharpe" in line:
            label, value = re.fullmatch(r"  (.+?) +vol-matched Sharpe ([+-]\d\.\d\d)", line).groups()
            current["sharpe"][label] = value
        else:
            current["spa"] = re.search(r"SPA[^:]*: (\S+) / (\S+) / (\S+)$", line).groups()
    return out


def _figures(text: str) -> list[str]:
    """Signed two-decimal figures, the minus sign (−) read as a hyphen."""
    return [n.replace("−", "-") for n in re.findall(r"[−+-]\d\.\d\d\b", text)]


class TheIndexAgreesWithItselfTests(unittest.TestCase):
    """Cheap: the ledger is read only for its run_open rows."""

    def test_every_finding_in_the_table_has_one_command_and_no_other(self):
        section = _section()
        self.assertEqual(sorted(_table(section)), sorted(_commands(section)))
        self.assertEqual(len(_commands(section)), 25)

    def test_the_shows_counts_are_the_tables(self):
        section = _section()
        verdicts = [r for _, _, r in _table(section).values()]
        yes = [r for r in verdicts if r.startswith("yes")]
        candidate = sum(1 for r in yes if r.startswith("yes, with `--candidate`"))
        cash = sum(1 for r in yes if r.startswith("yes, from a recovered cash leg"))
        prose = _prose(section)
        claim = f"**Shows:** {len(yes)} of the {len(verdicts)} verdicts recompute"
        self.assertTrue(claim in prose, f"R22's prose does not say {claim!r}")
        parts = re.search(r"alone: (\w+) with `relative` as it stands, (\w+) \(H404701's\) once "
                          r"`--candidate`.*? and the (\w+) judged on the \*\*vol-matched\*\*", prose)
        self.assertIsNotNone(parts, "the Shows breakdown is not where this test looks for it")
        said = [int(w) if w.isdigit() else NUMBER_WORDS[w] for w in parts.groups()]
        self.assertEqual(said, [len(yes) - candidate - cash, candidate, cash])
        self.assertEqual(len(verdicts) - len(yes), sum(1 for r in verdicts if r.startswith("partly")))

    def test_the_findings_the_shows_paragraph_names_are_the_tables(self):
        section = _section()
        rows, prose = _table(section), _prose(section)
        shows = prose[prose.index("**Shows:**"):prose.index("**Does not show:**")]
        kind = lambda *starts: sorted(f for f, (_, _, r) in rows.items() if r.startswith(starts))
        vol = re.search(r"\*\*vol-matched\*\* series \(`(F\d+)` [^,]+, `(F\d+)` ", shows)
        self.assertIsNotNone(vol)
        self.assertEqual(sorted(vol.groups()), kind("yes, from a recovered cash leg"))
        partly = re.search(r"For `(F\d+)` the statistics recompute but", shows)
        self.assertIsNotNone(partly)
        self.assertEqual([partly[1]], kind("partly"))
        edge = re.search(r"\(the (\w+) edge cases, ([^)]*), are spelled out in the table\)", shows)
        self.assertIsNotNone(edge)
        named = re.findall(r"`(F\d+)`", edge[2])
        self.assertEqual(named, kind("yes (", "yes, to rounding"))
        self.assertEqual(NUMBER_WORDS.get(edge[1], edge[1]), len(named))

    def test_the_sr0_observation_names_exactly_the_rows_whose_sr0_is_zero(self):
        section = _section()
        zero = [f for f, (_, printed, _) in _table(section).items() if "(SR0 0.00)" in printed]
        m = re.search(r"in the (\d+) rows whose SR0 is 0\.00 \(([^)]*)\)", _prose(section))
        self.assertIsNotNone(m, "the SR0 observation is not where this test looks for it")
        self.assertEqual((int(m[1]), re.findall(r"`(F\d+)`", m[2])), (len(zero), zero))

    def test_every_command_gives_the_prior_the_index_says_the_ledger_records(self):
        """Each command passes --prior; the prose says the latest member run's run_open
        records the same value for all but the finding it names, and what that one records."""
        section = _section()
        m = re.search(r"which agrees for (\d+) of the 25; for `(F\d+)` the recorded verdict "
                      r"charged H404701's registered (\d+), while the tax-loss run itself "
                      r"declared (\d+)", _prose(section))
        self.assertIsNotNone(m, "the prior sentence is not where this test looks for it")
        differ = {}
        for finding, argv in _commands(section).items():
            with self.subTest(finding=finding):
                self.assertEqual(argv[:3], ["venv/bin/python", "tools/trial_ledger.py", "relative"])
                given = int(argv[argv.index("--prior") + 1])
                runs = [a.split("#")[0] for a in argv[4:argv.index("--prior")] if a.startswith("TR-")]
                declared = {}
                for run in runs:
                    with open(ROOT / "docs" / "research" / "trials" / f"{run}.jsonl",
                              encoding="utf-8") as fh:
                        ctx = json.loads(fh.readline()).get("context") or {}
                    if isinstance(ctx.get("prior_search_trials"), int):
                        declared[run] = ctx["prior_search_trials"]
                recorded = declared[max(declared)]   # as `relative` reads it when --prior is omitted
                if recorded != given:
                    differ[finding] = (given, recorded)
        self.assertEqual(25 - len(differ), int(m[1]))
        self.assertEqual(differ, {m[2]: (int(m[3]), int(m[4]))})

    def test_the_vol_matched_figures_are_the_recipes(self):
        section = _section()
        rows, recipe, prose = _table(section), _recipe_output(section), _prose(section)
        self.assertEqual(sorted(recipe), ["F404737", "F404738"])
        # F404737: the cell and the prose give the writeup's grid order; the recipe prints
        # ascending, each member under its label.
        cell = rows["F404737"][2]
        listed = _figures(cell[cell.index("vol-matched"):cell.index(", SPA")])
        self.assertEqual(sorted(map(float, listed)),
                         sorted(map(float, recipe["F404737"]["sharpe"].values())))
        spa = re.search(r"SPA (\S+) / (\S+) / (\S+);", cell).groups()
        self.assertEqual(spa, tuple(f"{float(p):.2f}" for p in recipe["F404737"]["spa"]))
        grid = re.search(r"the writeup lists them in grid order, (.+?)\. Its first", prose)[1]
        pairs = [(label, value.replace("−", "-"))
                 for label, value in re.findall(r"`([^`]+)` ([−+-]\d\.\d\d)", grid)]
        self.assertEqual(sorted(label for label, _ in pairs), sorted(recipe["F404737"]["sharpe"]))
        for label, value in pairs:
            self.assertEqual(recipe["F404737"]["sharpe"][label], value, label)
        self.assertEqual([value for _, value in pairs], listed, "the cell and the prose disagree")
        # F404738: the cell names each fund and the SPA on the negated series.
        cell = rows["F404738"][2]
        funds = {label: value.replace("−", "-")
                 for label, value in re.findall(r"([A-Z]{2,5}) ([−+-]\d\.\d\d)", cell)}
        self.assertEqual(funds, recipe["F404738"]["sharpe"])
        self.assertIn("SPA on the negated series " + " / ".join(recipe["F404738"]["spa"]), cell)


@unittest.skipUnless(HAVE_STACK, "needs numpy and pandas")
class TheVolMatchedRecipeRunsTests(unittest.TestCase):
    """tests/tutorial_check.py also runs it, but only where origin/development exists; this
    holds the recipe to its expected block in any clone."""

    def test_the_recipe_prints_its_expected_output(self):
        import subprocess
        section = _section()
        fence = "venv/bin/python - <<'EOF'\n"
        start = section.index(fence, section.index("The vol-matched recomputations for"))
        recipe = section[start + len(fence):section.index("\nEOF\n", start)]
        marker = "<!-- tutorial: expected -->\n```text\n"
        begin = section.index(marker + "F404737\n") + len(marker)
        expected = section[begin:section.index("```", begin)]
        run = subprocess.run([sys.executable, "-c", recipe], cwd=ROOT, capture_output=True,
                             text=True, timeout=600)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout, expected)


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


def _run(argv: list[str]) -> tuple[int, str, list[dict]]:
    """Run one command in-process; also return its SPA blocks, unrounded:
    [{'mean_block': 20, 'spa_pvalue': ..., 'candidate_pvalue': ...}, ...]."""
    if not _WORKER:
        _worker_init()
    tool, records = _WORKER["tool"], _WORKER["records"]
    from src.research import allocation_stats
    familywise, spa = allocation_stats.familywise, []

    def spy(*args, **kwargs):
        blocks = familywise(*args, **kwargs)
        spa[:] = [{k: b.get(k) for k in ("mean_block", "spa_pvalue", "candidate_pvalue")}
                  for b in blocks]
        return blocks
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), \
            mock.patch.object(tool.trials, "iter_trials", side_effect=lambda *a, **k: iter(records)), \
            mock.patch.object(allocation_stats, "familywise", side_effect=spy):
        code = tool.main(argv[2:])   # from "relative" on
    return code, buf.getvalue(), spa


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
            code, out, spa = results[finding]
            family, printed, reproduces = table[finding]
            with self.subTest(finding=finding):
                self.assertEqual(code, 0, out)
                self.assertNotIn("REFUSED", out)
                self.assertEqual(_printed(out), printed, out)
                benchmark = rf"^benchmark +\S+ +\({re.escape(family)}_reference\.v\d+\)$"
                self.assertIsNotNone(re.search(benchmark, out, re.M),
                                     f"the Family column, {family}, is not the benchmark's:\n{out}")
                self._hold_cited_pvalues(finding, reproduces, spa)

    def _hold_cited_pvalues(self, finding, cell, spa):
        """Each four-decimal p-value a reproducing row cites must be the one it names: 'the
        family p is a / b / c' (blocks 20 / 63 / 126), 'block N is x' (that block's family p) or
        'block N's candidate p, x'. F404729's "partly" cites the gate's p_gate precisely as not
        printed, so only rows that reproduce are held."""
        if not cell.startswith("yes"):
            return
        at = {b["mean_block"]: b for b in spa}
        fmt = lambda p: f"{p:.4f}"
        attributed = []
        for m in re.finditer(r"the family p is (\d\.\d{4}) / (\d\.\d{4}) / (\d\.\d{4})", cell):
            self.assertEqual(list(m.groups()), [fmt(b["spa_pvalue"]) for b in spa], finding)
            attributed += m.groups()
        for m in re.finditer(r"block (\d+)'s candidate p, (\d\.\d{4})", cell):
            self.assertEqual(m[2], fmt(at[int(m[1])]["candidate_pvalue"]), finding)
            attributed.append(m[2])
        for m in re.finditer(r"block (\d+) is (\d\.\d{4})", cell):
            self.assertEqual(m[2], fmt(at[int(m[1])]["spa_pvalue"]), finding)
            attributed.append(m[2])
        self.assertEqual(sorted(re.findall(r"\b\d\.\d{4}\b", cell)), sorted(attributed),
                         f"{finding} cites a p-value without saying which block it is")

if __name__ == "__main__":
    unittest.main()
