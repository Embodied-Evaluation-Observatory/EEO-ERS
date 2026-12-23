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

`--record` verifies the archive first, then writes the size and the sha256 of the file itself and
the version DOI into `registry.md`, appends the DOI to `CHANGELOG.md`, and regenerates the derived
files. The row says `deposit archive`, because that is the only relation the tool can observe: the
file it hashed is the file the editor uploaded. `--tag-archive` turns the other relation into a
measurement — pass the archive GitHub built for the tag and the row claims `byte-identical` only
when the two sha256 agree, `content-identical — N files, same per-file sha256` only when the
manifest check passes on both, and nothing at all when it does not. It edits, stages the two files
it rewrote, and does not commit: the deposit metadata is a reviewable diff like any other.
Staging is not a convenience. `gen_manifest.py` hashes the *index*, so a tool that rewrites
`registry.md` and `CHANGELOG.md` and then asks for a manifest of them records their previous
bytes — and ships a deposit commit whose own manifest fails its own check on the next run.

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


def sha256_file(path: Path) -> str:
    with path.open("rb") as fh:
        return sha256_stream(fh)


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


def tag_identity(tag_archive: Path, deposit_digest: str) -> tuple[str, list[str]]:
    """Return (note, problems): what the row may say about the codeload archive.

    The note is evidence, not decoration. `byte-identical` is a claim about two files and is made
    only when their sha256 agree. `content-identical` is a claim about every file inside them and is
    made only when the manifest check passes on the tag archive — the deposit archive was checked
    before this function was called. Anything else returns problems, and the caller writes no note.
    """
    ok, problems, tag_digest = check_archive(tag_archive)
    if not ok:
        return "", [f"the tag archive does not match MANIFEST.json: {p}" for p in problems[:5]]
    n = len(json.loads(MANIFEST.read_text())["files"])
    size = f"{tag_archive.stat().st_size:,}".replace(",", " ")
    if tag_digest == deposit_digest:
        return (f"; tag archive `{tag_archive.name}`, {size} B, sha256 `{tag_digest}`, "
                f"byte-identical"), []
    return (f"; tag archive `{tag_archive.name}`, {size} B, sha256 `{tag_digest}`, "
            f"content-identical — {n} files, same per-file sha256"), []


def record(version: str, doi: str, concept: str, digest: str, archive_name: str,
           size: int, note: str) -> None:
    text = REGISTRY.read_text()
    human_size = f"{size:,}".replace(",", " ")
    row = (f"| {version} | `{doi}` | `{concept}` | deposit archive `{archive_name}`, "
           f"{human_size} B, sha256 `{digest}`{note} |")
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

    # The archive is cut from HEAD and compared with the manifest on disk, so the two describe
    # the same tree only when the tree is committed. A check that cannot run is not a check that
    # failed, and this one used to report the difference as a rejected archive.
    dirty = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT,
                           capture_output=True, text=True, check=True).stdout.strip()
    if dirty:
        print("cannot run: the tree differs from HEAD, so a HEAD archive and MANIFEST.json "
              "describe different trees (first line: " + dirty.splitlines()[0] + ")")
        print("commit first: git add -A && git commit, then python3 tools/record_deposit.py "
              "--self-test")
        return 2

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
        # Identity, in both directions. Two archives of the same 150 files are not the same file,
        # and a tool that cannot tell the two relations apart writes whichever one it assumed.
        again = Path(td) / "again"
        tarfile.open(fileobj=io.BytesIO(blob)).extractall(again, filter="data")
        rebuild = Path(td) / "rebuild.tar.gz"
        with tarfile.open(rebuild, "w:gz") as tf:
            tf.add(again, arcname="EEO-ERS-selftest")

        note, probs = tag_identity(clean, sha256_file(clean))
        if probs or "byte-identical" not in note:
            print("FAIL: an archive compared with itself was not byte-identical")
            return 1
        note, probs = tag_identity(clean, sha256_file(rebuild))
        if probs or "content-identical" not in note:
            print("FAIL: a rebuild of the same tree was not content-identical: "
                  + ("; ".join(probs) or note))
            return 1
        (again / "EXTRA.md").write_text("not in the manifest\n")
        tampered = Path(td) / "tampered.tar.gz"
        with tarfile.open(tampered, "w:gz") as tf:
            tf.add(again, arcname="EEO-ERS-selftest")
        note, probs = tag_identity(tampered, sha256_file(rebuild))
        if not probs:
            print("FAIL: an archive with an extra file was accepted as a witness")
            return 1

        print("PASS: the archive check accepts a clean tag archive and rejects an extra "
              "file and an edited file")
        print("PASS: identity is measured, not assumed — byte-identical, content-identical, "
              "and neither")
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
    ap.add_argument("--tag-archive", type=Path,
                    help="the archive GitHub built for this tag (codeload); compared, never assumed")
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
    note = ""
    if a.tag_archive is None:
        print("note: no --tag-archive given; the row will claim nothing about the codeload archive")
    else:
        if not a.tag_archive.exists():
            print(f"FAIL: {a.tag_archive} does not exist")
            return 1
        note, problems = tag_identity(a.tag_archive, digest)
        for p in problems:
            print(f"  FAIL {p}")
        if problems:
            print("FAIL: no relation can be claimed against an archive that does not match "
                  "MANIFEST.json; the row is not written")
            return 1
        print(f"ok   tag archive: {note.lstrip('; ')}")
    record(a.version, a.doi, a.concept, digest, a.archive.name, a.archive.stat().st_size, note)
    # Two files were just rewritten and are not staged. The manifest hashes the index, so
    # regenerating it now would record their pre-deposit blobs, and the first `--check` after
    # the commit would report "hash differs" on the deposit commit itself. Two named paths is
    # the smallest way to keep the tool's output consistent with its own claim.
    staged = subprocess.run(["git", "add", "--", "registry.md", "CHANGELOG.md"],
                            cwd=ROOT, capture_output=True, text=True)
    if staged.returncode:
        print("FAIL: could not stage registry.md and CHANGELOG.md; the manifest hashes the index, "
              "so a manifest written now would record the pre-deposit blobs")
        return 1
    r = subprocess.run(["python3", "tools/gen_counts.py"], cwd=ROOT)
    if r.returncode:
        print("FAIL: gen_counts.py did not run cleanly")
        return 1
    # `gen_manifest.py` refuses a tree that differs from the index, and the line above just
    # rewrote COUNTS.json: it is staged here for the same reason as the other two, and the
    # manifest is regenerated last, when everything it describes is in the index.
    staged = subprocess.run(["git", "add", "--", "COUNTS.json"], cwd=ROOT,
                            capture_output=True, text=True)
    if staged.returncode:
        print("FAIL: could not stage COUNTS.json; the manifest hashes the index")
        return 1
    r = subprocess.run(["python3", "tools/gen_manifest.py"], cwd=ROOT)
    if r.returncode:
        print("FAIL: gen_manifest.py did not run cleanly")
        return 1
    print("registry.md and CHANGELOG.md are staged, so MANIFEST.json hashes what will be committed")
    print("regenerated COUNTS.json and MANIFEST.json; review the diff, then commit")
    print("the tag cannot be amended now: a deposited tag is immutable (RELEASE.md §1)")
    return 0


if __name__ == "__main__":
    sys.exit(main())