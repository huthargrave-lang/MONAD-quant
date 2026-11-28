"""The documents an outside reader opens first have no broken links or section anchors.

A renamed file or a reworded heading breaks a link silently on GitHub: a 404, or a page that
opens at the top instead of the section the sentence promised. `tests/doc_links.py` resolves
every relative link in the front-door set (README, VISION, CONTRIBUTING, LESSONS, METHODS,
GLOSSARY, the reference-engine page, the reproduction index, the compendium, the tutorials, the
portable example, SCHEMA, CONTEXT_KIT, AGENT_INDEX and the data, trial-ledger and
pre-registration READMEs) and checks each `#fragment` against GitHub's heading anchors.
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tests import doc_links  # noqa: E402


class FrontDoorLinksTests(unittest.TestCase):
    def test_the_front_door_set_is_present(self):
        names = {p.relative_to(ROOT).as_posix() for p in doc_links.front_door()}
        for required in ("README.md", "docs/REPRODUCE.md", "docs/research/README.md",
                         "docs/tutorials/README.md"):
            self.assertIn(required, names)

    def test_no_front_door_link_is_broken(self):
        broken = []
        for path in doc_links.front_door():
            broken += doc_links.check_file(path)
        self.assertEqual(
            [f"{b.source.relative_to(ROOT)}:{b.line}: {b.target} ({b.reason})" for b in broken],
            [])


class TheCheckerIsNotVacuousTests(unittest.TestCase):
    def _check(self, text, name="probe.md"):
        with tempfile.TemporaryDirectory(dir=ROOT / "docs") as tmp:
            target = Path(tmp) / "target.md"
            target.write_text("# Title\n\n## A section — with punctuation (F1)\n\n## A section — with punctuation (F1)\n")
            probe = Path(tmp) / name
            probe.write_text(text)
            return [b.reason for b in doc_links.check_file(probe)]

    def test_a_missing_file_is_reported(self):
        self.assertEqual(self._check("[x](nope.md)\n"), ["no such file"])

    def test_a_missing_anchor_is_reported(self):
        self.assertEqual(self._check("[x](target.md#no-such-section)\n"), ["no such heading anchor"])

    def test_github_anchor_rules_resolve(self):
        self.assertEqual(self._check(
            "[a](target.md#a-section--with-punctuation-f1) [b](target.md#a-section--with-punctuation-f1-1) "
            "[c](target.md#title) [d](#)\n"), [])

    def test_code_spans_and_fences_are_ignored(self):
        self.assertEqual(self._check("`[x](nope.md)`\n\n```\n[y](nope.md)\n```\n"), [])

    def test_absolute_urls_are_not_checked(self):
        self.assertEqual(self._check("[x](https://example.com/nope.md#zz)\n"), [])


if __name__ == "__main__":
    unittest.main()
