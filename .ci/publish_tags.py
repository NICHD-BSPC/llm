#!/usr/bin/env python3
"""
CI runs this script for each image repository (the OCI image and the SIF)

By the time this is run, the build has already pushed the respective image as
``<base>:sha-<git sha>``. This script copies that build to more tags that
launch.py looks for, ``<harness>-<version>``, ``<harness>-latest``, and ``latest``.

Specifically, we move a tag to the just-built image if:

- the version tag doesn't already exist (i.e. this is a new harness version)
- the version tag already exists, but the image behind it is older than a threshold (stale)
- ``--force`` is given (a manual workflow run)

The rationale is that we make sure system security updates are in the latest
tags even if the harness hasn't changed.
"""

import argparse
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
import shlex
import subprocess

# Maximum age of an alias, in days, before the next build moves it.
ALIAS_REFRESH_DAYS = 7


def skopeo_json(*args):
    """Run skopeo and return its JSON output"""
    result = subprocess.run(["skopeo", *args], check=True, capture_output=True, text=True)
    return json.loads(result.stdout)


def created_date(ref):
    """Return the UTC creation date of the image at ``docker://<ref>``.

    The two repositories store the date in different places:

    - SIF (ORAS artifact): the ``org.opencontainers.image.created`` annotation
      of the manifest. ``skopeo inspect`` without ``--raw`` fails on ORAS
      artifacts, so read the raw manifest first.
    - OCI image (multi-arch index): the index has no date, but the individual
      images do. We assume the individual images came from the same build, so
      we just check the date of one of them.
    """
    manifest = skopeo_json("inspect", "--raw", f"docker://{ref}")
    created = (manifest.get("annotations") or {}).get("org.opencontainers.image.created")
    if not created:
        created = skopeo_json("inspect", f"docker://{ref}")["Created"]
    # Python before 3.11 does not accept "Z" or more than 6 decimal places.
    # Only the date is necessary, so use the first 10 characters.
    return date.fromisoformat(created[:10])


def publish_tags(base, source_ref, versions, run_date,
                 is_main=False, force=False, dry_run=False, summary_file=None):
    """Copy ``source_ref`` to the tags that must move in repository ``base``.

    ``versions`` maps each harness to its version, for example
    ``{"codex": "1.2.3"}``. ``run_date`` is the UTC date of this run.

    With ``dry_run``, print the copy commands without publishing. Optionally
    append a Markdown decision table to ``summary_file`` so we can show the
    proposed changes in a PR.
    """
    # Read all existing tags. A registry error (in skopeo_json) stops the run,
    # because if the error was ignored, all aliases would look new and would
    # move.
    tags = set(skopeo_json("list-tags", f"docker://{base}")["Tags"] or [])
    source = "docker://" + source_ref.removeprefix("docker://").removeprefix("oras://")

    copies = []
    decisions = []
    for harness, version in versions.items():
        version_tag = f"{harness}-{version}"
        if force or version_tag not in tags:
            due = None
        else:
            due = created_date(f"{base}:{version_tag}") + timedelta(days=ALIAS_REFRESH_DAYS)
        moving = due is None or run_date >= due
        if force:
            reason = "Forced refresh"
        elif version_tag not in tags:
            reason = "New harness version"
        elif moving:
            reason = f"Refresh due {due}"
        else:
            reason = f"Next refresh due {due}"
        for tag in (version_tag, f"{harness}-latest"):
            decisions.append((tag, moving, reason))
            if moving:
                copies.append((source, tag))
        if not moving:
            print(f"{base}:{version_tag}: unchanged; next refresh due {due}")
    decisions.append(("latest", is_main, "Main branch build" if is_main else "Not a main branch build"))
    if is_main:
        copies.append((source, "latest"))

    if summary_file:
        with Path(summary_file).open("a") as summary:
            summary.write(f"### Tag {'preview' if dry_run else 'plan'}: `{base}`\n\n")
            summary.write(f"Registry state evaluated on {run_date} (UTC).\n\n")
            summary.write("| Tag | Would move? | Reason |\n| --- | --- | --- |\n")
            for tag, moving, reason in decisions:
                summary.write(f"| `{tag}` | {'Yes' if moving else 'No'} | {reason} |\n")
            summary.write("\n")

    # --all copies all architectures of a multi-arch image.
    # --preserve-digests makes sure that each tag has the same digest as the
    # build, so users can compare digests.
    for origin, tag in copies:
        command = ["skopeo", "copy", "--all", "--preserve-digests", origin, f"docker://{base}:{tag}"]
        print(shlex.join(command), flush=True)
        if not dry_run:
            subprocess.run(command, check=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--registry-base", required=True,
                        help="repository without tag, for example ghcr.io/org/llm")
    parser.add_argument("--source-ref", required=True,
                        help="the pushed build, for example ghcr.io/org/llm:sha-abc")
    parser.add_argument("--version", action="append", required=True, metavar="HARNESS=VERSION",
                        help="harness version in this build; repeat for each harness")
    parser.add_argument("--run-date", type=date.fromisoformat,
                        default=datetime.now(timezone.utc).date(),
                        help="UTC date of the run (default: today)")
    parser.add_argument("--main", action="store_true", help="also move the latest tag")
    parser.add_argument("--force", action="store_true",
                        help="move all harness aliases now (ignore the staleness threshold)")
    parser.add_argument("--dry-run", action="store_true", help="print the copies only")
    parser.add_argument("--summary-file", help="append a Markdown tag decision table to this file")
    args = parser.parse_args(argv)

    # Make sure that each HARNESS=VERSION gives a valid tag name before publishing them
    versions = {}
    for item in args.version:
        harness, separator, version = item.partition("=")
        if not separator or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]*", harness + "-" + version) or not version:
            parser.error(f"invalid harness version: {item}")
        versions[harness] = version
    publish_tags(args.registry_base, args.source_ref, versions, args.run_date,
                 args.main, args.force, args.dry_run, args.summary_file)


if __name__ == "__main__":
    main()
