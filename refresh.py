#!/usr/bin/env python3

import argparse
import base64
import getpass
import json
import logging
import os
import shlex
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

LOGGER = logging.getLogger("refresh")


def configure_logging():
    """Configure CLI logging."""
    LOGGER.handlers.clear()
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
    LOGGER.addHandler(handler)
    LOGGER.setLevel(logging.INFO)
    LOGGER.propagate = False


# Managed profile that will be created
AWS_EXPORT_PROFILE = "llm-export"
AWS_MANAGED_BUNDLE_DIR = Path.home() / ".aws" / AWS_EXPORT_PROFILE
AWS_CREDENTIALS_JSON = AWS_MANAGED_BUNDLE_DIR / "credentials.json"
AWS_CONFIG_PATH = AWS_MANAGED_BUNDLE_DIR / "config"
MANAGED_AWS_CONFIG = """[profile llm-export]
credential_process = sh -c 'cat ~/.aws/llm-export/credentials.json'
"""

# This is public information; we can use it to rotate tokens ourselves rather
# than shell out to `codex login`. Still need `codex login` for if refresh
# token is missing.
CODEX_TOKEN_URL = "https://auth.openai.com/oauth/token"
CODEX_CLIENT_ID = "app_EMoamEEZ73f0CkXaXp7hrann"

# Refresh when the access token has less than this much life left.
CODEX_REFRESH_WINDOW = timedelta(days=1)

# ssh options for the rsync push. Speeds up the reporting of issues if the
# remote is not available.
RSYNC_SSH_OPTIONS = (
    "-o ConnectTimeout=10 -o ServerAliveInterval=15 -o ServerAliveCountMax=2"
)
# rsync --timeout: give up if no data moves for this many seconds.
RSYNC_IO_TIMEOUT = 60


CREDENTIAL_PATHS = {
    "codex": {
        "auth": ("~/.codex/auth.json",),
        "full": (
            "~/.codex/config.toml",
            "~/.codex/auth.json",
            "~/.codex/skills",
            "~/.codex/memories",
        ),
    },
    "claude": {
        "auth": ("~/.aws/llm-export",),
        "full": (
            "~/.claude/settings.json",
            "~/.claude.json",
            "~/.claude/skills",
            "~/.aws/llm-export",
        ),
    },
    "omp": {
        "auth": ("~/.codex/auth.json", "~/.aws/llm-export"),
        "full": (
            "~/.omp/agent/config.yml",
            "~/.omp/agent/skills",
            "~/.omp/agent/extensions",
            "~/.codex/auth.json",
            "~/.aws/llm-export",
        ),
    },
    "pi": {
        # Include auth.json to support ChatGPT Enterprise login, where we
        # convert the codex login auth.json into something that Pi can use
        "auth": ("~/.pi/agent/auth.json", "~/.aws/llm-export"),
        "full": (
            "~/.pi/agent/skills",
            "~/.pi/agent/settings.json",
            "~/.pi/agent/extensions",
            "~/.pi/agent/auth.json",
            "~/.aws/llm-export",
        ),
    },
}


def write_private_text(path, content):
    """Write a private file, creating its parent directory if needed. Do an
    atomic write (write to temp file and then rename) to be careful.
    """
    parent_existed = path.parent.exists()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not parent_existed:
        os.chmod(path.parent, 0o700)
    atomic_write_private_text(path, content)


def rsync_paths(paths, user, remote):
    """Copy multiple local paths to the remote home directory in one rsync call.

    Raises ``subprocess.CalledProcessError`` if rsync fails, including when the
    remote is unreachable
    """

    if not paths:
        return

    remote_host = f"{user}@{remote}" if user else remote
    relative_paths = []
    skipped_paths = []

    for path in paths:
        local_path = os.path.expanduser(path)
        if not os.path.exists(local_path):
            skipped_paths.append(path)
            continue

        home_dir = os.path.abspath(os.path.expanduser("~"))
        absolute_path = os.path.abspath(local_path)

        if os.path.commonpath([home_dir, absolute_path]) != home_dir:
            raise ValueError(
                f"Path must be inside the home directory for batched rsync: {path}"
            )
        relative_path = os.path.relpath(absolute_path, home_dir)
        relative_paths.append(relative_path)

    for path in skipped_paths:
        LOGGER.warning("skipping missing path: %s", path)

    if not relative_paths:
        LOGGER.warning("no existing paths to rsync")
        return

    LOGGER.info(
        "rsyncing these paths to %s:~/...\n\n  %s", remote_host, "\n  ".join(paths)
    )

    # BatchMode makes ssh fail instead of prompting for a passphrase, but only
    # when there's no terminal.
    ssh_cmd = f"ssh {RSYNC_SSH_OPTIONS}"
    if not sys.stdin.isatty():
        ssh_cmd += " -o BatchMode=yes"

    subprocess.run(
        [
            "rsync",
            "-arv",
            "--relative",
            f"--timeout={RSYNC_IO_TIMEOUT}",
            "-e",
            ssh_cmd,
            *relative_paths,
            f"{remote_host}:~/",
        ],
        check=True,
        cwd=os.path.expanduser("~"),
    )


def aws_export_credentials(profile=None):
    """Return validated AWS process-provider credentials."""
    cmd = ["aws", "configure", "export-credentials", "--format", "process"]
    if profile:
        cmd.extend(["--profile", profile])
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return validate_aws_process_credentials(json.loads(result.stdout))


def emit_login_event(name, enabled):
    if enabled:
        print(f"LLM_REFRESH_EVENT:{name}", file=sys.stderr, flush=True)


def ensure_aws_credentials(profile=None, notification_events=False):
    """Return usable credentials, logging in through SSO and retrying if needed."""
    try:
        credentials = aws_export_credentials(profile)
    except (
        subprocess.CalledProcessError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
    ) as error:
        LOGGER.warning(
            "AWS credential check failed (%s), running aws sso login...", error
        )
        cmd = ["aws", "sso", "login"]
        if profile:
            cmd.extend(["--profile", profile])
        emit_login_event("aws_sso_login", notification_events)
        try:
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError as login_error:
            raise RuntimeError(
                "Unable to refresh AWS SSO credentials. Run 'aws configure sso' "
                "if this profile is not configured, then retry."
            ) from login_error
        credentials = aws_export_credentials(profile)

    expiration = credentials.get("Expiration")
    if expiration:
        LOGGER.info("AWS SSO credentials expire at: %s", expiration)
    else:
        LOGGER.info("AWS SSO credentials have no expiration set.")
    return credentials


def refresh_codex(path, notification_events=False):
    """Ensure the Codex auth file holds a currently valid access token.

    ``codex login status`` reports success when an auth.json exists but doesn't
    (currently) check expiration. So here we check the JWT expiration directly
    to be sure.
    """
    try:
        auth = json.loads(path.read_text()) if path.exists() else {}
    except json.JSONDecodeError:
        auth = {}

    # No refresh token, so defer to codex login
    if not auth.get("tokens", {}).get("refresh_token"):
        LOGGER.warning("Codex: no refresh token in %s, running codex login...", path)
        emit_login_event("codex_login", notification_events)
        subprocess.run(["codex", "login"], check=True)
        return

    access = auth.get("tokens", {}).get("access_token")
    claims = decode_jwt_payload(access) if access else None
    exp = claims.get("exp") if claims else None
    expiry = datetime.fromtimestamp(exp, timezone.utc) if exp else None
    if expiry and expiry - datetime.now(timezone.utc) > CODEX_REFRESH_WINDOW:
        LOGGER.info("Codex: access token valid until %s", expiry)
        return

    LOGGER.info("Codex: access token expires at %s, refreshing...", expiry)
    # This uses Python directly
    try:
        auth = refresh_codex_tokens(path)
    except urllib.error.HTTPError as error:
        if error.code not in (400, 401, 403):
            raise
        body = error.read().decode("utf-8", "replace")
        LOGGER.warning(
            "Codex: refresh token rejected (%s): %s; running codex login...",
            error.code,
            body,
        )
        emit_login_event("codex_login", notification_events)
        subprocess.run(["codex", "login"], check=True)
        return

    access = auth.get("tokens", {}).get("access_token")
    claims = decode_jwt_payload(access) if access else None
    exp = claims.get("exp") if claims else None
    expiry = datetime.fromtimestamp(exp, timezone.utc) if exp else None
    LOGGER.info("Codex: refreshed, now valid until %s", expiry)


def decode_jwt_payload(jwt):
    """Decode the payload portion of a JWT token without verifying it."""
    try:
        parts = jwt.split(".")
        if len(parts) < 2:
            return None
        payload = parts[1].replace("-", "+").replace("_", "/")
        padding = 4 - len(payload) % 4
        if padding != 4:
            payload += "=" * padding
        decoded = base64.b64decode(payload).decode("utf-8")
        return json.loads(decoded)
    except Exception:
        return None


def refresh_codex_tokens(path):
    """Refresh Codex OAuth tokens and save them to ``path``.

    A refresh token can be used only once, so make sure we get its replacement
    from the response.
    """
    auth = json.loads(path.read_text())
    request = urllib.request.Request(
        CODEX_TOKEN_URL,
        data=json.dumps(
            {
                "client_id": CODEX_CLIENT_ID,
                "grant_type": "refresh_token",
                "refresh_token": auth["tokens"]["refresh_token"],
            }
        ).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read())

    for field in ("id_token", "access_token", "refresh_token"):
        if payload.get(field):
            auth["tokens"][field] = payload[field]
    auth["last_refresh"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    write_private_text(path, json.dumps(auth, indent=2) + "\n")
    return auth


def convert_codex_auth_to_pi(src, dest):
    """
    Upsert Codex OAuth credentials into Pi auth.json.

    Pi's auth.json may contain credentials for many providers, so this function
    preserves the existing top-level object and only updates the openai-codex
    entry. If an existing Pi auth file is malformed, fail instead of replacing
    unrelated credentials.
    """
    with open(src, "r") as f:
        codex = json.load(f)

    tokens = codex.get("tokens")
    if not tokens:
        raise ValueError("No 'tokens' key found in Codex auth.json")

    access = tokens.get("access_token")
    refresh = tokens.get("refresh_token")
    account_id = tokens.get("account_id")

    if not access or not refresh:
        raise ValueError(
            "Could not find access_token and refresh_token in Codex auth.json"
        )

    jwt = decode_jwt_payload(access)
    expires = jwt.get("exp", 0) * 1000 if jwt else 0

    pi_data = {}
    if dest.exists():
        try:
            with open(dest, "r") as f:
                pi_data = json.load(f)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Existing Pi auth.json is invalid JSON: {dest}") from exc
        if not isinstance(pi_data, dict):
            raise ValueError(
                f"Existing Pi auth.json must contain a JSON object: {dest}"
            )

    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    if expires <= now_ms:
        expired_at = datetime.fromtimestamp(expires / 1000, timezone.utc)
        raise ValueError(
            f"Codex access token in {src} expired at {expired_at}; refusing to "
            "write it to Pi auth. Run 'codex login' and retry."
        )

    pi_data["openai-codex"] = {
        "type": "oauth",
        "access": access,
        "refresh": refresh,
        "expires": expires,
    }
    if account_id:
        pi_data["openai-codex"]["accountId"] = account_id

    write_private_text(dest, json.dumps(pi_data, indent=2) + "\n")


def validate_aws_process_credentials(
    creds,
    now=None,
):
    """Validate AWS process-provider credentials returned by the AWS CLI."""
    if not isinstance(creds, dict):
        raise TypeError("AWS credential export must be a JSON object")
    if type(creds.get("Version")) is not int or creds["Version"] != 1:
        raise ValueError("AWS credential export has an unsupported Version")
    for field in ("AccessKeyId", "SecretAccessKey", "SessionToken"):
        value = creds.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"AWS credential export requires a non-empty {field}")

    expiration = creds.get("Expiration")
    if not isinstance(expiration, str) or not expiration.strip():
        raise ValueError("AWS credential export requires Expiration")
    try:
        expires_at = parse_timestamp(expiration)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "AWS credential export Expiration must be a timezone-aware timestamp"
        ) from exc
    if expires_at <= (now or datetime.now(timezone.utc)):
        raise ValueError("AWS credential export is expired")
    return creds


def atomic_write_private_text(path, content):
    """Atomically replace a private text file with mode 0600."""
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as output:
            temporary_path = Path(output.name)
            os.fchmod(output.fileno(), 0o600)
            output.write(content)
            output.flush()
        os.replace(temporary_path, path)
    except BaseException:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise


def write_managed_aws_bundle(credentials):
    """Atomically write the managed credentials and config."""
    aws_root = AWS_MANAGED_BUNDLE_DIR.parent
    aws_root_existed = aws_root.exists()
    aws_root.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not aws_root_existed:
        os.chmod(aws_root, 0o700)

    bundle_existed = AWS_MANAGED_BUNDLE_DIR.exists()
    AWS_MANAGED_BUNDLE_DIR.mkdir(exist_ok=True, mode=0o700)
    if not bundle_existed:
        os.chmod(AWS_MANAGED_BUNDLE_DIR, 0o700)

    atomic_write_private_text(
        AWS_CREDENTIALS_JSON, json.dumps(credentials, indent=2) + "\n"
    )
    atomic_write_private_text(AWS_CONFIG_PATH, MANAGED_AWS_CONFIG)
    LOGGER.info("Wrote managed AWS credentials to %s", AWS_CREDENTIALS_JSON)
    LOGGER.info(
        "Configured credential_process in %s [profile %s]",
        AWS_CONFIG_PATH,
        AWS_EXPORT_PROFILE,
    )


def parse_timestamp(expiration: str) -> datetime:
    """Parse an AWS credential expiration timestamp into an aware datetime."""
    normalized = expiration.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include a timezone")
    return parsed


def format_duration(duration: timedelta) -> str:
    """Format a duration into a compact human-readable form."""
    total_seconds = max(0, int(duration.total_seconds()))
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    parts = []
    if hours:
        parts.append(f"{hours}h")
    if minutes or hours:
        parts.append(f"{minutes}m")
    parts.append(f"{seconds}s")
    return " ".join(parts)


class _SessionCredentialProvider:
    """
    Translate between aws-bedrock-token-generator package (which expects an
    object with .load()) and botocore, which provides credentials with
    .get_credentials()
    """

    def __init__(self, session):
        self._session = session

    def load(self):
        return self._session.get_credentials()


def bedrock_export_command(profile=None, credential_expiration=None):
    """Return a shell command that exports a fresh Bedrock bearer token."""
    try:
        from aws_bedrock_token_generator import provide_token
    except ImportError as exc:
        raise RuntimeError(
            "aws-bedrock-token-generator is not installed. Install it with "
            "'pip install aws-bedrock-token-generator' or from "
            "https://github.com/aws/aws-bedrock-token-generator-python."
        ) from exc

    requested_expiry = timedelta(hours=12)
    if credential_expiration:
        expires_at = parse_timestamp(credential_expiration)
        remaining = expires_at - datetime.now(timezone.utc)
        effective = min(requested_expiry, max(remaining, timedelta()))
        LOGGER.info(
            "Bedrock token request: 12h; AWS credentials expire at %s; "
            "max possible token duration: %s",
            credential_expiration,
            format_duration(effective),
        )
    else:
        LOGGER.info(
            "Bedrock token request: 12h; AWS credentials have no reported expiration."
        )

    if profile:
        # `aws_bedrock_token_generator.provide_token` normally uses the
        # process-wide AWS credential chain. Here, give it a provider backed by
        # this session so credentials (including refreshed SSO credentials) and
        # region come from the requested profile without changing the any
        # AWS_PROFILE set in the environment.
        from botocore.session import Session

        session = Session(profile=profile)
        token = provide_token(
            region=session.get_config_variable("region")
            or os.environ.get("AWS_REGION"),
            aws_credentials_provider=_SessionCredentialProvider(session),
            expiry=requested_expiry,
        )
    else:
        token = provide_token(expiry=requested_expiry)

    return f"export AWS_BEARER_TOKEN_BEDROCK={shlex.quote(token)}"


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser."""
    user = getpass.getuser()
    ap = argparse.ArgumentParser(
        description=(
            "Refresh local Codex and AWS credentials, and optionally push "
            "them to a remote host."
        ),
    )
    ap.add_argument("--remote", help="remote hostname")
    ap.add_argument(
        "--full",
        help="When pushing to remote, transfer the full config (rather than just the auth files). Run with --show-files to see what will be pushed.",
        action="store_true",
    )
    ap.add_argument(
        "--show-files",
        help="Show the files that will be pushed to remote, and then exit",
        action="store_true",
    )
    ap.add_argument(
        "--kind",
        choices=("claude", "codex", "pi", "omp", "all"),
        default="all",
        help="Which credential set to sync (default: %(default)s)",
    )
    ap.add_argument(
        "--bedrock-export",
        action="store_true",
        help=(
            "Print a shell command that exports AWS_BEARER_TOKEN_BEDROCK "
            "using aws-bedrock-token-generator. --kind and --remote are ignored."
        ),
    )
    ap.add_argument(
        "--aws-profile",
        help=(
            "AWS source profile to read credentials from. Overrides an "
            "inherited AWS_PROFILE; without either, normal AWS CLI default "
            "profile behavior applies."
        ),
    )
    ap.add_argument(
        "--notification-events",
        action="store_true",
        help="Emit event lines on stderr for notification scripts to string-match on",
    )
    ap.add_argument(
        "--no-export-creds",
        action="store_true",
        help="Skip exporting AWS credentials into ~/.aws/llm-export",
    )
    ap.add_argument(
        "--user",
        default=user,
        help="username for remote (default: your local username)",
    )
    return ap


def parse_args(argv=None) -> argparse.Namespace:
    argv = list(sys.argv[1:] if argv is None else argv)
    return build_parser().parse_args(argv)


def transfer_paths(kind: str, full: bool, include_aws_export: bool = True) -> list[str]:
    """Return the credential/config paths selected for a remote transfer."""
    kinds = CREDENTIAL_PATHS.keys() if kind == "all" else [kind]
    category = "full" if full else "auth"
    paths = {
        path for selected in kinds for path in CREDENTIAL_PATHS[selected][category]
    }
    if not include_aws_export:
        paths.discard("~/.aws/llm-export")
    return sorted(paths)


def main() -> int:
    args = parse_args()
    configure_logging()

    if args.show_files:
        print(
            "Auth paths that will be refreshed if needed, and pushed to remote if using --remote:"
        )
        for k, paths in CREDENTIAL_PATHS.items():
            print(f"  {k}:")
            for path in paths["auth"]:
                print(f"    {path}")
        print("Full paths (will be transferred if using --full):")
        for k, paths in CREDENTIAL_PATHS.items():
            print(f"  {k}:")
            for path in paths["full"]:
                print(f"    {path}")
        sys.exit(0)

    source_profile = next(
        (
            candidate
            for candidate in (args.aws_profile, os.environ.get("AWS_PROFILE"))
            if candidate and candidate.strip()
        ),
        None,
    )

    if args.bedrock_export:
        LOGGER.info(
            "AWS source profile: %s; destination profile: %s",
            source_profile or "(AWS CLI default)",
            AWS_EXPORT_PROFILE,
        )
        try:
            credentials = ensure_aws_credentials(source_profile, args.notification_events)
            print(
                bedrock_export_command(
                    source_profile, credentials.get("Expiration")
                )
            )
        except RuntimeError as exc:
            LOGGER.error("%s", exc)
            return 1
        return 0

    refresh_aws = args.kind in ("all", "claude", "pi", "omp")
    refresh_openai = args.kind in ("all", "codex", "pi", "omp")

    if refresh_aws:
        LOGGER.info(
            "AWS source profile: %s; destination profile: %s",
            source_profile or "(AWS CLI default)",
            AWS_EXPORT_PROFILE,
        )
        credentials = ensure_aws_credentials(source_profile, args.notification_events)
        if not args.no_export_creds:
            write_managed_aws_bundle(credentials)

    if refresh_openai:
        codex_path = Path(
            os.environ.get("CODEX_AUTH_PATH", Path.home() / ".codex" / "auth.json")
        )
        pi_auth_path = Path(
            os.environ.get("PI_AUTH_PATH", Path.home() / ".pi" / "agent" / "auth.json")
        )
        refresh_codex(codex_path, args.notification_events)
        convert_codex_auth_to_pi(codex_path, pi_auth_path)
        LOGGER.info("Updated Pi Codex auth at %s", pi_auth_path)

    paths = transfer_paths(
        args.kind,
        args.full,
        include_aws_export=not args.no_export_creds,
    )

    if args.remote:
        try:
            rsync_paths(paths=paths, user=args.user, remote=args.remote)
        except subprocess.CalledProcessError as exc:
            # rsync/ssh already printed the specific error above this.
            LOGGER.error(
                "push to %s failed (rsync exit %s; not on VPN?). Credentials "
                "were refreshed locally; rerun when %s is reachable.",
                args.remote,
                exc.returncode,
                args.remote,
            )
            return 75  # BSD's EX_TEMPFAIL (error is expected to be a temporary failure)
    else:
        LOGGER.info("No --remote specified; skipping push.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
