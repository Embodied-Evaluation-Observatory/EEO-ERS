#!/usr/bin/env python3
"""Bind a deposited archive to the manifest, and record the DOI that came back.

Two jobs, both of which used to be done by hand and are the kind of hand-work that leaves a
release describing a tree nobody has.

    python3 tools/record_deposit.py --check-archive EEO-ERS-0.10.0-draft.tar.gz
    python3 tools/record_deposit.py --record EEO-ERS-0.10.0-draft.tar.gz \
        --version 0.10.0-draft --doi 10.5281/zenodo.XXXXXXX --concept 10.5281/zenodo.24982254

`--check-archive` opens the GitHub tag archive and compares every file in it against
`MANIFEST.json`: a file the manifest does not list, a file the manifest lists but the archive
lacks, or a hash that differs, all fail. RELEASE.md has claimed since 0.9 that the archive is
what makes the deposit checkable; until this existed, nothing checked it.

`--record` verifies the archive first, then writes the sha256 of the archive itself and the
version DOI into `registry.md`, appends the DOI to `CHANGELOG.md`, and regenerates the derived
files. It edits, it does not commit: the deposit metadata is a reviewable diff like any other.

It writes the registry row when the row is not there yet, rather than requiring a hand-written
placeholder first. A `not deposited` row is an intention dressed as a record: it is the same
object the registry stopped carrying in 0.10 when it was narrowed to adoptions and
implementations. A row should be created by the event it reports, and inherit the DOI in the
same write — which is also what makes the "never publish a CFF pointing at an unresolvable DOI"
rule enforceable: there is no state in which the row exists without one.

Neither job talks to Zenodo. Deposits are minted by hand (RELEASE.md §2), which is why the
version DOI has to be handed in rather than fetched.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tarfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "MANIFEST.json"
REGISTRY = ROOT / "registry.md"
CHANGELOG = ROOT / "CHANGELOG.md"


def sha256_stream(fh) -> str:
    h = hashlib.sha256()
    for chunk in iter(lambda: fh.read(1 << 16), b""):
        h.update(chunk)
    return h.hexdigest()


def check_archive(path: Path) -> tuple[bool, list[str], str]:
    """Return (ok, problems, archive_sha256)."""
    want = json.loads(MANIFEST.read_text())["files"]
    problems: list[str] = []
    seen: dict[str, str] = {}
    with tarfile.open(path, "r:*") as tf:
        for m in tf.getmembers():
            if not m.isfile():
                continue
            parts = Path(m.name).parts
            if len(parts) < 2:
                problems.append(f"{m.name}: file at the archive root, expected inside one directory")
                continue
            rel = str(Path(*parts[1:]))
            if rel == "MANIFEST.json":
                continue           # it cannot hash itself; its presence is checked by the deposit
            fh = tf.extractfile(m)
            seen[rel] = sha256_stream(fh) if fh else ""
    for rel in sorted(set(want) - set(seen)):
        problems.append(f"missing from the archive: {rel}")
    for rel in sorted(set(seen) - set(want)):
        problems.append(f"in the archive but not in MANIFEST.json: {rel}")
    for rel in sorted(set(want) & set(seen)):
        if want[rel] != seen[rel]:
            problems.append(f"hash differs: {rel}")
    with path.open("rb") as fh:
        digest = sha256_stream(fh)
    return (not problems), problems, digest


def record(version: str, doi: str, concept: str, digest: str, archive_name: str) -> None:
    text = REGISTRY.read_text()
    row = (f"| {version} | `{doi}` | `{concept}` | tag archive `{archive_name}`, "
           f"sha256 `{digest}` |")
    lines = text.split("\n")
    out, replaced, placeholder = [], False, None
    for ln in lines:
        if ln.startswith(f"| {version} |") and "not deposited" in ln:
            placeholder = ln
            out.append(row)
            replaced = True
            continue
        if ln.startswith(f"| {version} |") and "zenodo" in ln:
            out.append(row)             # re-recording a version corrects its row
            replaced = True
            continue
        out.append(ln)
    if not replaced:
        # No row yet: create it, newest first, under the Deposits table header. The row is
        # written by the deposit itself, so it never exists in a `not deposited` state.
        head = next((i for i, ln in enumerate(lines) if ln.strip() == "## Deposits"), None)
        if head is None:
            raise SystemExit("registry.md has no '## Deposits' section")
        sep = next((i for i in range(head, len(lines))
                    if lines[i].startswith("|") and set(lines[i].replace("|", "").strip()) <= {"-", " "}),
                   None)
        if sep is None:
            raise SystemExit("registry.md: the Deposits table has no header separator")
        out.insert(sep + 1, row)
    REGISTRY.write_text("\n".join(out))

    log = CHANGELOG.read_text()
    entry = (f"- **{version}** deposited on {date.today().isoformat()}: version DOI `{doi}`, "
             f"concept `{concept}`, archive `{archive_name}` sha256 `{digest}`.")
    lines = log.split("\n")
    start = next((i for i, ln in enumerate(lines)
                  if ln.startswith("## ") and version in ln), None)
    if start is None:
        raise SystemExit(f"CHANGELOG.md has no section for {version}")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    last = max(i for i in range(start, end) if lines[i].strip())
    if lines[last].startswith("- "):
        lines.insert(last + 1, entry)
    else:
        lines[last + 1:last + 1] = ["", entry]
    CHANGELOG.write_text("\n".join(lines))
    if replaced:
        print(f"registry.md: replaced {'the not-deposited placeholder' if placeholder else 'an existing row'}")
    else:
        print(f"registry.md: added the row for {version}")
    print("changelog:   appended the deposit line")


def self_test() -> int:
    """Both directions, because a check that cannot fail is not a check."""
    import io
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "EEO-ERS-selftest"
        root.mkdir()
        blob = subprocess.run(["git", "archive", "HEAD"], cwd=ROOT, check=True,
                              stdout=subprocess.PIPE).stdout
        tarfile.open(fileobj=io.BytesIO(blob)).extractall(root, filter="data")

        clean = Path(td) / "clean.tar.gz"
        with tarfile.open(clean, "w:gz") as tf:
            tf.add(root, arcname="EEO-ERS-selftest")
        ok, problems, _ = check_archive(clean)
        if not ok:
            print("FAIL: a clean git archive was rejected: " + "; ".join(problems[:3]))
            return 1

        (root / "EXTRA.md").write_text("not in the manifest\n")
        (root / "VERSION").write_text("0.99.0-draft\n")
        dirty = Path(td) / "dirty.tar.gz"
        with tarfile.open(dirty, "w:gz") as tf:
            tf.add(root, arcname="EEO-ERS-selftest")
        ok, problems, _ = check_archive(dirty)
        if ok:
            print("FAIL: an archive with an extra file and an edited file was accepted")
            return 1
        if not any("EXTRA.md" in p for p in problems):
            print("FAIL: the extra file was not reported")
            return 1
        if not any("hash differs: VERSION" in p for p in problems):
            print("FAIL: the edited file was not reported as a hash mismatch")
            return 1
        print("PASS: the archive check accepts a clean tag archive and rejects an extra "
              "file and an edited file")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("archive", type=Path, nargs="?")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--check-archive", action="store_true")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--version")
    ap.add_argument("--doi")
    ap.add_argument("--concept")
    a = ap.parse_args()

    if a.self_test:
        return self_test()
    if a.archive is None:
        print("FAIL: an archive path is required (or --self-test)")
        return 1
    if not a.archive.exists():
        print(f"FAIL: {a.archive} does not exist")
        return 1
    ok, problems, digest = check_archive(a.archive)
    for p in problems[:20]:
        print(f"  FAIL {p}")
    if len(problems) > 20:
        print(f"  ... and {len(problems) - 20} more")
    if not ok:
        print(f"FAIL: the archive does not match MANIFEST.json ({len(problems)} problem(s)); "
              "a deposit of this file would describe a tree the manifest does not")
        return 1
    print(f"ok   archive matches MANIFEST.json ({len(json.loads(MANIFEST.read_text())['files'])} files); "
          f"sha256 {digest}")

    if a.check_archive and not a.record:
        return 0

    if not (a.version and a.doi and a.concept):
        print("FAIL: --record needs --version, --doi and --concept (deposits are minted by hand)")
        return 1
    record(a.version, a.doi, a.concept, digest, a.archive.name)
    for cmd in (["python3", "tools/gen_counts.py"], ["python3", "tools/gen_manifest.py"]):
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode:
            print(f"FAIL: {cmd[1]} did not run cleanly")
            return 1
    print("regenerated COUNTS.json and MANIFEST.json; review the diff, then commit")
    print("the tag cannot be amended now: a deposited tag is immutable (RELEASE.md §1)")
    return 0


if __name__ == "__main__":
    sys.exit(main())