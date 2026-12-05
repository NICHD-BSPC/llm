import contextlib
import io
import unittest
from unittest.mock import patch

import build


class BuildTests(unittest.TestCase):
    def test_independent_version_override(self):
        with patch.object(build, "run") as run:
            self.assertEqual(build.main(["--omp-version", "19.4.4", "--dry-run"]), 0)
        command = run.call_args.args[0]
        self.assertIn("OMP_VERSION=19.4.4", command)
        self.assertFalse(any(arg.startswith("CLAUDE_VERSION=") for arg in command))
        self.assertTrue(run.call_args.kwargs["dry_run"])

    def test_all_versions_reach_build(self):
        with patch.object(build, "run") as run:
            build.main([
                "--claude-version", "2.1.332-1", "--codex-version", "0.174.0",
                "--pi-version", "1.8.0", "--omp-version", "19.4.4",
            ])
        command = run.call_args.args[0]
        for value in ("CLAUDE_VERSION=2.1.332-1", "CODEX_VERSION=0.174.0",
                      "PI_VERSION=1.8.0", "OMP_VERSION=19.4.4"):
            self.assertIn(value, command)

    def test_unpinned_build(self):
        with patch.object(build, "run") as run:
            build.main([])
        self.assertFalse(any("_VERSION=" in arg for arg in run.call_args.args[0]))

    def test_help_mentions_omp(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(SystemExit):
                build.main(["--help"])
        self.assertIn("--omp-version", output.getvalue())
