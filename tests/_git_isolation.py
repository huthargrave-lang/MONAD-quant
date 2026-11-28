"""Throwaway test repositories must not inherit the developer's commit-signing setup.

Twelve test modules create temporary git repositories and commit in them. With a global
`commit.gpgsign = true` and a signer that cannot run non-interactively, every one of those
commits failed — 56 tests errored, measured on 2026-11-28 — although nothing about the code
under test was wrong. Importing this module turns signing off for the git processes the test
run starts, through git's own `GIT_CONFIG_COUNT` mechanism (git 2.31+). It changes no file and
no repository's configuration.

Entries a caller already set are kept: the two overrides are appended after them (a later entry
wins), because credential helpers, devcontainers and cloud sessions use the same mechanism for
unrelated settings. Skipping when `GIT_CONFIG_COUNT` was present left signing on in exactly
those environments (14 errors in `tests.test_trial_ledger` alone, measured 2026-11-28). The
append happens at most once, however many names the module is imported under.
"""
import os
import re

_OVERRIDES = (("commit.gpgsign", "false"), ("tag.gpgsign", "false"))
_INT_MAX = 2 ** 31 - 1
#: git reads the count with strtoul(..., 10): leading whitespace and a sign, then digits and
#: nothing else ("bogus count"); a value above INT_MAX, or a negative one, which wraps there,
#: is "too many entries".
_COUNT = re.compile(r"[ \t\n\v\f\r]*([+-]?)([0-9]+)\Z", re.ASCII)


def _git_count(raw):
    """GIT_CONFIG_COUNT as git reads it, or None where git refuses it."""
    if not raw:
        return 0
    match = _COUNT.match(raw)
    if not match:
        return None
    count = int(match.group(2))
    if (match.group(1) == "-" and count) or count > _INT_MAX:
        return None
    return count


def _entries():
    """The caller's GIT_CONFIG_* entries, or None for an environment git itself refuses.

    None leaves the environment exactly as it was, so git's own error stays visible. The loop
    stops at the first missing key or value (git refuses that too), so a huge count costs
    nothing.
    """
    count = _git_count(os.environ.get("GIT_CONFIG_COUNT"))
    if count is None:
        return None
    entries = []
    for i in range(count):
        key = os.environ.get("GIT_CONFIG_KEY_%d" % i)
        value = os.environ.get("GIT_CONFIG_VALUE_%d" % i)
        if key is None or value is None:
            return None
        entries.append((key, value))
    return entries


def apply():
    """Append the overrides unless the environment's last word on each is already 'false'."""
    entries = _entries()
    if entries is None:
        return
    last = {key.lower(): value for key, value in entries}
    if all(last.get(key) == value for key, value in _OVERRIDES):
        return
    n = len(entries)
    for i, (key, value) in enumerate(_OVERRIDES):
        os.environ["GIT_CONFIG_KEY_%d" % (n + i)] = key
        os.environ["GIT_CONFIG_VALUE_%d" % (n + i)] = value
    os.environ["GIT_CONFIG_COUNT"] = str(n + len(_OVERRIDES))


apply()
