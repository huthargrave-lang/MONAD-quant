"""Throwaway test repositories must not inherit the developer's commit-signing setup.

Eleven test modules create temporary git repositories and commit in them. With a global
`commit.gpgsign = true` and a signer that cannot run non-interactively, every one of those
commits failed — 56 tests errored, measured on 2026-11-28 — although nothing about the code
under test was wrong. Importing this module turns signing off for the git processes the test
run starts, through git's own `GIT_CONFIG_COUNT` mechanism (git 2.31+). It changes no file and
no repository's configuration, and it leaves alone a `GIT_CONFIG_COUNT` the caller already set.
"""
import os

if "GIT_CONFIG_COUNT" not in os.environ:
    os.environ.update({
        "GIT_CONFIG_COUNT": "2",
        "GIT_CONFIG_KEY_0": "commit.gpgsign",
        "GIT_CONFIG_VALUE_0": "false",
        "GIT_CONFIG_KEY_1": "tag.gpgsign",
        "GIT_CONFIG_VALUE_1": "false",
    })
