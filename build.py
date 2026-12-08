#!/usr/bin/env python3

import argparse
import os
import platform
import shlex
import subprocess
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent
IMAGE_NAME = "localhost/llm-devcontainer:latest"
ARCH = "linux/arm64" if platform.machine().lower() in ("arm64", "aarch64") else "linux/amd64"
CONTAINER_USERNAME = "devuser"
DEFAULT_REPOSITORY_URL = "https://github.com/nichd-bspc/llm"


def run(cmd, cwd=None, dry_run=False):
    "Print the command in cyan and then run it"
    print(f"\033[36m$ {shlex.join(cmd)}\033[0m")
    if dry_run:
        return
    subprocess.run(cmd, check=True, cwd=cwd)


def build_image(
    image_name,
    arch,
    *args,
    certs_path=None,
    dry_run=False,
    tool_versions=None,
    repository_url=DEFAULT_REPOSITORY_URL,
):
    "Build podman image"

    cmd = [
        "podman",
        "build",
        "--build-arg",
        f"USERNAME={CONTAINER_USERNAME}",
        "--build-arg",
        f"REPOSITORY_URL={repository_url}",
        "--platform",
        arch,
    ]
    for tool, version in (tool_versions or {}).items():
        cmd.extend(["--build-arg", f"{tool.upper()}_VERSION={version}"])
    if certs_path is not None:
        certs_path = certs_path.expanduser().resolve()
        if not certs_path.is_file():
            raise SystemExit(f"Certificate bundle not found: {certs_path}")
        cmd.extend(["--secret", f"id=mitm_ca_bundle,src={certs_path}"])
    if os.environ.get("GITHUB_ACTIONS") == "true" and os.environ.get("GITHUB_TOKEN"):
        cmd.extend(["--secret", "id=github_token,env=GITHUB_TOKEN"])
    cmd.extend(
        [
            "-t",
            image_name,
            "-f",
            str(REPO_ROOT / "Dockerfile"),
            str(REPO_ROOT),
            *args,
        ]
    )
    run(cmd, dry_run=dry_run)


def build_parser():
    """Create the command-line parser for building the llm devcontainer image."""

    parser = argparse.ArgumentParser(
        description="Build the llm devcontainer image.",
    )
    parser.add_argument(
        "--image-name",
        default=IMAGE_NAME,
        help="Container image name (default: %(default)s)",
    )
    parser.add_argument(
        "--arch",
        default=ARCH,
        help="Container platform (default: host architecture, linux/arm64 or linux/amd64)",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        default=False,
        help="Don't use cache for podman build (useful to force update of agent harnesses)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Print commands without running them",
    )
    parser.add_argument(
        "--certs",
        type=Path,
        default=None,
        help=(
            "Optional PEM bundle passed to podman build as the "
            "'mitm_ca_bundle' secret for temporary TLS interception trust"
        ),
    )
    parser.add_argument(
        "--repository-url",
        default=DEFAULT_REPOSITORY_URL,
        help="Repository URL recorded in image metadata (default: %(default)s)",
    )
    parser.add_argument(
        "--claude-version",
        default=None,
        help="Exact Claude Code apt package version to install and label (default: latest)",
    )
    parser.add_argument(
        "--codex-version",
        default=None,
        help="Codex version to install and label (default: latest)",
    )
    parser.add_argument(
        "--pi-version",
        default=None,
        help="Pi version to install and label (default: latest)",
    )
    parser.add_argument(
        "--omp-version",
        default=None,
        help="OMP release version without the v prefix to install and label (default: latest)",
    )
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    no_cache_args = ["--no-cache"] if args.no_cache else []
    tool_versions = {
        tool: version
        for tool in ("claude", "codex", "pi", "omp")
        if (version := getattr(args, f"{tool}_version"))
    }

    build_image(
        args.image_name,
        args.arch,
        *no_cache_args,
        certs_path=args.certs,
        dry_run=args.dry_run,
        tool_versions=tool_versions,
        repository_url=args.repository_url,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
