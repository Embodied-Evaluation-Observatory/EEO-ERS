#!/usr/bin/env python3
"""Check that the deposit metadata does not claim a fact about a version it is not.

Every one of these files describes the same release from a different angle, and three releases
in a row shipped a sentence that had been true of the previous one. The checks are deliberately
narrow: they compare claims that name a *version number* against the table that records what
happened, which is `registry.md`.

    python3 tools/meta_check.py            # exit 1 on any claim that cannot be confirmed

Rules:

1. `VERSION`, `.zenodo.json` `version`, `CITATION.cff` `version`, the README status line and the
   two README prose anchors (citation block, licensing example) agree, and all carry `draft` while
   the series is a draft. The status line's deposited-history list is exempt: it names earlier
   versions and their DOIs on purpose.
2. `.zenodo.json`'s `isIdenticalTo` related identifier points at the tag of *this* version.
3. In `CITATION.cff`, a description of the form "version DOI of <version>" must carry the DOI
   that `registry.md` records for that version — a file cannot cite a real DOI under the wrong
   version number, which resolves to a different release and reads as if it were this one.
4. The current version's own DOI is treated the same way, and is decided by the record rather
   than by the clock: while `registry.md` has no row for it the description must say "to be
   minted" (§3 of `RELEASE.md`), and once a post-tag bookkeeping commit writes the row the
   description must carry that DOI and must stop saying "to be minted". One test, both sides of
   the tag; it is a fact about the artifact, not about when the file was read.

Nothing here talks to the network: the comparison is against the repository's own record.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = (ROOT / "VERSION").read_text().strip()
problems: list[str] = []


def fail(msg: str) -> None:
    problems.append(msg)


def registry_dois() -> dict[str, str]:
    """version -> version DOI, from the Deposits table."""
    out: dict[str, str] = {}
    for line in (ROOT / "registry.md").read_text().splitlines():
        m = re.match(r"\|\s*([0-9A-Za-z.\-]+)\s*\|\s*`?(10\.[^`|\s]+)`?\s*\|", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def main() -> int:
    dois = registry_dois()

    zen = json.loads((ROOT / ".zenodo.json").read_text())
    cff_text = (ROOT / "CITATION.cff").read_text()

    # 1. one version string, everywhere it is machine-readable
    if zen.get("version") != VERSION:
        fail(f".zenodo.json version {zen.get('version')!r} != VERSION {VERSION!r}")
    m = re.search(r'^version:\s*"?([^"\n]+)"?\s*$', cff_text, re.M)
    if not m or m.group(1).strip() != VERSION:
        fail(f"CITATION.cff version {m.group(1).strip() if m else None!r} != VERSION {VERSION!r}")
    readme = (ROOT / "README.md").read_text().splitlines()[0:8]
    if not any(VERSION in ln for ln in readme):
        fail(f"README status line does not name {VERSION}")
    if VERSION.endswith("-draft") and "-draft" not in json.dumps(zen.get("version", "")):
        fail(".zenodo.json version lost its draft marker")

    # 1b. The two README prose anchors — the citation block and the licensing example — name
    # VERSION too. The status line's deposited-history list legally names earlier versions and
    # their DOIs, so this checks those two sections only, not every version string in the README.
    readme_text = (ROOT / "README.md").read_text()

    def readme_section(name, following):
        start = readme_text.index(f"## {name}")
        end = readme_text.index(f"## {following}", start) if following else len(readme_text)
        return readme_text[start:end]

    licensing = readme_section("Licensing", "Citation")
    citation = readme_section("Citation", None)
    lic = re.search(r"reported under EEO-ERS\s+([0-9]+\.[0-9]+\.[0-9]+) \(CC BY 4\.0\)", licensing)
    cit = re.search(r"version ([0-9]+\.[0-9]+\.[0-9]+), 2026\.", citation)
    if not lic or lic.group(1) != VERSION:
        fail(f"README licensing example names {lic.group(1) if lic else None!r}, "
             f"not VERSION {VERSION!r}")
    if not cit or cit.group(1) != VERSION:
        fail(f"README citation block names {cit.group(1) if cit else None!r}, "
             f"not VERSION {VERSION!r}")

    # 2. the tag the deposit claims to be identical to
    tags = [r for r in zen.get("related_identifiers", [])
            if r.get("relation", "").lower() == "isidenticalto"]
    if not tags:
        fail(".zenodo.json has no isIdenticalTo related identifier")
    for r in tags:
        if not r.get("identifier", "").rstrip("/").endswith(f"/releases/tag/v{VERSION}"):
            fail(f".zenodo.json isIdenticalTo points at {r.get('identifier')!r}, not tag v{VERSION}")

    # 3 and 4. a version DOI is cited under the version it belongs to
    for value, desc in re.findall(r'- type:\s*"doi"\s*\n\s*value:\s*"([^"]+)"\s*\n'
                                  r'\s*description:\s*"([^"]*)"', cff_text):
        m = re.search(r"version DOI of ([0-9A-Za-z.\-]+)", desc)
        if not m:
            continue
        cited = m.group(1)
        if cited == VERSION:
            # At the tag this rule read "a version DOI cannot exist yet", tested by looking for
            # the words "to be minted". Whether it exists is now a fact about the artifact, not
            # about the clock: if registry.md records the row, the DOI is minted and the value
            # must match; if it does not, the claim is unresolvable and the description has to
            # say "to be minted". One test covers the tag and every post-tag bookkeeping commit.
            want = dois.get(cited)
            if want is None:
                if "to be minted" not in desc:
                    fail(f"CITATION.cff names a version DOI for {cited} that registry.md does not "
                         f"record; say \"to be minted\" until the deposit writes the row")
            elif want != value:
                fail(f"CITATION.cff: {value} is labelled as the version DOI of {cited}, "
                     f"but registry.md records {want} for {cited}")
            elif "to be minted" in desc:
                fail(f"registry.md records the version DOI of {cited} ({want}) but CITATION.cff "
                     f"still describes it as to be minted; the deposit wrote the row")
            continue
        want = dois.get(cited)
        if want is None:
            fail(f"CITATION.cff cites a version DOI for {cited}, which registry.md does not record")
        elif want != value:
            fail(f"CITATION.cff: {value} is labelled as the version DOI of {cited}, "
                 f"but registry.md records {want} for {cited}")

    # The other direction: a description that still announces a mint, attached to the DOI the
    # record already holds, is a file that has not been updated since the deposit.
    for value, desc in re.findall(r'- type:\s*"doi"\s*\n\s*value:\s*"([^"]+)"\s*\n'
                                  r'\s*description:\s*"([^"]*)"', cff_text):
        if "to be minted" in desc and dois.get(VERSION) == value:
            fail(f"CITATION.cff calls {value} to be minted, but registry.md records it as the "
                 f"version DOI of {VERSION}; the deposit wrote the row")

    for p in problems:
        print(f"FAIL  {p}")
    if problems:
        print(f"\n{len(problems)} metadata claim(s) cannot be confirmed against registry.md.")
        return 1
    print(f"ok    deposit metadata agrees with VERSION {VERSION} and with registry.md "
          f"({len(dois)} deposited version(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
