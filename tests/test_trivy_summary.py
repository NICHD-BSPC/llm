import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import json
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".ci/summarize-trivy.py"
spec = importlib.util.spec_from_file_location("summarize_trivy", SCRIPT)
summary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(summary)


class TrivySummaryTests(unittest.TestCase):
    def test_reported_and_blocking_counts_use_separate_scan_results(self):
        report = {"Results": [
            {"Vulnerabilities": [{"Severity": "HIGH"}, {"Severity": "LOW"}],
             "Secrets": [{"Severity": "HIGH"}]},
            {"Vulnerabilities": [{"Severity": "HIGH"}]},
            {"Vulnerabilities": None, "Secrets": None},
        ]}
        gate = {"Results": [{"Vulnerabilities": [{"Severity": "HIGH"}]}]}
        output = summary.summarize(report, gate)
        self.assertIn("| HIGH | 2 | 1 |", output)
        self.assertIn("| LOW | 1 | 0 |", output)
        self.assertIn("| **Total** | **3** | **1** |", output)
        self.assertIn("Reported secret findings: **1**", output)

    def test_no_blockers_does_not_hide_reported_findings(self):
        report = {"Results": [{"Vulnerabilities": [{"Severity": "LOW"}]}]}
        output = summary.summarize(report, {})
        self.assertIn("| **Total** | **1** | **0** |", output)
        self.assertIn("does not mean the image is vulnerability-free", output)

    def test_cli_reads_scan_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "report.json"
            gate = Path(tmp) / "gate.json"
            report.write_text(json.dumps({"Results": [{
                "Target": "sensitive-source-path",
                "Secrets": [{
                    "Match": "must-not-be-printed",
                    "Code": {"Lines": [{"Content": "private-source-snippet"}]},
                }],
            }]}))
            gate.write_text(json.dumps({"Results": []}))
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(report), str(gate)],
                check=True, capture_output=True, text=True,
            )
        self.assertIn("| **Total** | **0** | **0** |", result.stdout)
        self.assertIn("Reported secret findings: **1**", result.stdout)
        for value in ("must-not-be-printed", "private-source-snippet", "sensitive-source-path"):
            self.assertNotIn(value, result.stdout + result.stderr)

    def test_positive_control_is_not_exempted(self):
        for path in (ROOT / ".trivyignore.yaml", ROOT / ".ci/release-exceptions.yaml"):
            self.assertNotIn("- id: CVE-2026-140248", path.read_text())
