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

_OVERRIDES = (("commit.gpgsign", "false"), ("tag.gpgsign", "false"))


def _entries():
    try:
        count = int(os.environ.get("GIT_CONFIG_COUNT", "0") or "0")
    except ValueError:
        return None  # git refuses a malformed count itself; adding to it would hide that
    return [(os.environ.get("GIT_CONFIG_KEY_%d" % i, ""), os.environ.get("GIT_CONFIG_VALUE_%d" % i, ""))
            for i in range(count)]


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
