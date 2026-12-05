import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".ci" / "check-release-exceptions.sh"


@unittest.skipUnless(shutil.which("yq") and shutil.which("jq"), "needs yq and jq")
class ReleaseExceptionsTests(unittest.TestCase):
    def run_check(self, path, today="2026-12-05"):
        return subprocess.run(
            ["bash", str(SCRIPT), str(path)],
            capture_output=True, text=True, cwd=ROOT,
            env={**os.environ, "TODAY": today},
        )

    def write(self, text):
        handle = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False)
        self.addCleanup(os.unlink, handle.name)
        handle.write(text)
        handle.close()
        return handle.name

    def test_repository_file_passes(self):
        # Uses the real date so CI fails if someone sets a far-off expiry.
        result = subprocess.run(
            ["bash", str(SCRIPT)], capture_output=True, text=True, cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_valid_entry(self):
        path = self.write(
            "vulnerabilities:\n"
            "  - id: CVE-1\n"
            "    paths: [a/package.json]\n"
            "    expired_at: 2027-06-03\n"
            "    statement: 'Upstream: thing.'\n"
        )
        result = self.run_check(path)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_empty_list_passes(self):
        self.assertEqual(self.run_check(self.write("vulnerabilities: []\n")).returncode, 0)

    def test_rejects_bad_entries(self):
        path = self.write(
            "vulnerabilities:\n"
            "  - id: CVE-1\n"
            "    paths: []\n"
            "    expired_at: 2027-06-04\n"
            "    statement: '  '\n"
            "  - id: CVE-2\n"
            "    paths: [x]\n"
        )
        result = self.run_check(path)
        self.assertEqual(result.returncode, 1)
        for expected in [
            "CVE-1): missing paths",
            "CVE-1): expired_at 2027-06-04 is after 2027-06-03",
            "CVE-1): missing statement",
            "CVE-2): missing expired_at",
            "CVE-2): missing statement",
        ]:
            self.assertIn(expected, result.stderr)


if __name__ == "__main__":
    unittest.main()
