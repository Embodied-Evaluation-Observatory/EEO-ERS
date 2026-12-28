#!/usr/bin/env python3
"""Bump the four machine-readable version fields, and refuse to do it silently.

    python3 tools/bump_version.py 1.0.1 --date 2026-12-26            # write
    python3 tools/bump_version.py 1.0.1 --date 2026-12-26 --check    # dry run: report, change nothing

`VERSION`, `.zenodo.json`, `CITATION.cff`, the README status line and the two README prose anchors
(citation block, licensing example) have to say the same version, and `tools/meta_check.py` is the
check that they do. That check reads **version fields** and the two prose anchors; it cannot read
other prose. The failure this script exists for is the one meta_check cannot see: a bump performed by
find-and-replace whose anchor has drifted, which matches nothing, leaves the version fields correct
everywhere and the prose still describing the previous release — green everywhere, and a reader told
the wrong thing.

So every edit below is an `assert anchor in text` followed by a single replacement, and a drifted
anchor stops the run and names itself before anything is written. Anchors are exact strings from the
tree this script ships in; if a release changes their wording, the script fails rather than guessing,
which is the property a backfill needs.

What it does NOT do: mint a DOI, add a `registry.md` row, or move the previous version's DOI entry to
the past tense of a deposit that has not happened. Those are facts about a deposit, and a script that
invented them would be the D6 defect with a nicer interface.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (file, anchor, replacement-template) — `{v}` and `{prev}` are filled per run. Each anchor is a
# sentence this tree actually contains; a miss is a refusal, never a skipped edit.
EDITS = [
    ("VERSION", "{prev}", "{v}"),
    ("CITATION.cff", 'version: "{prev}"', 'version: "{v}"'),
    # The abstract is prose and states the version in a sentence; meta_check reads the field above it
    # and not this, which is the same blind spot the README tense had.
    ("CITATION.cff", "Version {prev};", "Version {v};"),
    # `date-released` is a third date in the tree, beside the README status line's; both must be the
    # date this release carries, and a stale one is a deposit record dated to the previous release.
    ("CITATION.cff", 'date-released: "{prev_date}"', 'date-released: "{date}"'),
    # Two README prose anchors name the version outside the machine fields. They lagged through two
    # tags because no gate read them; they move here with the rest, and meta_check asserts the two
    # equal VERSION. The status line's deposited-history list is exempt: it legally names earlier
    # versions and their DOIs, and this anchor is the citation block and the licensing example only.
    ("README.md", "version {prev}, 2026.", "version {v}, 2026."),
    ("README.md", "reported under EEO-ERS\n{prev} (CC BY 4.0)",
     "reported under EEO-ERS\n{v} (CC BY 4.0)"),
]


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def plan(v: str, prev: str, date: str, prev_date: str) -> list[tuple[Path, str, str]]:
    # Edits accumulate per file: two edits to the same file must both survive, so each one starts from
    # the text the previous one produced rather than from the file on disk (which nothing has written
    # yet). Reading disk per edit is how a second replacement silently reverts the first.
    state: dict[Path, str] = {}
    for rel, anchor, repl in EDITS:
        p = ROOT / rel
        text = state.get(p, read(p))
        a = anchor.format(v=v, prev=prev, date=date, prev_date=prev_date)
        r = repl.format(v=v, prev=prev, date=date, prev_date=prev_date)
        # the assertion that closes the silent no-op: an anchor that is not there is a refusal
        if a not in text:
            raise SystemExit(f"anchor drifted: {rel}: {a!r} not found — refusing to write, because a "
                             "replacement that matches nothing leaves the prose describing the "
                             "previous release while every version field agrees")
        state[p] = text.replace(a, r, 1)
    out: list[tuple[Path, str, str]] = [(p, read(p), t) for p, t in state.items()]

    # The entry that says "the release this file describes" is the previous version's own DOI, and it
    # moves to the past tense exactly once — when that version is deposited, which is a row in
    # registry.md. The rule is biconditional: the entry says "describes" iff the registry has no row for
    # that version. Both halves are refusals, because either mismatch is a citation pointing at the
    # wrong release.
    reg = read(ROOT / "registry.md")
    deposited = re.search(rf"^\|\s*{re.escape(prev)}\s*\|", reg, re.M) is not None
    cp = ROOT / "CITATION.cff"
    ctext = state.get(cp, read(cp))
    anchor = f'description: "version DOI of {prev}, the release this file describes"'
    if deposited and anchor in ctext:
        state[cp] = ctext.replace(
            anchor, f'description: "version DOI of {prev}, the release before this one"', 1)
    elif deposited:
        raise SystemExit(f"CITATION.cff does not carry the entry describing {prev}, but registry.md "
                         "records its deposit: the file describes some other release")
    elif anchor in ctext:
        raise SystemExit(f"CITATION.cff says its entry describes {prev}, and registry.md has no row "
                         f"for {prev}: the description asserts a deposit the registry does not record")

    # The README status line carries three facts in one sentence — the version, the date, and the
    # deposit state — so it is edited as one replacement. The previous version's deposit facts stay
    # where they are; what changes is which version the sentence is about and what it says about the
    # new one, which at this point is that there is no DOI yet.
    p = ROOT / "README.md"
    text = state.get(p, read(p))
    m = re.search(r"\*\*Status: released, (\S+)\*\* on (\d{4}-\d{2}-\d{2})", text)
    if not m or m.group(1) != prev:
        raise SystemExit("anchor drifted: README.md: the status line does not name the previous "
                         f"version {prev!r} — refusing to rewrite a sentence about the wrong release")
    text = text.replace(m.group(0), f"**Status: released, {v}** on {date}", 1)
    # The deposit state is a separate clause of the same sentence, and the previous version's deposit
    # stays: what is added is the new version's, which at this point is that it has no DOI yet.
    dep = re.search(r"· deposited: [^·]+|· deposit pending[^·]+", text)
    if not dep or f"deposit pending for {v}" in text:
        raise SystemExit("anchor drifted: README.md: no deposit clause to carry the new version's "
                         "state — refusing to publish a status line that does not say whether the "
                         "release it names has a DOI")
    seg = (f" · deposit pending for {v}: the version DOI is recorded in `registry.md` by the deposit "
           f"commit, and until then a report should cite the release as {v} without a DOI")
    text = text.replace(dep.group(0), dep.group(0).rstrip() + seg, 1)
    out.append((p, read(p), text))

    # `.zenodo.json` is JSON, so it is edited as data rather than as text — and the tag it names is
    # asserted, because a deposit record pointing at the previous release's tag is D6.
    zp = ROOT / ".zenodo.json"
    doc = json.loads(read(zp))
    if doc.get("version") != prev:
        raise SystemExit(f".zenodo.json says {doc.get('version')!r}, expected the previous version "
                         f"{prev!r}: this script bumps one step and does not overwrite an unknown state")
    doc["version"] = v
    tags = [r for r in doc.get("related_identifiers", []) if r.get("relation") == "isIdenticalTo"]
    if len(tags) != 1 or not tags[0]["identifier"].endswith("/v" + prev):
        raise SystemExit(".zenodo.json isIdenticalTo does not name the previous tag: refusing to "
                         "repoint a provenance claim that is not where this script expects it")
    tags[0]["identifier"] = tags[0]["identifier"][: -len(prev)] + v

    notes = doc.get("notes", "")
    if "Released " + prev not in notes:
        raise SystemExit(f".zenodo.json notes do not start from 'Released {prev}': the deposit copies "
                         "this field verbatim, so a note that does not name the release it describes "
                         "is refused rather than appended to")
    doc["notes"] = notes.replace("Released " + prev, "Released " + v, 1)

    # The description is prose no script can compose: it has to say what this version is. What a
    # script can do is refuse to ship one that never names it — the failure this release hit, where
    # the tagged `.zenodo.json` still ended at "1.0.0 changes no clause" and the deposit would have
    # described the previous release as this one.
    if v not in doc.get("description", ""):
        raise SystemExit(f".zenodo.json description does not name {v}. The Zenodo deposit copies this "
                         "field verbatim, so write the paragraph first: what this version changes, and "
                         "what it does not")
    out.append((zp, read(zp), json.dumps(doc, indent=2, ensure_ascii=False) + "\n"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("version")
    ap.add_argument("--date", required=False, default=None)
    ap.add_argument("--prev", default=None)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    if not re.fullmatch(r"\d+\.\d+\.\d+", args.version):
        raise SystemExit("a version is X.Y.Z")
    prev = args.prev or read(ROOT / "VERSION").strip()
    m = re.search(r'date-released: "(\d{4}-\d{2}-\d{2})"', read(ROOT / "CITATION.cff"))
    if not m:
        raise SystemExit("CITATION.cff has no date-released to move; refusing to guess the date this "
                         "release carries")
    prev_date = m.group(1)
    date = args.date
    if date is None:
        m = re.search(r"\*\*Status: released, [^*]+\*\* on (\d{4}-\d{2}-\d{2})", read(ROOT / "README.md"))
        date = m.group(1) if m else None
    if not date:
        raise SystemExit("no --date and no date in the README status line to keep")

    for path, before, after in plan(args.version, prev, date, prev_date):
        rel = path.relative_to(ROOT)
        if before == after:
            print(f"  unchanged  {rel}")
            continue
        print(f"  {'would change' if args.check else 'changed'}  {rel}")
        if not args.check:
            path.write_text(after, encoding="utf-8")

    if args.check:
        print("\ndry run: nothing written")
    else:
        print("\nnext: python3 tools/meta_check.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
