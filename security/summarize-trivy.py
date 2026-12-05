#!/usr/bin/env python3
"""Summarize report and gate JSON without reimplementing Trivy's filtering."""

import json
import sys
from collections import Counter
from pathlib import Path


def summarize(report, gate):
    reported = Counter(
        finding["Severity"]
        for result in report.get("Results", [])
        for finding in result.get("Vulnerabilities", []) or []
    )
    blocking = Counter(
        finding["Severity"]
        for result in gate.get("Results", [])
        for finding in result.get("Vulnerabilities", []) or []
    )
    # Count entries only; never include matched values or source snippets.
    detected_count = sum(len(result.get("Secrets", []) or []) for result in report.get("Results", []))
    lines = [
        "| Severity | Reported vulnerabilities | Blocking vulnerabilities |",
        "| --- | ---: | ---: |",
    ]
    for severity in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN"):
        lines.append(f"| {severity} | {reported[severity]} | {blocking[severity]} |")
    lines.extend([
        f"| **Total** | **{sum(reported.values())}** | **{sum(blocking.values())}** |",
        "",
        f"Reported secret findings: **{detected_count}** (report-only; do not block the gate).",
        "",
        "Reported counts include all severities after `.trivyignore.yaml`. "
        "Blocking counts include only fixable HIGH/CRITICAL vulnerabilities after "
        "both `.trivyignore.yaml` and `security/release-exceptions.yaml`.",
        "Counts are finding instances across scan targets, not unique CVE IDs. "
        "Zero blocking findings does not mean the image is vulnerability-free.",
    ])
    return "\n".join(lines)


if __name__ == "__main__":
    report_path, gate_path = map(Path, sys.argv[1:])
    print(summarize(json.loads(report_path.read_text()), json.loads(gate_path.read_text())))
