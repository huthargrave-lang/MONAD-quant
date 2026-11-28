#!/usr/bin/env python3
"""Check relative links and heading anchors in Markdown files.

A reader's first visit runs on links: README → tutorial → study → data file → node. A link
to a renamed file or a reworded heading fails silently on GitHub (a 404, or a page that opens
at the top instead of the section). This checker resolves every relative Markdown link in the
given files and, when the link carries a ``#fragment``, checks the fragment against the
target's headings using GitHub's anchor rules (lowercase; punctuation other than ``-`` and
``_`` dropped; spaces to hyphens; repeated headings suffixed ``-1``, ``-2``) and any explicit
``<a id=…>`` / ``<a name=…>`` anchors.

Not checked: absolute URLs (``http``, ``https``, ``mailto``), links inside code spans and
fenced blocks, and fragments into non-Markdown files (a ``#L10`` line anchor, for example).

Usage::

    python3 tests/doc_links.py README.md docs/tutorials/*.md
    python3 tests/doc_links.py --front-door        # the documents an outside reader opens first

Exit status 1 if any link is broken. Stdlib only.
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, NamedTuple, Optional, Sequence, Set
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]

#: The documents an outside reader is sent to first. Kept small and explicit: a broken link
#: here is a broken first visit.
FRONT_DOOR = (
    "README.md",
    "VISION.md",
    "CONTRIBUTING.md",
    "docs/LESSONS.md",
    "docs/METHODS.md",
    "docs/GLOSSARY.md",
    "docs/REFERENCE_ENGINE.md",
    "docs/REPRODUCE.md",
    "docs/research/README.md",
    "docs/tutorials/README.md",
    "examples/minimal-research-web/README.md",
    "SCHEMA.md",
    "CONTEXT_KIT.md",
    "AGENT_INDEX.md",
    "docs/research/data/README.md",
    "docs/research/trials/README.md",
    "docs/research/prereg/README.md",
)
FRONT_DOOR_GLOBS = ("docs/tutorials/[0-9][0-9]-*.md",)

LINK = re.compile(r"(?<!\!)\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
IMAGE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$")
EXPLICIT_ANCHOR = re.compile(r"<a\s+(?:[^>]*\s)?(?:id|name)\s*=\s*[\"']([^\"']+)[\"']", re.I)
FENCE = re.compile(r"^[ \t]*(`{3,}|~{3,})")
CODE_SPAN = re.compile(r"(`+)(.+?)\1")


class Broken(NamedTuple):
    source: Path
    line: int
    target: str
    reason: str


def _strip_code_spans(text: str) -> str:
    return CODE_SPAN.sub(lambda m: " " * len(m.group(0)), text)


def github_slug(heading: str) -> str:
    """The anchor GitHub assigns a heading's text (before de-duplication)."""
    text = CODE_SPAN.sub(lambda m: m.group(2), heading)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)   # links and images → their text
    text = re.sub(r"<[^>]+>", "", text)                        # inline HTML
    text = text.strip().lower()
    kept = []
    for ch in text:
        cat = unicodedata.category(ch)
        if ch in " -" or cat[0] in ("L", "N") or cat in ("Mn", "Mc", "Me", "Pc"):
            kept.append(ch)
    return "".join(kept).replace(" ", "-")


def _lines_outside_fences(text: str) -> Iterable[tuple]:
    fence: Optional[str] = None
    for number, line in enumerate(text.splitlines(), start=1):
        match = FENCE.match(line)
        if fence is None and match:
            fence = match.group(1)[0] * 3
            continue
        if fence is not None:
            if line.strip().startswith(fence) and line.strip().strip(fence[0]) == "":
                fence = None
            continue
        yield number, line


@lru_cache(maxsize=None)
def anchors(path: Path) -> Set[str]:
    """Every fragment that resolves in a Markdown file."""
    text = path.read_text(encoding="utf-8")
    seen: Dict[str, int] = {}
    found: Set[str] = set()
    for _, line in _lines_outside_fences(text):
        match = HEADING.match(line)
        if match:
            slug = github_slug(match.group(2))
            if slug in seen:
                seen[slug] += 1
                found.add(f"{slug}-{seen[slug]}")
            else:
                seen[slug] = 0
                found.add(slug)
        for explicit in EXPLICIT_ANCHOR.findall(line):
            found.add(explicit)
    for explicit in EXPLICIT_ANCHOR.findall(text):
        found.add(explicit)
    return found


def check_file(path: Path, root: Path = ROOT) -> List[Broken]:
    broken: List[Broken] = []
    text = path.read_text(encoding="utf-8")
    for number, line in _lines_outside_fences(text):
        visible = _strip_code_spans(line)
        targets = [m.group(1) for m in LINK.finditer(visible)]
        targets += [m.group(1) for m in IMAGE.finditer(visible)]
        for target in targets:
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                continue  # http:, https:, mailto:, ...
            raw_path, _, fragment = target.partition("#")
            raw_path, fragment = unquote(raw_path), unquote(fragment)
            if raw_path:
                resolved = (root / raw_path.lstrip("/")) if raw_path.startswith("/") \
                    else (path.parent / raw_path)
                resolved = resolved.resolve()
                if not resolved.exists():
                    broken.append(Broken(path, number, target, "no such file"))
                    continue
            else:
                resolved = path
            if fragment and resolved.is_file() and resolved.suffix.lower() == ".md":
                if fragment not in anchors(resolved):
                    broken.append(Broken(path, number, target, "no such heading anchor"))
    return broken


def front_door(root: Path = ROOT) -> List[Path]:
    files = [root / name for name in FRONT_DOOR if (root / name).exists()]
    for pattern in FRONT_DOOR_GLOBS:
        files += sorted(root.glob(pattern))
    return files


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--front-door", action="store_true",
                        help="check the documents an outside reader opens first")
    args = parser.parse_args(argv)
    files = [f.resolve() for f in args.files]
    if args.front_door:
        files += front_door()
    if not files:
        parser.error("name files or pass --front-door")
    problems: List[Broken] = []
    for path in files:
        problems += check_file(path)
    for b in problems:
        try:
            shown = b.source.relative_to(ROOT)
        except ValueError:
            shown = b.source
        print(f"{shown}:{b.line}: {b.target} — {b.reason}")
    print(f"{len(files)} files, {len(problems)} broken link(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
