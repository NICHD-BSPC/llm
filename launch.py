#!/usr/bin/env python3
"""
Launches an LLM dev container via podman or singularity.

Overview of the flow:
    - user command (e.g., claude)
    - parse args to select subcommand config
      - e.g., config for claude has credential files, env vars, aws requirements
    - build container environment
      - e.g., PATH, env vars, mounts
      - argparse object is used to pass along info
    - choose backend (podman / singularity)
      - Backend-specific classes handle details
    - launch container in backend
"""

import argparse
import atexit
import base64
import configparser
import json
import logging
import os
import platform
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

# These vars deal with default paths and env vars. "Managed" refers to the
# directory and credentials that are created for the sole purpose of mounting
# read-only into a container.
#
# Managed profile that will be created
AWS_EXPORT_PROFILE = "llm-export"

# Where credentials/config are stored
AWS_DIR = Path.home() / ".aws"

# Managed paths
AWS_MANAGED_BUNDLE_DIR = AWS_DIR / AWS_EXPORT_PROFILE
AWS_MANAGED_CONFIG = AWS_MANAGED_BUNDLE_DIR / "config"
AWS_MANAGED_CREDENTIALS_JSON = AWS_MANAGED_BUNDLE_DIR / "credentials.json"

# Where to mount things into the container
CONTAINER_AWS_DIR = "/home/devuser/.aws"
CONTAINER_AWS_MANAGED_BUNDLE_DIR = f"{CONTAINER_AWS_DIR}/{AWS_EXPORT_PROFILE}"
CONTAINER_AWS_MANAGED_CONFIG = f"{CONTAINER_AWS_MANAGED_BUNDLE_DIR}/config"

# Used for AWS auth with env vars (as opposed to using AWS SDK profile)
AWS_STATIC_CREDENTIAL_ENV_VARS = {
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_SECURITY_TOKEN",
    "AWS_CREDENTIAL_EXPIRATION",
}

# Explicitly keep these out of printed output
SENSITIVE_ENV_VARS = {
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_SECURITY_TOKEN",
    "AWS_BEARER_TOKEN_BEDROCK",
    "OPENAI_CODEX_OAUTH_TOKEN",
    "ANTHROPIC_API_KEY",
    "CLAUDE_CODE_OAUTH_TOKEN",
}

# ...but to be safe, any env var with one of these underscore-separated name
# segments (OPENROUTER_API_KEY, ANTHROPIC_AUTH_TOKEN) is also treated as sensitive.
SENSITIVE_NAME_SEGMENTS = {"KEY", "APIKEY", "TOKEN", "SECRET", "PASSWORD", "PASSWD"}

PROXY_ENV_VARS = {"http_proxy", "HTTP_PROXY", "https_proxy", "HTTPS_PROXY"}


def is_sensitive_env(key, value):
    """
    Return True if an env var should go through the private env file.
    """
    if key in SENSITIVE_ENV_VARS:
        return True
    if SENSITIVE_NAME_SEGMENTS.intersection(key.upper().split("_")):
        return True
    # It's possible for proxy URLs to embed credentials (like http://user:pass@host).
    return key in PROXY_ENV_VARS and "@" in value

# Hard-coded credential and config paths.
CREDENTIAL_PATHS = {
    "codex": ("~/.codex",),  # ~/.codex/auth.json has credentials
    "claude": (
        "~/.claude",
        "~/.claude.json",
    ),
    "pi": ("~/.pi",),
    "omp": ("~/.omp",),
    "aws": ("~/.aws",),
}

# Optional host-managed policy directories.
POLICY_PATHS = {
    "claude": "/etc/claude-code",
    "codex": "/etc/codex",
}

# Codex's ChatGPT login. omp can't read ~/.codex/auth.json directly, but it
# accepts the access token (a JWT) for its "openai-codex" provider via this env
# var.
CODEX_AUTH_PATH = Path.home() / ".codex" / "auth.json"
CODEX_TOKEN_ENV_VAR = "OPENAI_CODEX_OAUTH_TOKEN"

# Unique config for each subcommand
SUBCOMMAND_CONFIG = {
    "shell": {
        "command": ["/bin/bash"],
        "credentials": ["codex", "claude", "pi", "omp"],
    },
    "codex": {
        "command": ["codex", "--sandbox", "danger-full-access"],
        "credentials": ["codex"],
    },
    "claude": {
        "command": ["claude"],
        "credentials": ["claude"],
    },
    "pi": {
        "command": ["pi"],
        "credentials": ["pi"],
    },
    "omp": {
        "command": ["omp"],
        "credentials": ["omp"],
    },
}

# These will be overlaid into the container's ~/.codex with versions we create
# ahead of time, to handle the codex daemon in the container. More information
# in Launcher._codex_daemon_mounts().
CODEX_DAEMON_DIRS = (
    "packages/app-server-daemon",
    "app-server-daemon",
    "app-server-control",
)
# In-image link to the Codex CLI's native package. It's created in the
# Dockerfile.
CODEX_DAEMON_PACKAGE = "/opt/codex-daemon"

# If certs provided, mount them here inside the container.
CONTAINER_CERTS_PATH = "/tmp/llm-devcontainer-cert.pem"

# The various env vars tools might look at for additional certs. We'll add them
# all to the container to cover all the bases.
CERT_FILE_ENV_VARS = (
    "SSL_CERT_FILE",
    "GIT_SSL_CAINFO",
    "AWS_CA_BUNDLE",
    "REQUESTS_CA_BUNDLE",
    "NODE_EXTRA_CA_CERTS",
    "CURL_CA_BUNDLE",
)

DEFAULT_PODMAN_IMAGE = "ghcr.io/nichd-bspc/llm"
DEFAULT_SINGULARITY_IMAGE = "oras://ghcr.io/nichd-bspc/llm-sif"

# "latest" tags for each harness move on a new release or when their images
# reach the staleness threshold, so system updates ship between releases. The
# "shell" subcommand has no single harness, so it uses the overall "latest" tag. To use
# a different tag, use --tag (for example, --tag latest).
DEFAULT_IMAGE_TAGS = {
    "shell": "latest",
    "codex": "codex-latest",
    "claude": "claude-latest",
    "pi": "pi-latest",
    "omp": "omp-latest",
}
DEFAULT_CERTS_ENV_VAR = "LLM_DEVCONTAINER_CERTS"
DEFAULT_MOUNTS_ENV_VAR = "LLM_DEVCONTAINER_MOUNTS"

# If these env vars exist, they can override the containerization we're trying
# to accomplish here. They'll be inspected later.
SINGULARITY_BIND_ENV_VARS = {
    "SINGULARITY_BIND",
    "SINGULARITY_BINDPATH",
    "SINGULARITY_MOUNT",
    "APPTAINER_BIND",
    "APPTAINER_BINDPATH",
    "APPTAINER_MOUNT",
}
LOGGER = logging.getLogger("launch")
SCRIPT_DIR = Path(__file__).resolve().parent


def configure_logging(verbose=False):
    """Configure CLI logging."""
    LOGGER.handlers.clear()
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    LOGGER.addHandler(handler)
    LOGGER.setLevel(logging.INFO if verbose else logging.WARNING)
    LOGGER.propagate = False


def fatal(message):
    """Log an error message and exit."""
    LOGGER.error(message)
    raise SystemExit(1)


def split_image_tag(reference):
    """Split an image reference into (name, tag), where tag is None if absent."""
    if "@" in reference:
        return split_image_tag(reference.split("@", 1)[0])[0], None
    last_segment = reference.rpartition("/")[2]

    # ':' only used to separate a tag if it falls in the final path segment;
    # otherwise ports (localhost:5000/foo) and URI schemes (oras://...) might
    # be mistaken for tags.
    if ":" in last_segment:
        name, _, tag = reference.rpartition(":")
        return name, tag
    return reference, None


def resolve_image_reference(reference, explicit_tag, cmd, default_base):
    """Apply the effective tag to a registry image reference.

    Precedence:
      1. an explicit --tag always wins;
      2. otherwise, only our own default image base gets the per-harness
         default tag (e.g. codex-latest);
      3. any other (custom) reference is left untouched, so a tag baked into it
         is respected and an untagged custom image lets the runtime default to
         ``:latest`` as before.
    """
    name, _ = split_image_tag(reference)
    if explicit_tag:
        return f"{name}:{explicit_tag}"
    if reference == default_base:
        return f"{name}:{DEFAULT_IMAGE_TAGS[cmd]}"
    return reference


class Backend:
    """Base class for container backends.

    Subclasses should set:
    - command: str (e.g., "podman", "singularity")
    - mount_flag: str (e.g., "--volume", "--bind")
    """

    command = ""
    mount_flag = ""

    def __init__(self, args):
        self.args = args

    def build_env_args(self, env_vars):
        """Given a dict of env vars, build the arguments for the container
        runtime to add the env vars to the container."""
        env_args = []
        for key, value in env_vars.items():
            env_args.extend(["--env", f"{key}={value}"])
        return env_args

    def build_mount_args(self, mounts):
        """Given a list of (host, container, readonly) tuples, build the
        arguments for the container to mount them all."""
        mount_args = []
        for host_path, container_path, readonly in mounts:
            spec = f"{host_path}:{container_path}"
            if readonly:
                spec += ":ro"
            mount_args.extend([self.mount_flag, spec])
        return mount_args

    def check_availability(self):
        "Ensure the container runtime is available."
        if shutil.which(self.command) is None:
            fatal(f"missing command '{self.command}' in PATH.")

    def build_mask_args(self, mask_targets):
        """Shadow each masked container path with an empty, read-only directory.

        The empty directory is created under the user's home directory on the
        host, with the prefix `.llm-mask-`. It is mounted as read-only, so it
        will continue to be empty. If multiple mask targets were provided, the
        same empty directory is used for all of them.
        """
        if not mask_targets:
            return []

        empty_dir = tempfile.mkdtemp(prefix=".llm-mask-", dir=Path.home())
        atexit.register(shutil.rmtree, empty_dir, ignore_errors=True)

        mask_args = []
        for target in mask_targets:
            mask_args.extend([self.mount_flag, f"{empty_dir}:{target}:ro"])
        return mask_args

    def validate_image(self):
        """Check the image before launch. By default, do nothing.

        Podman needs no check: ``podman run --pull`` gets the image.
        """

    def dropped_host_env(self):
        """Names of host env vars to strip from the runtime's own environment.

        These are vars the container runtime itself reads (not vars passed into
        the container). E.g., SINGULARITY_BINDPATH.

        Empty by default; backends override as needed.
        """
        return set()

    def host_env(self):
        """Environment for the runtime process. If it should be inherited unchanged, return None."""
        dropped = self.dropped_host_env()
        if not dropped:
            return None
        return {k: v for k, v in os.environ.items() if k not in dropped}

    def build_command(self, env_vars, mounts, command_args, sensitive_env_file=None):
        """Return the container command and arguments without executing them.

        `sensitive_env_file` optionally names a file containing one unquoted
        `KEY=VALUE` assignment per line.
        """
        raise NotImplementedError


class PodmanBackend(Backend):
    """Podman backend implementation."""

    command = "podman"
    mount_flag = "--volume"

    def check_availability(self):
        """Ensure podman is available, and warn if it is rootful."""
        super().check_availability()
        if self._is_rootful():
            LOGGER.warning(
                "Podman is running in rootful mode. This weakens container "
                "isolation, and mounted files like ~/.claude may have the "
                "wrong owner or be inaccessible. Switch to "
                "rootless mode; see 'Podman is running in rootful mode' in "
                "the troubleshooting docs."
            )

    def _is_rootful(self):
        """Return True only if podman reports that it is not rootless.

        On macOS this describes the podman machine (the VM, not the container).
        If podman can't be queried, return False and let `podman run` report
        the underlying problem.
        """
        try:
            result = subprocess.run(
                [self.command, "info", "--format", "{{.Host.Security.Rootless}}"],
                capture_output=True,
                check=True,
                text=True,
                timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            return False
        return result.stdout.strip() == "false"

    def build_command(self, env_vars, mounts, command_args, sensitive_env_file=None):
        """Build a Podman command, loading secrets from an optional env file."""
        args = self.args

        env_args = self.build_env_args(env_vars)
        if sensitive_env_file:
            env_args.extend(["--env-file", sensitive_env_file])
        mount_args = self.build_mount_args(mounts)
        mask_args = self.build_mask_args(args.mask_targets)

        # The image bakes its home directory and dotfiles as UID/GID 1000
        # (see USER_UID/USER_GID in the Dockerfile). Map the current host user
        # onto that same 1000:1000 inside the user namespace and run as it, so
        # the runtime user actually owns its home directory. Using the raw host
        # UID here instead would leave the process unable to write to a home
        # owned by 1000 whenever the host UID differs. This works both on
        # rootless Linux podman (CI) and with Podman Desktop on macOS, as long
        # as the podman machine is rootless (see check_availability).
        userns_arg = "--userns=keep-id:uid=1000,gid=1000"
        user_arg = "--user=1000:1000"

        # fmt: off
        return [
            self.command, "run", "--rm", "-it",
            # "newer" pulls only when the registry digest differs from the
            # local image, so moved tags (e.g. periodic refreshes of
            # codex-latest) reach users. If the registry is unreachable and a
            # local image exists, Podman uses the local image.
            "--pull", "always" if args.pull else "newer",
            "--platform", args.arch,
            userns_arg,
            user_arg,
            *env_args,
            *mount_args,
            *mask_args,
            "--workdir", args.workspace_mount or os.getcwd(),
            args.image_name,
            *command_args,
        ]
        # fmt: on


class SingularityBackend(Backend):
    """Singularity backend implementation."""

    command = "singularity"
    mount_flag = "--bind"

    def validate_image(self):
        """Check that the singularity .sif file exists."""
        if self.args.sif_path.startswith("oras://"):
            return
        sif_path = Path(self.args.sif_path)
        if not sif_path.exists():
            fatal(
                f"singularity image '{self.args.sif_path}' not found. "
                "Build it first or specify a different path with --sif-path."
            )
        if not sif_path.is_file():
            fatal(f"singularity image '{self.args.sif_path}' is not a file.")

    def dropped_host_env(self):
        """
        Remove Singularity/Apptainer env vars that would otherwise override
        what we're mounting.
        """
        # Overrides base class's method.
        if self.args.allow_host_binds:
            return set()
        return {key for key in SINGULARITY_BIND_ENV_VARS if os.environ.get(key)}

    def build_command(self, env_vars, mounts, command_args, sensitive_env_file=None):
        """Build a Singularity command, loading secrets from an optional env file."""
        args = self.args

        home = env_vars["HOME"]
        runtime_env = {key: value for key, value in env_vars.items() if key != "HOME"}
        tmp = tempfile.mkdtemp()

        # Make sure the tempdir is cleaned up when we're done
        atexit.register(shutil.rmtree, tmp, ignore_errors=True)

        env_args = self.build_env_args(runtime_env)
        if sensitive_env_file:
            env_args.extend(["--env-file", sensitive_env_file])

        mount_args = self.build_mount_args(mounts)
        mask_args = self.build_mask_args(args.mask_targets)

        # Notes on Singularity arguments:
        #
        # We want a clean home directory inside the container that still accepts
        # mounts under $HOME.
        #
        # Here we use --home <src>:<dest> to mount an empty temp dir into which
        # other dirs (like `./claude`) can be mounted.
        #
        # If we were to pass HOME through the environment (--env
        # HOME=/home/devuser) then this triggers a Singularity warning
        #
        # --contain avoids mounting the host's home as well as the host's
        # entire /tmp dir, which are both otherwise default behavior for
        # Singularity.
        #
        # --no-mount prevents some default mounting behavior:
        #   If site config has `mount hostfs = yes`, --contain doesn't block
        #   this so we do so here with `hostfs`.
        #
        #   Disable implicit mounting of cwd, since we're already explicitly
        #   mounting it.
        #
        #   `bind-paths` disables admin-defined `bind path` entries from
        #   singularity.conf/apptainer.conf when --no-site-binds is configured.
        #
        # --cleanenv prevents inheriting ALL of the env
        #
        # --pid and --ipc give the container its own PID and IPC namespaces.
        #
        # --no-eval preserves environment-file values literally
        #
        no_mount = ["hostfs", "cwd"]
        if args.no_site_binds:
            no_mount.append("bind-paths")

        # fmt: off
        return [
            self.command, "exec",
            *env_args,
            *mount_args,
            *mask_args,
            "--home", f"{tmp}:{home}",
            "--contain",
            "--no-mount", ",".join(no_mount),
            "--cleanenv",
            "--pid",
            "--ipc",
            "--no-eval",
            "--pwd", args.workspace_mount or os.getcwd(),
            args.sif_path,
            *command_args,
        ]
        # fmt: on


class Launcher:
    """Main orchestrator for container launches."""

    def __init__(self, args):
        self.args = args
        configure_logging(args.verbose)
        self._validate_args()

        # Decide which backend subclass to use
        if args.backend == "podman":
            self.backend = PodmanBackend(args)
        elif args.backend == "singularity":
            self.backend = SingularityBackend(args)
        else:
            raise ValueError(f"Unknown backend: {args.backend}")

    def _validate_args(self):
        """Validate command-line arguments."""

        args = self.args  # for convenience in this method...

        if args.sif_path and not args.sif_path.startswith("oras://"):
            sif_path = Path(args.sif_path).expanduser()
            if not sif_path.is_absolute():
                sif_path = SCRIPT_DIR / sif_path
            args.sif_path = str(sif_path.resolve())

        # a relative --workspace-mount doesn't make sense (what would it be
        # relative to, inside the container?)
        if args.workspace_mount and not Path(args.workspace_mount).is_absolute():
            fatal(
                f"--workspace-mount must be an absolute path, got: {args.workspace_mount}"
            )

        # If mounting a conda env, needs to exist and have a bin dir. A value
        # without "/" is interpreted as an env name which matches `conda
        # activate` behavior
        if args.conda_env is not None:
            if "/" not in args.conda_env:
                args.conda_env = self._resolve_named_conda_env(args.conda_env)
            conda_path = Path(str(args.conda_env)).expanduser().resolve()
            if (
                not conda_path.exists()
                or not conda_path.is_dir()
                or not (conda_path / "bin").is_dir()
            ):
                fatal(
                    "--conda-env path needs to be a directory containing a "
                    f"bin/ directory. Got: {args.conda_env}"
                )
            args.conda_env = str(conda_path)
            self._check_conda_env_arch(conda_path)

        if args.certs:
            certs_path = Path(args.certs).expanduser().resolve()
            if not certs_path.exists():
                fatal(f"--certs file not found: {args.certs}")
            if not certs_path.is_file():
                fatal(f"--certs must point to a file, got: {args.certs}")
            args.certs = str(certs_path)

        env_mount_specs = self._parse_mounts_env_var(DEFAULT_MOUNTS_ENV_VAR)
        cli_mount_specs = list(args.mount)
        args.extra_mounts = [
            self._parse_mount_spec(mount_spec)
            for mount_spec in [*env_mount_specs, *cli_mount_specs]
        ]

        args.mask_targets = []
        args.nested_ok_targets = set()
        self._resolve_masks()
        self._resolve_ro_mounts()

        if (
            args.path_prepend
            and PurePosixPath(args.path_prepend).is_absolute()
            and not self._container_path_is_mounted(args.path_prepend)
        ):
            fatal(
                f"--path-prepend path '{args.path_prepend}' is absolute but is "
                "not available in the container. Add a matching --mount or "
                "use a workspace-relative path."
            )

    def setup_codex_config(self):
        """Create default ~/.codex dir"""
        codex_dir = Path.home() / ".codex"
        if not codex_dir.exists():
            codex_dir.mkdir(parents=True, exist_ok=True)
            LOGGER.info("Created directory: %s", codex_dir)

    def setup_claude_config(self):
        """Create default ~/.claude.json and ~/.claude/ if needed to prevent Claude Code from hanging."""
        claude_dir = Path.home() / ".claude"
        if not claude_dir.exists():
            claude_dir.mkdir(parents=True, exist_ok=True)
            LOGGER.info("Created directory: %s", claude_dir)

        claude_config = Path.home() / ".claude.json"
        if not claude_config.exists():
            claude_config.write_text("{}\n")
            LOGGER.info("Created default config: %s", claude_config)

    def setup_pi_config(self):
        """Create pi dirs if needed"""
        pi_dir = Path.home() / ".pi"
        if not pi_dir.exists():
            pi_dir.mkdir(parents=True, exist_ok=True)
            LOGGER.info("Created directory: %s", pi_dir)

    def setup_omp_config(self):
        """Create the OMP config root so it can be mounted into the container."""
        omp_dir = Path.home() / ".omp"
        if not omp_dir.exists():
            omp_dir.mkdir(parents=True, exist_ok=True)
            LOGGER.info("Created directory: %s", omp_dir)

    def _check_conda_env_arch(self, conda_path):
        """Fail if the env's python is a Mach-O binary (which won't run in Linux container)."""
        python_bin = conda_path / "bin" / "python"
        if not python_bin.is_file():
            return
        try:
            with open(python_bin, "rb") as f:
                magic = f.read(4)
        except OSError:
            return
        # Mach-O magic numbers (32/64-bit, both endiannesses, fat binaries).
        mach_o_magics = {
            b"\xfe\xed\xfa\xce",
            b"\xce\xfa\xed\xfe",
            b"\xfe\xed\xfa\xcf",
            b"\xcf\xfa\xed\xfe",
            b"\xca\xfe\xba\xbe",
            b"\xbe\xba\xfe\xca",
        }
        if magic in mach_o_magics:
            fatal(
                f"--conda-env '{conda_path}' contains macOS (Mach-O) binaries, "
                "which won't run inside the Linux container. "
            )

    def _resolve_named_conda_env(self, name):
        """Resolve a named conda env to its path using `conda env list`."""
        conda = shutil.which("conda")
        if conda is None:
            fatal(
                f"--conda-env '{name}' looks like a named env but 'conda' "
                "is not in PATH."
            )
        try:
            conda = str(conda)
            result = subprocess.run(
                [conda, "env", "list", "--json"],
                capture_output=True,
                check=True,
                text=True,
            )
        except subprocess.CalledProcessError as exc:
            fatal(f"failed to list conda envs: {exc.stderr.strip() or exc}")

        envs = json.loads(result.stdout).get("envs", [])
        for env_path in envs:
            if Path(env_path).name == name:
                return env_path
        fatal(f"--conda-env named '{name}' not found in 'conda env list'.")

    def _resolve_workspace_subpath(self, spec, option):
        """Resolve a workspace subpath to its host and container paths."""
        host_cwd = os.getcwd()
        host_path = Path(spec).expanduser()
        if not host_path.is_absolute():
            host_path = Path(host_cwd) / host_path
        host_path = host_path.resolve()

        if not self._is_path_inside_workspace(host_path, host_cwd):
            fatal(
                f"{option} path '{spec}' must be inside the current working "
                f"directory ('{host_cwd}')."
            )
        if host_path == Path(host_cwd).resolve():
            if option == "--mask":
                fatal("--mask cannot mask the entire working directory.")
            fatal(
                "--ro cannot cover the entire working directory "
                "(use --global-read-only)."
            )
        if not host_path.exists():
            fatal(f"{option} path not found: {spec}")

        container_workspace = self.args.workspace_mount or host_cwd
        rel = os.path.relpath(host_path, host_cwd)
        container_target = str(PurePosixPath(container_workspace) / rel)
        return host_path, container_target

    def _resolve_masks(self):
        """Resolve --mask paths to container targets to be shadowed."""
        args = self.args
        for spec in args.mask:
            _, container_target = self._resolve_workspace_subpath(spec, "--mask")
            if container_target not in args.mask_targets:
                args.mask_targets.append(container_target)
                args.nested_ok_targets.add(container_target)

    def _resolve_ro_mounts(self):
        """Mount selected workspace subdirectories read-only."""
        args = self.args
        for spec in args.ro:
            host_path, container_target = self._resolve_workspace_subpath(spec, "--ro")
            args.extra_mounts.append((str(host_path), container_target, True))
            args.nested_ok_targets.add(container_target)

    def _is_path_inside_workspace(self, path, host_cwd):
        """Check if a path is inside the workspace directory."""
        return Path(path).is_relative_to(host_cwd)

    def _resolve_conda_path_in_container(
        self, conda_path, host_cwd, container_workspace
    ):
        """
        Resolve conda environment path for use in container PATH.

        Returns the path to conda's bin directory as it should appear
        inside the container once mounted.
        """
        # Determine if conda env is inside or outside the workspace
        if self._is_path_inside_workspace(conda_path, host_cwd):
            # Inside workspace - use relative path
            rel = os.path.relpath(conda_path, host_cwd)
            return f"{container_workspace}/{rel}/bin"
        else:
            # Outside workspace - use absolute path
            return f"{conda_path}/bin"

    def _static_mounts(self):
        """Return mounts known before runtime env calculation."""
        args = self.args
        host_cwd = os.getcwd()
        container_workspace = args.workspace_mount or host_cwd

        mounts = [
            (host_cwd, container_workspace, args.read_only),
        ]

        mounts.extend(args.extra_mounts)

        if args.conda_env:
            conda_path = args.conda_env
            if not self._is_path_inside_workspace(conda_path, host_cwd):
                mounts.append((conda_path, conda_path, False))

        if args.certs:
            mounts.append((args.certs, CONTAINER_CERTS_PATH, True))

        return mounts

    def _container_path_is_mounted(self, container_path):
        """Return True when a container path is reachable via the mount set."""
        target = PurePosixPath(container_path)
        for _, mount_target, _ in self._static_mounts():
            mount_path = PurePosixPath(mount_target)
            if target == mount_path or target.is_relative_to(mount_path):
                return True
        return False

    def build_path(self):
        """
        Construct the container PATH environment variable based on command-line
        args like --env and --path-prepend.

        Precedence (highest to lowest):
        1. conda env bin
        2. path-prepend
        3. base PATH
        """
        args = self.args
        host_cwd = os.getcwd()
        container_workspace = args.workspace_mount or host_cwd

        path = (
            # This initial path comes from running a bare ubuntu container and
            # inspecting its default PATH
            "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:"
        )

        # Add path-prepend if specified
        if args.path_prepend:
            path_prepend = PurePosixPath(args.path_prepend)
            if path_prepend.is_absolute():
                prepend_path = str(path_prepend)
            else:
                prepend_path = str(PurePosixPath(container_workspace) / path_prepend)
            path = f"{prepend_path}:{path}"

        # Add conda env if specified (takes highest precedence)
        if args.conda_env:
            conda_path = Path(args.conda_env)
            conda_bin = self._resolve_conda_path_in_container(
                conda_path, host_cwd, container_workspace
            )
            path = f"{conda_bin}:{path}"

        return path

    def _parse_user_env(self):
        """Parse repeatable --env values into a dict."""
        env = {}
        for env_var in self.args.env:
            if "=" not in env_var:
                fatal(
                    f"invalid environment variable format '{env_var}'. "
                    "Expected KEY=VALUE."
                )
            key, value = env_var.split("=", 1)
            env[key] = value
        return env

    def _host_env_with_prefixes(self, *prefixes):
        """Return host env vars matching any of the provided prefixes."""
        return {
            key: value for key, value in os.environ.items() if key.startswith(prefixes)
        }

    def _write_sensitive_env_file(self, env_vars):
        """Write credentials etc to a file.

        `env_vars` is a dictionary.

        Values are written literally as ``KEY=VALUE``, don't include quotes.

        Returns
        -------
        tuple[str, str]
            The environment-file path and its private temporary directory.
            Directory is not deleted here.
        """
        for key, value in env_vars.items():
            if any(char in value for char in ("\r", "\n", "\0", "'", '"')):
                fatal(
                    f"sensitive environment variable {key} contains unsupported "
                    "newline, NUL, or quote characters"
                )

        temp_dir = tempfile.mkdtemp(prefix="llm-sensitive-env-")
        os.chmod(temp_dir, 0o700)
        env_path = Path(temp_dir) / "environment"
        try:
            # "x" is like "w" but fails if file already exists
            with env_path.open("x", encoding="utf-8") as env_file:
                os.chmod(env_path, 0o600)
                for key, value in env_vars.items():
                    env_file.write(f"{key}={value}\n")
        except BaseException:
            shutil.rmtree(temp_dir, ignore_errors=True)
            raise
        return str(env_path), temp_dir

    def _has_static_aws_credentials(self, env):
        """Return True when the env contains direct AWS access key credentials."""
        return bool(env.get("AWS_ACCESS_KEY_ID") and env.get("AWS_SECRET_ACCESS_KEY"))

    def _proxy_env_vars(self):
        """Resolve proxy env vars from the host environment.

        These can be set as uppercase or lowercase versions.

        For each protocol (http, https), if only one case variant is set on the
        host, use its value for both variants inside the container.  If both are
        set, pass them through as-is.
        """
        env = {}

        for lower, upper in (
            ("https_proxy", "HTTPS_PROXY"),
            ("http_proxy", "HTTP_PROXY"),
        ):
            lower_val = os.environ.get(lower)
            upper_val = os.environ.get(upper)
            if lower_val or upper_val:
                value = lower_val or upper_val
                env[lower] = lower_val or value
                env[upper] = upper_val or value

        return env

    def _codex_oauth_env(self):
        """Return omp's openai-codex token env var from the host's Codex login.

        Returns an empty dict (with a warning where useful) if the host has no
        usable, unexpired Codex access token. Expiry is checked explicitly
        because ``codex login`` doesn't. refresh.py renews the token.
        """
        try:
            auth = json.loads(CODEX_AUTH_PATH.read_text(encoding="utf-8"))
        except FileNotFoundError:
            LOGGER.info("No Codex login at %s; skipping OpenAI auth.", CODEX_AUTH_PATH)
            return {}
        except (OSError, ValueError):
            LOGGER.warning("Could not read Codex auth file %s", CODEX_AUTH_PATH)
            return {}

        try:
            access = auth["tokens"]["access_token"]
            payload = access.split(".")[1]
            padded = payload + "=" * (-len(payload) % 4)
            expiry = datetime.fromtimestamp(
                json.loads(base64.urlsafe_b64decode(padded))["exp"], timezone.utc
            )
        except (KeyError, IndexError, TypeError, AttributeError, ValueError, OSError):
            LOGGER.warning("No valid Codex access token in %s", CODEX_AUTH_PATH)
            return {}

        if expiry <= datetime.now(timezone.utc):
            LOGGER.warning(
                "Codex access token expired at %s; not passing it to the "
                "container. Run refresh.py --kind codex.",
                expiry,
            )
            return {}
        return {CODEX_TOKEN_ENV_VAR: access}

    def _bedrock_enabled(self, env):
        """Return True when the effective env enables Amazon Bedrock."""
        if self.args.cmd == "pi":
            return env.get("PI_USE_BEDROCK") == "1"
        if self.args.cmd == "claude":
            return env.get("CLAUDE_CODE_USE_BEDROCK") == "1"
        if self.args.cmd == "omp":
            return env.get("OMP_USE_BEDROCK") == "1"
        if self.args.cmd == "shell":
            return any(
                env.get(key) == "1"
                for key in (
                    "CLAUDE_CODE_USE_BEDROCK",
                    "PI_USE_BEDROCK",
                    "OMP_USE_BEDROCK",
                )
            )
        return False

    def _validate_managed_aws_profile(self):
        """Validate the managed AWS export before selecting or mounting it.

        The returned string is suitable for the CLI error shown to the user;
        ``None`` means the profile's process-provider contract is valid and
        unexpired.
        """
        config_path = AWS_MANAGED_CONFIG
        credentials_path = AWS_MANAGED_CREDENTIALS_JSON
        expected_process = "sh -c 'cat ~/.aws/llm-export/credentials.json'"

        if not config_path.is_file():
            return f"managed config is missing: {config_path}"
        try:
            config = configparser.ConfigParser(interpolation=None)
            with config_path.open(encoding="utf-8") as config_file:
                config.read_file(config_file)
        except (OSError, UnicodeError, configparser.Error):
            return f"managed config is malformed: {config_path}"

        section = f"profile {AWS_EXPORT_PROFILE}"
        if not config.has_section(section):
            return f"managed config has no [{section}] section"
        if (
            config.get(section, "credential_process", fallback="").strip()
            != expected_process
        ):
            return (
                "managed credential_process does not point to the managed "
                "credential file"
            )
        if not credentials_path.is_file():
            return f"managed credential file is missing: {credentials_path}"
        try:
            if credentials_path.stat().st_mode & 0o077:
                return "managed credential file is group- or world-readable"
            with credentials_path.open(encoding="utf-8") as credentials_file:
                credentials = json.load(credentials_file)
        except (OSError, UnicodeError, json.JSONDecodeError):
            return f"managed credential file is malformed: {credentials_path}"

        if not isinstance(credentials, dict):
            return "managed credential JSON must be an object"
        if type(credentials.get("Version")) is not int or credentials["Version"] != 1:
            return "managed credentials have an unsupported Version"
        for field in ("AccessKeyId", "SecretAccessKey", "SessionToken"):
            value = credentials.get(field)
            if not isinstance(value, str) or not value.strip():
                return f"managed credentials require a non-empty {field}"
        expiration = credentials.get("Expiration")
        if not isinstance(expiration, str) or not expiration.strip():
            return "managed credentials require Expiration"
        try:
            expires_at = datetime.fromisoformat(expiration.replace("Z", "+00:00"))
            if expires_at.tzinfo is None or expires_at.utcoffset() is None:
                return "managed credential Expiration must include a timezone"
        except ValueError:
            return "managed credential Expiration is not a valid timestamp"
        if expires_at <= datetime.now(timezone.utc):
            return "managed credentials are expired"
        return None

    def _invalid_managed_aws_profile(self, error):
        fatal(
            f"Managed AWS profile {AWS_EXPORT_PROFILE} is invalid: {error}. "
            "Refresh it with: refresh.py --aws-profile PROFILE. If you are on "
            "a remote machine, this command must be run on the local machine."
        )

    def _validate_bedrock_env(self, env):
        """Validate Bedrock-related environment requirements."""
        if (
            self._bedrock_enabled(env)
            and not env.get("AWS_PROFILE")
            and not self._has_static_aws_credentials(env)
        ):
            if self.args.cmd == "pi":
                required_flag = "PI_USE_BEDROCK=1"
            elif self.args.cmd == "omp":
                required_flag = "OMP_USE_BEDROCK=1"
            elif self.args.cmd == "shell":
                required_flag = (
                    "CLAUDE_CODE_USE_BEDROCK=1, PI_USE_BEDROCK=1, or "
                    "OMP_USE_BEDROCK=1"
                )
            else:
                required_flag = "CLAUDE_CODE_USE_BEDROCK=1"
            fatal(
                f"AWS_PROFILE must be set for {self.args.cmd} when "
                f"{required_flag}. Inherit it from the host or pass "
                "--env AWS_PROFILE=..., or create the llm-export profile with "
                "refresh.py."
            )

    def _managed_aws_mount(self, env):
        """Validate and configure the managed profile, returning its mount."""
        managed_error = self._validate_managed_aws_profile()
        if managed_error:
            self._invalid_managed_aws_profile(managed_error)
        env["AWS_CONFIG_FILE"] = CONTAINER_AWS_MANAGED_CONFIG
        return [
            (
                str(AWS_MANAGED_BUNDLE_DIR),
                CONTAINER_AWS_MANAGED_BUNDLE_DIR,
                True,
            )
        ]

    def _add_aws_environment(self, env, user_env):
        """Apply the selected AWS auth mode and return its required mounts."""
        host_aws_env = self._host_env_with_prefixes("AWS_")
        explicit_static_creds = self._has_static_aws_credentials(user_env)
        explicit_profile = user_env.get("AWS_PROFILE")

        if explicit_static_creds:
            for key, value in host_aws_env.items():
                if key != "AWS_PROFILE" and key not in AWS_STATIC_CREDENTIAL_ENV_VARS:
                    env.setdefault(key, value)
            env.pop("AWS_PROFILE", None)
            return []

        if explicit_profile:
            for key, value in host_aws_env.items():
                env.setdefault(key, value)
            for key in AWS_STATIC_CREDENTIAL_ENV_VARS:
                env.pop(key, None)
            if explicit_profile == AWS_EXPORT_PROFILE:
                return self._managed_aws_mount(env)
            if AWS_DIR.exists():
                return [(str(AWS_DIR), CONTAINER_AWS_DIR, True)]
            return []

        if AWS_MANAGED_BUNDLE_DIR.exists():
            for key, value in host_aws_env.items():
                if key != "AWS_PROFILE":
                    env.setdefault(key, value)
            env["AWS_PROFILE"] = AWS_EXPORT_PROFILE
            for key in AWS_STATIC_CREDENTIAL_ENV_VARS:
                env.pop(key, None)
            return self._managed_aws_mount(env)

        for key, value in host_aws_env.items():
            env.setdefault(key, value)
        selected_profile = host_aws_env.get("AWS_PROFILE")
        if selected_profile:
            inherited_source = f"AWS profile '{selected_profile}'"
            for key in AWS_STATIC_CREDENTIAL_ENV_VARS:
                env.pop(key, None)
        elif self._has_static_aws_credentials(env):
            inherited_source = "static AWS credentials"
        else:
            inherited_source = None
        if inherited_source:
            LOGGER.warning(
                "Managed AWS profile llm-export was not found; using inherited "
                "%s. Run refresh.py --aws-profile PROFILE to create it.",
                inherited_source,
            )
        if selected_profile and AWS_DIR.exists():
            return [(str(AWS_DIR), CONTAINER_AWS_DIR, True)]
        return []

    def build_runtime_environment(self):
        """Build the container environment and its required AWS mounts."""
        args = self.args
        user_env = self._parse_user_env()

        # Base environment
        env = {
            "HOME": "/home/devuser",
            "USER": "devuser",
            "LOGNAME": "devuser",
            "USERNAME": "devuser",
            "TOOL": args.cmd,
            "HOST_MOUNT_DIR": os.getcwd(),
            "PATH": self.build_path(),
        }

        if self.args.cmd in {"claude", "shell"}:
            env.update(self._host_env_with_prefixes("CLAUDE_CODE", "ANTHROPIC_"))
        if self.args.cmd in {"pi", "omp", "shell"}:
            env.update(self._host_env_with_prefixes("PI_"))
        if self.args.cmd in {"omp", "shell"}:
            env.update(self._host_env_with_prefixes("OMP_"))
        if self.args.cmd in {"omp", "shell"}:
            env.update(self._codex_oauth_env())

        # Pass through proxy env vars
        env.update(self._proxy_env_vars())

        # Args on the command line win over launcher defaults and inherited
        # tool-specific host env.
        env.update(user_env)

        aws_mounts = []
        if self._bedrock_enabled(env):
            aws_mounts = self._add_aws_environment(env, user_env)

        if args.certs:
            for var_name in CERT_FILE_ENV_VARS:
                env.setdefault(var_name, CONTAINER_CERTS_PATH)

        self._validate_bedrock_env(env)
        return env, aws_mounts

    def build_mounts(self, subcommand_config, aws_mounts=None):
        """Build all mounts for the container."""
        mounts = list(self._static_mounts())

        for tool in subcommand_config["credentials"]:
            mounts.extend(self._credential_mounts(tool))
            if tool == "codex":
                mounts.extend(self._codex_daemon_mounts())

            if not self.args.no_site_policy:
                policy_path = POLICY_PATHS.get(tool)
                if policy_path and Path(policy_path).is_dir():
                    mounts.append((policy_path, policy_path, True))

        mounts.extend(aws_mounts or [])

        normalized_mounts = self._normalize_mounts(mounts)
        self._warn_nested_mounts(normalized_mounts)
        return normalized_mounts

    def _codex_daemon_mounts(self):
        """Give this container its own Codex daemon, using the image's build.

        Some background...`codex` is a client of a background `codex
        app-server` daemon. It's mostly a mechanism to manage agents. When
        running natively, it uses binaries in the home directory. For the
        purposes of these containers, we would like that server to be in
        a container-specific location so that it matches versions with the
        running version of Codex.

        Codex's daemon manager expects three things: the daemon package
        directory, runtime PIDs/locks, and control sockets. These don't make
        sense to be the host's copies (PIDs are different, OS could be
        different, etc). So we overlay all three with fresh directories each
        launch. The rest of the host's ~/.codex stays as-is.

        The trick here is to create `current` as a symlink to something that we
        know will exist in the container (because we created it in the
        Dockerfile), put that symlink in a temp dir, and mount that as an
        overlay in the container's ~/.codex. The end result is that Codex looks
        in the home directory inside the container and sees the right thing.

        Without this, Codex would either complain that it can't use agents, or
        would install and auto-update its own copy of the daemon on every
        launch.
        """
        daemon_dir = Path(tempfile.mkdtemp(prefix=".llm-codex-", dir=Path.home()))
        atexit.register(shutil.rmtree, daemon_dir, ignore_errors=True)
        mounts = []
        for relative_path in CODEX_DAEMON_DIRS:
            source = daemon_dir / relative_path
            source.mkdir(parents=True)
            target = f"/home/devuser/.codex/{relative_path}"
            mounts.append((str(source), target, False))
            self.args.nested_ok_targets.add(target)
        (daemon_dir / CODEX_DAEMON_DIRS[0] / "current").symlink_to(CODEX_DAEMON_PACKAGE)
        return mounts

    def _normalize_mounts(self, mounts):
        """Deduplicate identical mounts and reject conflicting container paths."""
        container_targets = {}
        normalized = []

        for host_path, container_path, readonly in mounts:
            existing = container_targets.get(container_path)
            if existing == (host_path, readonly):
                continue

            if existing is not None and existing[0] != host_path:
                fatal(
                    "conflicting mounts for container path "
                    f"'{container_path}': '{existing[0]}' and '{host_path}'."
                )

            container_targets[container_path] = (host_path, readonly)
            normalized.append((host_path, container_path, readonly))

        return normalized

    def _warn_nested_mounts(self, mounts):
        """Warn when one container mount target nests inside another.

        Mounts whose container target is an intentionally-nested target, from
        --ro, --mask, or the Codex daemon overlays, are ignored since nesting is
        their whole purpose.
        """
        # Intentionally nested paths are recorded when their mounts are built.
        nested_ok = self.args.nested_ok_targets
        for index, (host_path, container_path, _) in enumerate(mounts):
            for other_host_path, other_container_path, _ in mounts[index + 1 :]:
                # nested_container is (parent, child)
                nested_container = self._nested_path_pair(
                    PurePosixPath(container_path),
                    PurePosixPath(other_container_path),
                )

                if not nested_container:
                    continue

                if nested_container[1] in nested_ok:
                    continue

                LOGGER.warning(
                    "nested mounts detected between '%s:%s' and '%s:%s' "
                    "(container paths '%s' and '%s'). "
                    "Nested mounts can mask each other and cause confusing "
                    "container behavior.",
                    host_path,
                    container_path,
                    other_host_path,
                    other_container_path,
                    nested_container[0],
                    nested_container[1],
                )

    def _nested_path_pair(self, first, second):
        """Return (parent, child) when one path is nested inside the other."""
        if first == second:
            return None

        if second.is_relative_to(first):
            return str(first), str(second)

        if first.is_relative_to(second):
            return str(second), str(first)

        return None

    def _credential_mounts(self, tool, readonly=False):
        """Return existing host credential paths needed by ``tool``.

        Each mount has the form ``(host_path, container_path, readonly)``. Paths in
        ``CREDENTIAL_PATHS`` are relative to host home dir and will be created
        releative to container home dir.
        """
        mounts = []
        if tool not in CREDENTIAL_PATHS:
            known_tools = ", ".join(sorted(CREDENTIAL_PATHS))
            fatal(
                f"unknown credential config '{tool}'. "
                f"Known credential configs: {known_tools}."
            )
        paths = CREDENTIAL_PATHS[tool]

        for path_str in paths:
            if not path_str.startswith("~/"):
                raise ValueError(f"Expected home-relative path, got: {path_str}")

            # Expand ~ to actual home directory
            host_path = Path(path_str).expanduser()
            path_under_home = Path(path_str[2:])  # Remove "~/"

            # Map to container home
            container_path = f"/home/devuser/{path_under_home}"

            # Only mount if it exists
            if host_path.exists():
                mounts.append((str(host_path), container_path, readonly))
                if self.args.verbose:
                    LOGGER.info("Mounting credential: %s", path_str)
            elif self.args.verbose:
                LOGGER.info("Skipping missing credential: %s", path_str)

        return mounts

    def _parse_mount_spec(self, spec):
        """Parse mount spec: 'HOST', 'HOST:CONTAINER', or 'HOST:CONTAINER:ro'."""
        if not spec or spec == ":":
            fatal(f"invalid mount specification '{spec}'.")

        parts = spec.split(":")
        readonly = False

        if parts[-1] == "ro":
            readonly = True
            parts = parts[:-1]

        if len(parts) == 1:
            resolved = str(Path(parts[0]).resolve())
            host = container = resolved
        elif len(parts) == 2:
            host, container = parts
            if not host or not container:
                fatal(
                    f"invalid mount specification '{spec}'. "
                    "Both host and container paths must be non-empty."
                )
            host = str(Path(host).resolve())
        else:
            fatal(f"invalid mount specification '{spec}'.")

        return host, container, readonly

    def _parse_mounts_env_var(self, env_var_name):
        """Parse a shell-style env var containing default mount specs."""
        value = os.environ.get(env_var_name)
        if not value:
            return []

        try:
            return shlex.split(value)
        except ValueError as exc:
            fatal(f"failed to parse ${env_var_name}: {exc}")

    def run(self):
        """Main entry point for launching a container."""
        args = self.args

        dropped_env = sorted(self.backend.dropped_host_env())
        if dropped_env:
            LOGGER.warning(
                "Ignoring host bind variables %s; their mounts will not be "
                "applied. Use --allow-host-binds to keep them, or --mount for "
                "specific paths.",
                ", ".join(dropped_env),
            )

        if not args.dry_run:
            if args.cmd in {"claude", "shell"}:
                self.setup_claude_config()
            if args.cmd in {"pi", "shell"}:
                self.setup_pi_config()
            if args.cmd in {"omp", "shell"}:
                self.setup_omp_config()
            if args.cmd in {"codex", "shell"}:
                self.setup_codex_config()
            self.backend.check_availability()
            self.backend.validate_image()

        # Config for the selected subcommand.
        subcommand_config = SUBCOMMAND_CONFIG[args.cmd]
        env_vars, aws_mounts = self.build_runtime_environment()
        mounts = self.build_mounts(subcommand_config, aws_mounts)

        # Build command args (subcommand command + any tool args from command line)
        # Special handling for shell: if args provided, use -c to execute them
        if args.cmd == "shell" and args.tool_args:
            command_args = ["/bin/bash", "-c", shlex.join(args.tool_args)]
        else:
            command_args = subcommand_config["command"] + args.tool_args

        # The following handles secret values in a way that avoids printing
        # them in dry-runs or during process inspection.
        sensitive_env = {
            key: value
            for key, value in env_vars.items()
            if is_sensitive_env(key, value)
        }
        ordinary_env = {
            key: value
            for key, value in env_vars.items()
            if key not in sensitive_env
        }
        sensitive_env_file = None
        sensitive_env_dir = None
        try:
            if sensitive_env:
                sensitive_env_file, sensitive_env_dir = self._write_sensitive_env_file(
                    sensitive_env
                )
            cmd = self.backend.build_command(
                ordinary_env, mounts, command_args, sensitive_env_file
            )

            if args.dry_run:
                # Show stripped host vars as `env -u` so the printed command
                # reproduces what would actually run.
                unset_args = [arg for key in dropped_env for arg in ("-u", key)]
                print(shlex.join(["env", *unset_args, *cmd] if unset_args else cmd))
            else:
                # Strip host env vars that would make the runtime add mounts
                # beyond the ones we chose, weakening isolation.
                subprocess.run(cmd, check=True, env=self.backend.host_env())
        finally:
            if sensitive_env_dir:
                shutil.rmtree(sensitive_env_dir, ignore_errors=True)


def build_parser():
    """Build the argument parser."""

    parser = argparse.ArgumentParser(
        description=(
            "Launch an LLM dev container via podman or singularity. "
            "Mounts the current working directory into the container."
        ),
    )

    # Backend options
    parser.add_argument(
        "--backend",
        choices=("podman", "singularity"),
        default="podman" if platform.system() == "Darwin" else "singularity",
        help="Container backend to use (default macOS is podman; otherwise singularity)",
    )
    parser.add_argument(
        "--image-name",
        default=DEFAULT_PODMAN_IMAGE,
        help="Container image name for podman (default: %(default)s, needs to match name given to build.py)",
    )
    parser.add_argument(
        "--tag",
        default=None,
        help=(
            "Image tag to use for the default registry images. By default each "
            "harness uses its own latest tag (e.g. 'codex-latest'). This tag "
            "moves when the harness releases a new version or its image reaches "
            "the staleness threshold. Use '--tag latest' for the daily build. To fix the "
            "image contents, use --image-name or --sif-path with a digest "
            "(name@sha256:...). This option replaces an existing tag."
        ),
    )
    parser.add_argument(
        "--pull", action="store_true",
        help=(
            "Always pull the image before launch (Podman only). Without this "
            "option, Podman pulls only when the registry has a different image."
        ),
    )
    parser.add_argument(
        "--arch",
        default=(
            "linux/arm64"
            if platform.machine().lower() in ("arm64", "aarch64")
            else "linux/amd64"
        ),
        help=(
            "Container platform for podman (default: host architecture, "
            "linux/arm64 or linux/amd64; needs to match arch given to build.py)"
        ),
    )
    parser.add_argument(
        "--sif-path",
        default=DEFAULT_SINGULARITY_IMAGE,
        help="Singularity image path. Relative paths resolved relative to this script (default: %(default)s)",
    )
    parser.add_argument(
        "--allow-host-binds",
        action="store_true",
        help=(
            "Keep host SINGULARITY/APPTAINER BIND, BINDPATH, and MOUNT variables, "
            "letting them add mounts. By default they are removed from the "
            "environment of singularity (singularity only)"
        ),
    )
    parser.add_argument(
        "--no-site-binds",
        action="store_true",
        help=(
            "Disable admin-configured 'bind path' entries from "
            "singularity.conf/apptainer.conf "
            "for more isolation (singularity only; allowed by default)."
        ),
    )

    # Workspace
    parser.add_argument(
        "--workspace-mount",
        help="Override workspace path inside the container (default: same as host cwd)",
    )

    # Path configuration
    parser.add_argument(
        "--path-prepend",
        help="Path relative to workspace to prepend to container PATH",
    )
    parser.add_argument(
        "--conda-env",
        help="Path to conda environment. Its bin/ is prepended to PATH",
    )
    parser.add_argument(
        "--certs",
        default=os.environ.get(DEFAULT_CERTS_ENV_VAR),
        help=(
            "Path to a PEM certificate bundle to mount into the container and "
            "export via SSL_CERT_FILE, REQUESTS_CA_BUNDLE, "
            "NODE_EXTRA_CA_CERTS, and CURL_CA_BUNDLE. "
            f"Defaults to ${DEFAULT_CERTS_ENV_VAR} when set."
        ),
    )

    # Mounts and environment
    parser.add_argument(
        "--env",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Environment variable to pass into container (repeatable)",
    )
    parser.add_argument(
        "--mount",
        action="append",
        default=[],
        help=(
            "Additional mount: HOST_PATH, HOST_PATH:CONTAINER_PATH, or "
            "HOST_PATH:CONTAINER_PATH:ro (repeatable). Defaults from "
            f"${DEFAULT_MOUNTS_ENV_VAR} are also applied when set."
        ),
    )
    parser.add_argument(
        "--no-site-policy",
        action="store_true",
        help="Do not mount host site policy directories into the container, use at your own risk",
    )
    parser.add_argument(
        "--global-read-only",
        dest="read_only",
        action="store_true",
        default=False,
        help=(
            "Mount the current working directory as read-only inside the container. "
            "See --ro if you want to selectively set subdirectories to read-only."
        ),
    )
    parser.add_argument(
        "--ro",
        action="append",
        default=[],
        metavar="PATH",
        help=(
            "Protect a subdirectory of the working directory by re-mounting it "
            "read-only on top of the read-write workspace. PATH is relative to "
            "the current working directory (or an absolute path inside it). "
            "Repeatable."
        ),
    )
    parser.add_argument(
        "--mask",
        action="append",
        default=[],
        metavar="PATH",
        help=(
            "Hide a subdirectory of the working directory from the container by "
            "shadowing it with an empty read-only directory. PATH is relative to "
            "the current working directory (or an absolute path inside it). "
            "Repeatable."
        ),
    )

    # Execution mode
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the container command without executing it",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Show verbose output including credential mount status",
    )

    parser.add_argument(
        "cmd",
        choices=tuple(SUBCOMMAND_CONFIG),
        help="Tool to run inside the container",
    )
    parser.add_argument(
        "tool_args",
        nargs=argparse.REMAINDER,
        help=argparse.SUPPRESS,
    )

    return parser


def parse_args(argv):
    """Parse command-line arguments."""
    args = build_parser().parse_args(argv)

    # An optional separator can make the launcher/tool argument boundary clear.
    if args.tool_args[:1] == ["--"]:
        args.tool_args = args.tool_args[1:]

    # Resolve the effective image tag. Our own default registry images get a
    # per-harness "latest" tag (or whatever --tag specifies); custom images are
    # left as-is unless --tag is given. The singularity reference is only
    # treated as a registry image when it uses the oras:// scheme; a local .sif
    # path is never rewritten.
    args.image_name = resolve_image_reference(
        args.image_name, args.tag, args.cmd, DEFAULT_PODMAN_IMAGE
    )
    if args.sif_path.startswith("oras://"):
        args.sif_path = resolve_image_reference(
            args.sif_path, args.tag, args.cmd, DEFAULT_SINGULARITY_IMAGE
        )

    return args


def main(argv):
    """Main entry point."""
    args = parse_args(argv)
    launcher = Launcher(args)
    launcher.run()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
