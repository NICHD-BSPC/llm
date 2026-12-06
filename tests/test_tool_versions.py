import gzip
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

SCRIPT = Path(__file__).resolve().parents[1] / ".ci/tool_versions.py"
spec = importlib.util.spec_from_file_location("tool_versions", SCRIPT)
tool_versions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool_versions)


class ToolVersionTests(unittest.TestCase):
    @patch.object(tool_versions, "fetch")
    def test_resolve_from_install_sources(self, fetch):
        fetch.side_effect = [
            gzip.compress(b"Package: claude-code\nVersion: 2.1.2-1\n\n"
                          b"Package: unrelated\nVersion: 9.0.0\n\n"
                          b"Package: claude-code\nVersion: 2.1.10-1\n"),
            b'{"version": "0.174.0"}',
            b'{"version": "1.8.0"}',
            b'{"tag_name": "v19.4.4"}',
        ]
        self.assertEqual(tool_versions.resolve_latest(), {
            "claude": "2.1.10-1", "codex": "0.174.0", "pi": "1.8.0", "omp": "19.4.4",
        })
        urls = [call.args[0] for call in fetch.call_args_list]
        self.assertIn("binary-amd64/Packages.gz", urls[0])
        self.assertEqual(urls[1], "https://registry.npmjs.org/@openai/codex/latest")
        self.assertIn("@earendil-works/pi-coding-agent/latest", urls[2])
        self.assertIn("oh-my-pi/releases/latest", urls[3])

    def test_claude_version_ordering(self):
        versions = ["2.1.9-1", "2.1.10-2", "2.1.10-10", "2.2.0-1", "3.0.0-1"]
        self.assertEqual(
            sorted(reversed(versions), key=tool_versions.claude_version_key), versions
        )
        self.assertEqual(tool_versions.claude_version_key("2.1.332-1"), (2, 1, 332, 1))

    def test_reject_unsupported_claude_version_formats(self):
        for version in ("2.1.332", "1:2.1.332-1", "2.1.332~rc1-1", "2.1.332-1ubuntu1"):
            with self.subTest(version=version), self.assertRaisesRegex(
                ValueError, "Unsupported Claude apt version format"
            ):
                tool_versions.claude_version_key(version)

    @patch.object(tool_versions, "fetch", return_value=b'{"tag_name": "vbad\\nvalue"}')
    def test_reject_invalid_upstream_version(self, fetch):
        with self.assertRaises(ValueError):
            tool_versions.resolve_latest(["omp"])

    @patch.dict(os.environ, {"GITHUB_TOKEN": "test-token"})
    @patch.object(tool_versions, "urlopen")
    def test_token_only_sent_to_github(self, urlopen):
        response = Mock()
        response.read.return_value = b"{}"
        urlopen.return_value.__enter__.return_value = response
        tool_versions.fetch("https://api.github.com/repos/can1357/oh-my-pi/releases/latest")
        self.assertEqual(urlopen.call_args.args[0].get_header("Authorization"), "Bearer test-token")
        tool_versions.fetch("https://registry.npmjs.org/@openai/codex/latest")
        self.assertIsNone(urlopen.call_args.args[0].get_header("Authorization"))

    @patch.object(tool_versions, "resolve_latest", return_value={"omp": "19.4.4"})
    def test_manifest_output(self, resolve):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "versions.json"
            with patch("sys.argv", [str(SCRIPT), "--output", str(path)]):
                tool_versions.main()
            self.assertEqual(json.loads(path.read_text()), {"omp": "19.4.4"})
