import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import build


class GithubBuildTokenTests(unittest.TestCase):
    def test_token_is_only_forwarded_in_actions(self):
        for actions, token, expected in (
            ("true", "test-token", True),
            ("false", "test-token", False),
            ("", "test-token", False),
            ("true", "", False),
        ):
            with self.subTest(actions=actions, token=bool(token)):
                with patch.dict(os.environ, GITHUB_ACTIONS=actions, GITHUB_TOKEN=token):
                    with patch.object(build, "run") as run:
                        build.build_image("test-image", "linux/amd64")
                command = run.call_args.args[0]
                self.assertEqual("id=github_token,env=GITHUB_TOKEN" in command, expected)
                self.assertNotIn("test-token", " ".join(command))

    def test_installer_authenticates_only_api_without_logging_token(self):
        script = (build.REPO_ROOT / "docker/install-omp.sh").read_text()
        for authenticated in (False, True):
            with self.subTest(authenticated=authenticated), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                # Synthetic credential fixture; only its path is inserted into the script.
                fixture_path = root / "token"
                if authenticated:
                    fixture_path.write_text("test-secret-token")
                common = root / "common.sh"
                common.write_text('''set -euxo pipefail
NODE_ARCH=x64
fetch() { printf '%s\\n' "$@" >> "$FETCH_LOG"; }
jq() { printf '%s\\n' fake-release-value; }
sha256sum() { read -r checksum; }
install() { :; }
''')
                script_path = root / "install.sh"
                script_path.write_text(
                    script.replace("/tmp/build/common.sh", str(common))
                    .replace("/run/secrets/github_token", str(fixture_path))
                )
                log = root / "fetch.log"
                result = subprocess.run(
                    ["bash", str(script_path)], cwd=root,
                    env={**os.environ, "FETCH_LOG": str(log)},
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotIn("test-secret-token", result.stdout + result.stderr)
                requests = log.read_text()
                self.assertEqual(requests.count("Authorization: Bearer test-secret-token"),
                                 int(authenticated))
                # Authentication precedes the API URL, never the asset request.
                asset_request = requests.split("--speed-limit", 1)[1]
                self.assertNotIn("Authorization", asset_request)
