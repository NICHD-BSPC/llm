#!/usr/bin/env python3
"""
Check the Trivy release exceptions file.

Mostly linting to ensure all the fields exist, but also checks that the
expiration date is not unreasonably far in the future (180 day limit by
default)
"""

import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yaml


SECTIONS = {"vulnerabilities", "misconfigurations", "secrets", "licenses"}


def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else ".ci/release-exceptions.yaml")
    today = date.fromisoformat(os.environ.get("TODAY") or datetime.now(timezone.utc).date().isoformat())
    latest = today + timedelta(days=int(os.environ.get("MAX_DAYS") or "180"))

    try:
        with path.open() as handle:
            # Keep scalars as strings, including dates, so validation happens below.
            data = yaml.load(handle, Loader=yaml.BaseLoader)
    except (OSError, yaml.YAMLError) as error:
        print(f"{path}: {error}", file=sys.stderr)
        return 1

    problems = []
    count = 0
    if not isinstance(data, dict):
        problems.append("top level must be a mapping")
    else:
        for section, entries in data.items():
            if section not in SECTIONS:
                problems.append(f"unknown top-level key: {section}")
            if not isinstance(entries, list):
                problems.append(f"{section} must be a list")
                continue
            count += len(entries)
            for index, entry in enumerate(entries):
                where = f"{section}[{index}]"
                if not isinstance(entry, dict):
                    problems.append(f"{where}: must be a mapping")
                    continue
                where += f" ({entry.get('id') or 'no id'})"
                if not entry.get("id"):
                    problems.append(f"{where}: missing id")
                paths = entry.get("paths")
                if not isinstance(paths, list) or not paths:
                    problems.append(f"{where}: missing paths")
                expiry = entry.get("expired_at")
                if not expiry:
                    problems.append(f"{where}: missing expired_at")
                else:
                    try:
                        if not isinstance(expiry, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", expiry):
                            raise ValueError
                        expiry_date = date.fromisoformat(expiry)
                    except ValueError:
                        problems.append(f"{where}: expired_at {expiry} is not YYYY-MM-DD")
                    else:
                        if expiry_date > latest:
                            problems.append(f"{where}: expired_at {expiry} is after {latest}")
                statement = entry.get("statement")
                if not isinstance(statement, str) or not statement.strip():
                    problems.append(f"{where}: missing statement")

    if problems:
        print(f"{path} has problems:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1
    print(f"{path}: OK ({count} entries, expiries <= {latest})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
