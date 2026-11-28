#!/usr/bin/env python3
"""Run a tutorial's command blocks and compare them with its expected output.

A tutorial under ``docs/tutorials/`` is only useful if its commands still work and still
print what the prose says they print. This checker makes that a test instead of a hope:

* every fenced ```bash block is run, in document order, in **one** bash process started at
  the repository root (so a variable such as ``WORK`` set in one block is visible in the next);
* a ```bash block preceded by ``<!-- tutorial: skip -->`` is not run (a ``git clone`` of the
  repository itself, a long-running server, a step that needs the network);
* a ```text block preceded by ``<!-- tutorial: expected -->`` is the expected stdout of the
  most recent run block. The whole output must match: a line that is exactly ``...`` matches
  any number of lines, and ``...`` inside a line matches any text on that line;
* the run fails if any block exits non-zero, if any expected block does not match, or if the
  checkout's ``git status`` differs afterwards (tutorials must write only to disposable paths).

The markers are HTML comments, so they are invisible when the Markdown is rendered.

Usage::

    python3 tests/tutorial_check.py                      # every docs/tutorials/NN-*.md
    python3 tests/tutorial_check.py docs/tutorials/01-index-revision-to-corporate-action.md
    python3 tests/tutorial_check.py --list FILE          # show the parsed blocks, run nothing

Stdlib only. The blocks are run with ``set -euo pipefail``: stricter than a reader's interactive
shell in stopping at the first failing command, including a command that fails upstream of a
pipe (``tool | head -2`` fails if ``tool`` crashes after printing its first lines).
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]
TUTORIAL_DIR = ROOT / "docs" / "tutorials"
TUTORIAL_GLOB = "[0-9][0-9]-*.md"

SKIP_MARK = "<!-- tutorial: skip -->"
EXPECT_MARK = "<!-- tutorial: expected -->"
BLOCK_SENTINEL = "@@TUTORIAL-CHECK-BLOCK {}@@"
FENCE = re.compile(r"^(?P<indent>[ \t]*)(?P<fence>`{3,})(?P<info>[^`]*)$")


@dataclass
class Block:
    """One runnable bash block and the output it is expected to print."""

    line: int                      # 1-based line of the opening fence
    code: str
    skip: bool = False
    expected: Optional[str] = None
    expected_line: Optional[int] = None


@dataclass
class Tutorial:
    path: Path
    blocks: List[Block] = field(default_factory=list)

    @property
    def runnable(self) -> List[Block]:
        return [b for b in self.blocks if not b.skip]


@dataclass
class Result:
    block: Block
    output: str
    ok: bool
    reason: str = ""


def _dedent(lines: Sequence[str], indent: str) -> str:
    out = []
    for raw in lines:
        out.append(raw[len(indent):] if raw.startswith(indent) else raw.lstrip(" \t"))
    return "\n".join(out)


def parse(path: Path) -> Tutorial:
    """Parse the bash and expected-output blocks of one tutorial."""
    lines = path.read_text(encoding="utf-8").splitlines()
    tutorial = Tutorial(path=path)
    last_marker: Optional[str] = None
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        match = FENCE.match(lines[i])
        if match is None:
            if stripped in (SKIP_MARK, EXPECT_MARK):
                last_marker = stripped
            elif stripped:
                last_marker = None
            i += 1
            continue
        indent, fence = match.group("indent"), match.group("fence")
        info = match.group("info").strip().split()
        language = info[0] if info else ""
        start = i
        body: List[str] = []
        i += 1
        while i < len(lines) and not (
            lines[i].strip().startswith(fence) and lines[i].strip().strip("`") == ""
        ):
            body.append(lines[i])
            i += 1
        if i >= len(lines):
            raise ValueError(f"{path}:{start + 1}: unclosed code fence")
        i += 1  # past the closing fence
        text = _dedent(body, indent)
        if language == "bash":
            tutorial.blocks.append(
                Block(line=start + 1, code=text, skip=last_marker == SKIP_MARK)
            )
        elif last_marker == EXPECT_MARK:
            owner = next((b for b in reversed(tutorial.blocks) if not b.skip), None)
            if owner is None:
                raise ValueError(
                    f"{path}:{start + 1}: expected-output block has no runnable block before it"
                )
            if owner.expected is not None:
                raise ValueError(
                    f"{path}:{start + 1}: block at line {owner.line} already has expected output"
                )
            owner.expected, owner.expected_line = text, start + 1
        last_marker = None
    return tutorial


def _pattern(expected: str) -> "re.Pattern[str]":
    parts = []
    for line in expected.rstrip("\n").split("\n"):
        line = line.rstrip()
        if line.strip() == "...":
            parts.append(r"(?:[^\n]*\n)*?")
            continue
        pieces = [re.escape(piece) for piece in line.split("...")]
        parts.append(r"[^\n]*".join(pieces) + r"[ \t]*\n")
    return re.compile("".join(parts))


def matches(expected: str, actual: str) -> bool:
    """Whole-output match with ``...`` wildcards (see module docstring)."""
    normalized = "\n".join(line.rstrip() for line in actual.rstrip("\n").split("\n")) + "\n"
    if actual.strip() == "":
        normalized = ""
    return _pattern(expected).fullmatch(normalized) is not None


def _git_status(root: Path) -> Optional[str]:
    try:
        return subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"],
            cwd=root, capture_output=True, text=True, check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return None


def run(tutorial: Tutorial, root: Path = ROOT, timeout: int = 600) -> List[Result]:
    """Run every non-skipped block in one bash process; return one result per block."""
    blocks = tutorial.runnable
    if not blocks:
        raise ValueError(f"{tutorial.path}: no runnable bash blocks")
    script = ["set -euo pipefail"]
    for n, block in enumerate(blocks):
        script.append("printf '\\n%s\\n' '{}'".format(BLOCK_SENTINEL.format(n)))
        script.append(block.code)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", LC_ALL="C.UTF-8", LANG="C.UTF-8")
    before = _git_status(root)
    proc = subprocess.run(
        ["bash", "-c", "\n".join(script)],
        cwd=root, capture_output=True, text=True, timeout=timeout, env=env,
    )
    after = _git_status(root)
    chunks = re.split(r"\n@@TUTORIAL-CHECK-BLOCK (\d+)@@\n", "\n" + proc.stdout)
    outputs = {int(chunks[k]): chunks[k + 1] for k in range(1, len(chunks) - 1, 2)}
    reached = max(outputs) if outputs else -1
    results = []
    for n, block in enumerate(blocks):
        out = outputs.get(n)
        if out is None:
            results.append(Result(block, "", False, "not reached (an earlier block failed)"))
        elif n == reached and proc.returncode != 0:
            tail = "\n".join(proc.stderr.strip().splitlines()[-12:])
            results.append(Result(block, out, False,
                                  f"exited {proc.returncode}; stderr tail:\n{tail}"))
        elif block.expected is not None and not matches(block.expected, out):
            results.append(Result(block, out, False,
                                  f"output does not match the expected block at line "
                                  f"{block.expected_line}"))
        else:
            results.append(Result(block, out, True))
    if before is not None and after != before:
        changed = sorted(set((after or "").splitlines()) ^ set(before.splitlines()))
        results.append(Result(Block(line=0, code=""), "", False,
                              "the run changed the checkout: " + "; ".join(changed[:10])))
    return results


def check(path: Path, root: Path = ROOT, verbose: bool = False) -> bool:
    try:
        tutorial = parse(path)
    except ValueError as exc:  # a malformed file fails on its own, not the files after it
        print(f"FAIL {path}: {exc}")
        return False
    expected_count = sum(1 for b in tutorial.runnable if b.expected is not None)
    if expected_count == 0:
        print(f"FAIL {path}: no expected-output blocks — the check would be vacuous")
        return False
    try:
        results = run(tutorial, root)
    except subprocess.TimeoutExpired as exc:
        print(f"FAIL {path}: timed out after {exc.timeout} s")
        return False
    ok = all(r.ok for r in results)
    try:
        shown = path.relative_to(root)
    except ValueError:
        shown = path
    print(f"{'PASS' if ok else 'FAIL'} {shown}: {len(tutorial.runnable)} blocks run, "
          f"{expected_count} outputs compared, {len(tutorial.blocks) - len(tutorial.runnable)} skipped")
    for r in results:
        if not r.ok or verbose:
            where = f"line {r.block.line}" if r.block.line else "checkout"
            print(f"  {'ok  ' if r.ok else 'FAIL'} {where}: {r.reason or 'ran'}")
            if not r.ok and r.output:
                print("    actual output:")
                for line in r.output.rstrip("\n").splitlines()[:40]:
                    print("    | " + line)
    return ok


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("files", nargs="*", type=Path,
                        help=f"tutorials to check (default: docs/tutorials/{TUTORIAL_GLOB})")
    parser.add_argument("--list", action="store_true", help="print the parsed blocks; run nothing")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)
    files = [f.resolve() for f in args.files] or sorted(TUTORIAL_DIR.glob(TUTORIAL_GLOB))
    if not files:
        print("no tutorials found", file=sys.stderr)
        return 2
    if args.list:
        for path in files:
            for block in parse(path).blocks:
                state = "skip" if block.skip else (
                    f"expect@{block.expected_line}" if block.expected is not None else "run")
                first = block.code.strip().splitlines()[0] if block.code.strip() else ""
                print(f"{path.name}:{block.line}\t{state}\t{first}")
        return 0
    results = [check(path, verbose=args.verbose) for path in files]  # every file, not up to the first failure
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
