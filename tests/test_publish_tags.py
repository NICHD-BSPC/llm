import contextlib
from datetime import date
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / ".ci/publish_tags.py"
spec = importlib.util.spec_from_file_location("publish_tags", SCRIPT)
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)

BASE = "ghcr.io/example/llm"
SIF_MANIFEST = {"annotations": {"org.opencontainers.image.created": "2026-12-01T20:02:45Z"}}
OCI_INDEX = {"manifests": [{"digest": "sha256:amd64"}]}
OCI_INSPECT = {"Created": "2026-12-01T20:00:45.089482099Z"}


class FakeSkopeo:
    """Answer skopeo list-tags / inspect calls and record copy commands."""

    def __init__(self, tags=(), raw=SIF_MANIFEST, inspect=None):
        self.tags, self.raw, self.inspect = list(tags), raw, inspect
        self.copies = []

    def __call__(self, command, **kwargs):
        if command[1] == "list-tags":
            output = {"Tags": self.tags}
        elif command[1:3] == ["inspect", "--raw"]:
            output = self.raw
        elif command[1] == "inspect":
            output = self.inspect
        else:
            self.copies.append(command)
            return mock.Mock()
        return mock.Mock(stdout=json.dumps(output))


class PublishTagsTests(unittest.TestCase):
    def publish(self, skopeo, day=5, **kwargs):
        with mock.patch.object(publisher.subprocess, "run", side_effect=skopeo), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            publisher.publish_tags(BASE, f"{BASE}:sha-abc", {"codex": "1.2.3"},
                                   date(2026, 12, day), **kwargs)
        return [command[-1].split(":")[-1] for command in skopeo.copies], output.getvalue()

    def test_new_version_moves_aliases_without_reading_dates(self):
        skopeo = FakeSkopeo(raw=None)
        tags, _ = self.publish(skopeo)
        self.assertEqual(tags, ["codex-1.2.3", "codex-latest"])
        self.assertTrue(all(c[-2] == f"docker://{BASE}:sha-abc" and "--all" in c for c in skopeo.copies))

    def test_six_days_leaves_aliases_unchanged(self):
        tags, output = self.publish(FakeSkopeo(["codex-1.2.3"]), day=7)
        self.assertEqual(tags, [])
        self.assertIn("unchanged; next refresh due 2026-12-08", output)

    def test_seven_days_refreshes(self):
        tags, _ = self.publish(FakeSkopeo(["codex-1.2.3"]), day=8)
        self.assertEqual(tags, ["codex-1.2.3", "codex-latest"])

    def test_oci_date_comes_from_image_config(self):
        skopeo = FakeSkopeo(["codex-1.2.3"], raw=OCI_INDEX, inspect=OCI_INSPECT)
        self.assertEqual(self.publish(skopeo, day=7)[0], [])
        skopeo = FakeSkopeo(["codex-1.2.3"], raw=OCI_INDEX, inspect=OCI_INSPECT)
        self.assertEqual(self.publish(skopeo, day=8)[0], ["codex-1.2.3", "codex-latest"])

    def test_force(self):
        tags, _ = self.publish(FakeSkopeo(["codex-1.2.3"], raw=None), day=2, force=True)
        self.assertEqual(tags, ["codex-1.2.3", "codex-latest"])

    def test_main_only_updates_overall_latest(self):
        for is_main in (True, False):
            tags, _ = self.publish(FakeSkopeo(), is_main=is_main)
            self.assertEqual("latest" in tags, is_main)

    def test_dry_run_only_prints(self):
        skopeo = FakeSkopeo()
        with mock.patch.object(publisher.subprocess, "run", side_effect=skopeo), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            publisher.publish_tags(BASE, f"{BASE}:sha-abc", {"codex": "1.2.3"},
                                   date(2026, 12, 5), dry_run=True)
        self.assertEqual(skopeo.copies, [])
        self.assertIn("skopeo copy --all", output.getvalue())

    def test_summary_explains_moves_and_unchanged_tags(self):
        cases = [
            (FakeSkopeo(), {}, "Yes", "New harness version"),
            (FakeSkopeo(["codex-1.2.3"]), {}, "No", "Next refresh due 2026-12-08"),
            (FakeSkopeo(["codex-1.2.3"]), {"day": 8}, "Yes", "Refresh due 2026-12-08"),
            (FakeSkopeo(["codex-1.2.3"]), {"force": True}, "Yes", "Forced refresh"),
        ]
        for skopeo, options, moving, reason in cases:
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as tmp:
                summary = Path(tmp) / "summary.md"
                summary.write_text("Existing summary\n")
                self.publish(skopeo, dry_run=True, is_main=True,
                             summary_file=summary, **options)
                text = summary.read_text()
                self.assertTrue(text.startswith("Existing summary\n"))
                self.assertIn(f"| `codex-1.2.3` | {moving} | {reason} |", text)
                self.assertIn(f"| `codex-latest` | {moving} | {reason} |", text)
                self.assertIn("| `latest` | Yes | Main branch build |", text)
                self.assertEqual(skopeo.copies, [])

    def test_summary_non_main_latest_does_not_move(self):
        with tempfile.TemporaryDirectory() as tmp:
            summary = Path(tmp) / "summary.md"
            self.publish(FakeSkopeo(), dry_run=True, summary_file=summary)
            self.assertIn("| `latest` | No | Not a main branch build |", summary.read_text())

    def test_registry_failure_stops_the_run(self):
        with mock.patch.object(publisher.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "skopeo")):
            with self.assertRaises(subprocess.CalledProcessError):
                publisher.publish_tags(BASE, f"{BASE}:sha-abc", {}, date(2026, 12, 5))

    def test_cli_passes_dispatch_options(self):
        with mock.patch.object(publisher, "publish_tags") as publish:
            publisher.main([
                "--registry-base", BASE, "--source-ref", f"{BASE}:sha-abc",
                "--version", "codex=1.2.3", "--run-date", "2026-12-05",
                "--main", "--force", "--dry-run", "--summary-file", "summary.md",
            ])
        publish.assert_called_once_with(
            BASE, f"{BASE}:sha-abc", {"codex": "1.2.3"}, date(2026, 12, 5), True, True, True, "summary.md",
        )


if __name__ == "__main__":
    unittest.main()
