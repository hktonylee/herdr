import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts import changelog, fork_manifest, preview


class ForkManifestTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.artifacts = Path(temp.name)
        self.output = self.artifacts / "fork"
        for name in preview.EXPECTED_ASSET_NAMES.values():
            (self.artifacts / name).write_bytes(name.encode())

    def write(self, tag, version="0.9.5"):
        fork_manifest.write_manifest(tag, version, "abc123", self.artifacts, self.output)

    def test_channels_use_fork_assets_and_matching_checksums(self):
        self.write("v0.9.5")
        self.write("preview-2026-12-25-abc123")
        stable = json.loads((self.output / "latest.json").read_text())
        build = json.loads((self.output / "preview.json").read_text())
        self.assertEqual(build["build_id"], "2026-12-25-abc123")
        self.assertEqual(build["base_version"], stable["version"])
        self.assertEqual(build["assets"]["windows-x86_64"]["format"], "zip")
        base = "https://github.com/hktonylee/herdr/releases/download"
        for target, name in preview.EXPECTED_ASSET_NAMES.items():
            digest = hashlib.sha256(name.encode()).hexdigest()
            self.assertEqual(stable["assets"][target], f"{base}/v0.9.5/{name}")
            self.assertEqual(stable["sha256"][target], digest)
            asset = build["assets"][target]
            self.assertEqual(asset["url"], f"{base}/preview-2026-12-25-abc123/{name}")
            self.assertEqual(asset["sha256"], digest)

    def test_stable_history_and_version_checks(self):
        self.write("v0.9.5")
        self.write("v0.9.6", "0.9.6")
        with self.assertRaises(changelog.ChangelogError):
            self.write("v0.9.5")
        with self.assertRaises(ValueError):
            self.write("v0.9.7")
        stable = json.loads((self.output / "latest.json").read_text())
        self.assertEqual(stable["version"], "0.9.6")
        self.assertEqual(set(stable["releases"]), {"0.9.5", "0.9.6"})

    def test_missing_artifact_prevents_publication(self):
        (self.artifacts / "herdr-macos-aarch64").unlink()
        with self.assertRaises(FileNotFoundError):
            self.write("v0.9.5")
        self.assertFalse(self.output.exists())
