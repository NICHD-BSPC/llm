#!/usr/bin/env python3
"""Resolve harness releases once; emit a reusable build manifest as JSON."""

import argparse
import gzip
import json
import os
import re
from urllib.request import Request, urlopen


TOOLS = ("claude", "codex", "pi", "omp")
CLAUDE_REPO = "https://downloads.claude.ai/claude-code/apt/stable"


def fetch(url):
    headers = {"User-Agent": "llm-container-build"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    with urlopen(Request(url, headers=headers), timeout=60) as response:
        return response.read()


def claude_version_key(version):
    # Claude's stable apt packages use major.minor.patch-revision, not the
    # full Debian version grammar. Fail rather than misorder a new format.
    match = re.fullmatch(r"([0-9]+)\.([0-9]+)\.([0-9]+)-([0-9]+)", version)
    if match is None:
        raise ValueError(f"Unsupported Claude apt version format: {version!r}")
    return tuple(int(part) for part in match.groups())


def resolve_latest(tools=TOOLS):
    versions = {}
    for tool in tools:
        if tool == "claude":
            # Resolve from the actual install source, not npm's independent channel.
            packages = gzip.decompress(fetch(
                f"{CLAUDE_REPO}/dists/stable/main/binary-amd64/Packages.gz"
            )).decode()
            candidates = re.findall(
                r"^Package: claude-code\nVersion: (\S+)$", packages, re.MULTILINE
            )
            versions[tool] = max(candidates, key=claude_version_key)
        elif tool in ("codex", "pi"):
            package = "@openai/codex" if tool == "codex" else "@earendil-works/pi-coding-agent"
            versions[tool] = json.loads(fetch(
                f"https://registry.npmjs.org/{package}/latest"
            ))["version"]
        elif tool == "omp":
            tag = json.loads(fetch(
                "https://api.github.com/repos/can1357/oh-my-pi/releases/latest"
            ))["tag_name"]
            versions[tool] = tag.removeprefix("v")
        if not re.fullmatch(r"[0-9][0-9A-Za-z.+~-]*", versions[tool]):
            raise ValueError(f"Invalid {tool} version: {versions[tool]!r}")
    return versions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    versions = resolve_latest()
    with open(args.output, "w") as handle:
        json.dump(versions, handle, indent=2)
        handle.write("\n")
    print(json.dumps(versions, indent=2))


if __name__ == "__main__":
    main()
