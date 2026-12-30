"""Build update metadata from the five artifacts of a fork release."""

import hashlib
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from scripts import changelog, preview


def next_version(base: str, tags: list[str]) -> str:
    pattern = re.compile(rf"v{re.escape(base)}\.([1-9][0-9]*)")
    revisions = (int(match[1]) for tag in tags if (match := pattern.fullmatch(tag)))
    return f"{base}.{max(revisions, default=0) + 1}"


def write_manifest(tag: str, version: str, commit: str, artifacts: Path, output: Path) -> None:
    hashes = {
        target: hashlib.sha256((artifacts / name).read_bytes()).hexdigest()
        for target, name in preview.EXPECTED_ASSET_NAMES.items()
    }
    notes = f"Herdr {tag}"
    if tag.startswith("preview-"):
        path = output / "preview.json"
        content = preview.build_manifest(
            output=path, repo="hktonylee/herdr", tag=tag, build_id=tag.removeprefix("preview-"),
            commit=commit, built_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            base_version=version, protocol=changelog.read_protocol_version(),
            notes=notes, shas=hashes, retain=30,
        )
    else:
        if not re.fullmatch(rf"v{re.escape(version)}\.[1-9][0-9]*", tag):
            raise ValueError("stable tag must append a positive revision to the Cargo version")
        version = tag.removeprefix("v")
        urls = preview.default_asset_urls("hktonylee/herdr", tag)
        path = output / "latest.json"
        current = preview.read_json(path) or {}
        if current:
            changelog.ensure_manifest_is_outdated(current, version)
        content = changelog.build_latest_json(
            version, notes, urls, hashes, releases=current.get("releases"),
        )
    output.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    import os
    import tomllib

    version = tomllib.loads(Path("Cargo.toml").read_text())["package"]["version"]
    if sys.argv[1] == "--next-version":
        tags = preview.run_git(["tag", "--list", f"v{version}.*"]).splitlines()
        print(next_version(version, tags))
    else:
        write_manifest(sys.argv[1], version, os.environ["GITHUB_SHA"], Path("artifacts"), Path(sys.argv[2]))
