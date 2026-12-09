#!/usr/bin/env python3
"""Generate MANIFEST.json from the tree, or check that it still describes the tree.

The manifest used to be edited by hand. That is how it came to list a file that had
been deleted and to keep saying `0.9.0-draft` while `VERSION` said `0.9.1-draft`: two
fields nobody regenerated, in the artefact whose whole job is to describe the release.

Usage:
    python3 tools/gen_manifest.py            # rewrite MANIFEST.json
    python3 tools/gen_manifest.py --check    # exit 1 unless it matches the tree

`--check` compares the version string, the file set and every hash, and ignores
`generated_at_utc`, which is a timestamp and not a claim about the tree.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "MANIFEST.json"
SKIP = {"MANIFEST.json"}


def tracked_files() -> list[str]:
    """Every tracked path, or every file on disk when git is unavailable (a tarball)."""
    try:
        out = subprocess.run(
            ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout
        return sorted(p for p in out.split("\n") if p)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return sorted(
            str(p.relative_to(ROOT)) for p in ROOT.rglob("*")
            if p.is_file() and ".git" not in p.parts
        )


def sha256(rel: str) -> str:
    h = hashlib.sha256()
    with open(ROOT / rel, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def build() -> dict:
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    stamp = (
        datetime.fromtimestamp(int(epoch), timezone.utc)
        if epoch else datetime.now(timezone.utc)
    )
    return {
        "standard": "EEO-ERS",
        "version": (ROOT / "VERSION").read_text().strip(),
        "status": "draft",
        "generated_at_utc": stamp.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
        "license": {
            "text": "CC-BY-4.0 (LICENSE-CC-BY-4.0.txt)",
            "code": "Apache-2.0 (LICENSE-APACHE-2.0.txt)",
        },
        "files": {rel: sha256(rel) for rel in tracked_files() if rel not in SKIP},
    }


def main() -> int:
    fresh = build()
    if "--check" in sys.argv:
        if not MANIFEST.exists():
            print("FAIL: MANIFEST.json is missing; run python3 tools/gen_manifest.py")
            return 1
        old = json.loads(MANIFEST.read_text())
        problems = []
        if old.get("version") != fresh["version"]:
            problems.append(f"version: manifest says {old.get('version')!r}, VERSION says {fresh['version']!r}")
        oldf, newf = old.get("files", {}), fresh["files"]
        for rel in sorted(set(oldf) - set(newf)):
            problems.append(f"listed but not in the tree: {rel}")
        for rel in sorted(set(newf) - set(oldf)):
            problems.append(f"in the tree but not listed: {rel}")
        for rel in sorted(set(oldf) & set(newf)):
            if oldf[rel] != newf[rel]:
                problems.append(f"hash differs: {rel}")
        if problems:
            for p in problems:
                print(f"FAIL: {p}")
            print("run: python3 tools/gen_manifest.py")
            return 1
        print(f"MANIFEST.json matches the tree ({len(newf)} files, version {fresh['version']})")
        return 0

    MANIFEST.write_text(json.dumps(fresh, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote MANIFEST.json: {len(fresh['files'])} files, version {fresh['version']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
