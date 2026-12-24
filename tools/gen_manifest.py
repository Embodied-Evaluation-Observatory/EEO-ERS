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

The write refuses a half-staged tree and then stages itself. The manifest describes the *index*, and it is written after whatever
`git add` put there, so a manifest left unstaged is a manifest that the commit does not carry:
`git add -A && gen_manifest.py && git commit` ships the previous manifest, and `--check` fails on
the next run — on the commit that was supposed to be the release. Staging one path is smaller
than the ritual it replaces.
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


def unstaged_files() -> list[str]:
    """Tracked files whose worktree bytes differ from the index — the bytes this tool cannot see.

    `sha256` hashes the index blob, so a file edited but not staged is invisible to it: the
    manifest would describe the tree as it was before the edit, and the first `--check` after the
    commit would report `hash differs` on exactly that file.
    """
    try:
        out = subprocess.run(
            ["git", "diff", "--name-only"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout
        return sorted(p for p in out.split("\n") if p)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return []


def untracked_files() -> list[str]:
    """Files on disk that git would still add: present in the tree, absent from the release."""
    try:
        out = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout
        return sorted(p for p in out.split("\n") if p and p not in SKIP)
    except (subprocess.CalledProcessError, FileNotFoundError):
        return []


def sha256(rel: str) -> str:
    """Hash the bytes the release ships: the index entry, not the working-tree file.

    A working-tree file can differ from its blob for reasons that have nothing to do with the
    release — a checkout that rewrites line endings is the usual one — and hashing it made
    `--check` depend on how the repository happened to be checked out. Git's own object is the
    thing a reader downloads, so that is what gets hashed.
    """
    path = ROOT / rel
    if path.is_symlink() or not path.is_file():
        top = rel.split("/")[0]
        raise SystemExit(
            f"the index carries a non-file entry: {rel}\n"
            f"  the manifest hashes bytes of blobs; a symlink's blob is the path it points at, and a\n"
            f"  directory or a submodule has no bytes at all, so none of them can be described here.\n"
            f"  This is almost always a local artefact that got staged (a virtualenv, a build\n"
            f"  directory). Remove it from the index, keeping it on disk:\n"
            f"      git rm -r --cached {top}\n"
            f"  and ignore it, so the next `git add -A` cannot stage it again."
        )
    h = hashlib.sha256()
    try:
        blob = subprocess.run(
            ["git", "cat-file", "blob", f":{rel}"], cwd=ROOT, capture_output=True, check=True
        ).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        blob = path.read_bytes()
    for chunk in [blob]:
        h.update(chunk)
    return h.hexdigest()


def build() -> dict:
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    stamp = (
        datetime.fromtimestamp(int(epoch), timezone.utc)
        if epoch else datetime.now(timezone.utc)
    )
    version = (ROOT / "VERSION").read_text().strip()
    return {
        "standard": "EEO-ERS",
        "version": version,
        # the status is read off the artefact. It was a constant `draft` until 1.0.0 shipped a
        # manifest that called a released standard a draft — a claim no test compared with VERSION
        "status": "draft" if version.endswith("-draft") else "released",
        "generated_at_utc": stamp.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
        "license": {
            "text": "CC-BY-4.0 (LICENSE-CC-BY-4.0.txt)",
            "code": "Apache-2.0 (LICENSE-APACHE-2.0.txt)",
        },
        # the tree, not the index: a file that exists but is not yet added is still part of
        # the artefact a reader would see, and a manifest that silently omits it describes
        # nothing. `--check` then refuses a tree with untracked files, because a release is
        # the index and a check against a half-staged tree cannot fail for the right reason.
        "files": {
            rel: sha256(rel)
            for rel in sorted(set(tracked_files()) | set(untracked_files()))
            if rel not in SKIP
        },
    }


def main() -> int:
    fresh = build()
    if "--check" in sys.argv:
        if not MANIFEST.exists():
            print("FAIL: MANIFEST.json is missing; run python3 tools/gen_manifest.py")
            return 1
        old = json.loads(MANIFEST.read_text())
        problems = []
        for rel in untracked_files():
            problems.append(f"not in the index: {rel} — a release is the index, not the working tree")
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

    unstaged = unstaged_files()
    if unstaged:
        shown = ", ".join(unstaged[:5]) + ("" if len(unstaged) <= 5 else ", ...")
        print(f"FAIL: {len(unstaged)} tracked file(s) differ from the index: {shown}")
        print("the manifest hashes the index, so stage first: "
              "git add -A && python3 tools/gen_manifest.py")
        return 1

    MANIFEST.write_text(json.dumps(fresh, indent=2, ensure_ascii=False) + "\n")
    print(f"wrote MANIFEST.json: {len(fresh['files'])} files, version {fresh['version']}")
    # The bytes just written describe the index; unless they are also *in* the index, the commit
    # carries the previous manifest and `--check` fails on it afterwards.
    staged = subprocess.run(["git", "add", "--", "MANIFEST.json"], cwd=ROOT,
                            capture_output=True, text=True)
    if staged.returncode:
        if (ROOT / ".git").exists():
            print("FAIL: could not stage MANIFEST.json; the commit would carry the previous one")
            return 1
        print("note: no git checkout; MANIFEST.json is written but nothing could be staged")
    pending = untracked_files()
    if pending:
        print(f"note: {len(pending)} file(s) not in the index yet; --check will refuse until they are added")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
