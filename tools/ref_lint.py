#!/usr/bin/env python3
"""Reference lint: does every clause, rule and section this tree cites exist in this tree?

The 0.10.2 change log and ERS-13 both carried a sentence — "the same kind of statement
ERS-2 makes when it calls `deff` exact for a mean and not for a distributional distance" —
about text ERS-2 does not contain. It survived review because nothing resolved the
reference: a reader who trusts it never greps, and the writer had already moved on. That
is a diligence failure, and diligence is the wrong thing to fix it with. A tag cannot be
moved, so the check has to run before the tag.

What is checked, all of it mechanical:

- `ERS-n` — a clause heading `## ERS-n —` exists in `spec/ERS.md`;
- `R-n.m[x]` — the rule ID is emitted by `tools/validate.py` (a rule the prose names and
  the validator never prints is a claim nothing enforces);
- `§0.n` — a section `## 0.n` exists in `spec/terms.md`;
- `Annex A` — `spec/annex-A.md` exists;
- **verbatim quotations.** A quoted span of prose must occur in this tree, whitespace
  normalised, unless it is marked `†` — a change log has to be able to quote the sentence it
  withdrew. An earlier attempt at this flagged 14 spans, every one a false positive caused by
  a line wrap inside the quotation — so the fix was one normalisation, not the removal of the
  check. It is worth keeping because ERS-10 now forbids rewriting a quotation: the only legal
  quotation is a verbatim one, which leaves the checker a decidable question (substring, after
  folding whitespace) instead of the undecidable one it used to attempt (is this a fair
  paraphrase?). The 0.10.2 defect — ERS-13 and the change log describing what ERS-2 says, in
  words ERS-2 does not use — fails this check, in both places it appears.

A quotation is in scope when the sentence around it attributes it to a clause (it names an
`ERS-n` or a `§0.n`), and it is checked against clause text *other than the section quoting it*:
comparing against the whole tree would accept a sentence because the tree contains it, which is
how the 0.10.2 sentence survived a reading of the tree that contained it. Table cells are labels
whose clause is a column, not an attribution, and are out of scope. A span that is neither in
clause text nor in `tools/quotes-accepted.txt` fails, so every exception is a line a reviewer can
read.

**What this cannot see, stated rather than discovered later.** A bare assertion about another
clause — the 0.10.2 sentence as it stood in ERS-13, with no quotation marks around it — has no
span to check, and no resolver can decide whether a paraphrase is fair. That is why the fix for
D2 was not only to delete the sentence but to put the statement into ERS-2, where the next
reader meets it in the clause that owns it; and why ERS-10 now requires that a claim about
another clause be a quotation rather than a summary. The check enforces the rule; the rule is
what makes the check possible.


    python3 tools/ref_lint.py            # identifiers and quotations
    python3 tools/ref_lint.py --ids-only # identifiers only, to bisect a failure
Exit 0 clean, 1 dangling or unverifiable quotation, 2 nothing to lint.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "tools/quotes-accepted.txt"
SPEC = ROOT / "spec"
ERS = SPEC / "ERS.md"
TERMS = SPEC / "terms.md"
VALIDATE = ROOT / "tools/validate.py"
SOURCES = [ERS, TERMS, SPEC / "rungs.md", SPEC / "annex-A.md", SPEC / "matrix.md",
           ROOT / "CHANGELOG.md", ROOT / "README.md", ROOT / "rationale.md",
           ROOT / "RELEASE.md", ROOT / "registry.md"]

CLAUSE = re.compile(r"^## (ERS-\d+) —", re.M)
SECTION = re.compile(r"^## (0\.\d+) ", re.M)
RULE_REF = re.compile(r"\bR-\d+\.\d+[a-z]?\b")
RULE_DEF = re.compile(r'"(R-\d+\.\d+[a-z]?)"')
QUOTED = re.compile(r"`([^`]{24,})`|“([^”]{24,})”")
PROSE = re.compile(r'^[^={}/\\:<>"]+$')


def sections(text: str, pattern: re.Pattern) -> dict[str, str]:
    """Split a document into named sections at its heading matches."""
    marks = [(m.group(1), m.start()) for m in pattern.finditer(text)]
    out: dict[str, str] = {}
    for i, (name, start) in enumerate(marks):
        end = marks[i + 1][1] if i + 1 < len(marks) else len(text)
        out[name] = text[start:end]
    return out


def norm(s: str) -> str:
    return " ".join(s.replace("–", "-").replace("—", "-").split()).strip(" .,;:")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--ids-only", action="store_true",
                    help="skip the quotation check (identifiers only)")
    args = ap.parse_args()

    if not ERS.exists():
        print("no spec/ERS.md", file=sys.stderr)
        return 2

    spec_text = ERS.read_text()
    clause_sections = sections(spec_text, CLAUSE)
    terms_sections = sections(TERMS.read_text(), SECTION)
    validate_text = VALIDATE.read_text()
    rules_defined = set(RULE_DEF.findall(validate_text))

    dangling: list[tuple[str, int, str]] = []
    checked = 0
    for src in SOURCES:
        if not src.exists():
            continue
        lines = src.read_text().splitlines()
        in_code = False
        for n, line in enumerate(lines, 1):
            if line.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for ref in re.findall(r"\bERS-\d+\b", line):
                checked += 1
                # ERS-0 is `spec/terms.md`; every other clause is a heading in ERS.md.
                if ref == "ERS-0":
                    if not terms_sections:
                        dangling.append((src.name, n, "ERS-0: spec/terms.md has no sections"))
                elif ref not in clause_sections:
                    dangling.append((src.name, n, f"{ref}: no such clause heading"))
            for ref in RULE_REF.findall(line):
                checked += 1
                if ref not in rules_defined:
                    dangling.append((src.name, n, f"{ref}: the validator never emits this rule"))
            for ref in re.findall(r"§(0\.\d+)", line):
                checked += 1
                if ref not in terms_sections:
                    dangling.append((src.name, n, f"§{ref}: no such section in spec/terms.md"))
            for ref in re.findall(r"[Aa]nnex A\b", line):
                checked += 1
                if not (SPEC / "annex-A.md").exists():
                    dangling.append((src.name, n, "Annex A: spec/annex-A.md is missing"))

    bad_quotes: list[tuple[str, int, str]] = []
    if not args.ids_only:
        # A quotation is checked against clause text other than the section that quotes it.
        # Comparing it against the whole tree would accept any sentence that is quoted
        # somewhere — including the one under test, which is how the 0.10.2 sentence survived
        # a reading of the tree that contained it.
        ledger = set()
        if LEDGER.exists():
            for line in LEDGER.read_text().splitlines():
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                ledger.add(norm(line.split(" :: ")[0].strip()))

        units: list[tuple[str, str]] = []
        for doc in [ERS, TERMS, SPEC / "annex-A.md", SPEC / "rungs.md"]:
            if not doc.exists():
                continue
            text = doc.read_text()
            for name, body in sections(text, CLAUSE if doc == ERS else SECTION).items() or \
                    {"(whole)": text}.items():
                units.append((f"{doc.name}:{name}", norm(body)))

        def quoted_in(text: str) -> list[tuple[int, str]]:
            """Quotations in a document: backticked, curly-quoted, and straight-quoted.

            Straight quotes are paired in order within a paragraph rather than matched
            left-to-right, because a left-to-right scan pairs a closing quote with the next
            opening one and invents spans out of the prose between them — 414 of them, the first
            time this was tried.
            """
            out = []
            starts = [0] + [m.end() for m in re.finditer(r"\n\s*\n", text)]
            ends = [m.start() for m in re.finditer(r"\n\s*\n", text)] + [len(text)]
            for para_start, para_end in zip(starts, ends):
                para = text[para_start:para_end]
                if para.lstrip().startswith("|"):
                    continue  # a table cell is a label; the clause next to it is a column, not
                              # an attribution of what the cell says
                spans: list[tuple[int, str]] = []
                for m in QUOTED.finditer(para):
                    spans.append((m.start(), next(g for g in m.groups() if g)))
                marks = [i for i, ch in enumerate(para) if ch == '"']
                for a, b in zip(marks[0::2], marks[1::2]):
                    spans.append((a, para[a + 1:b]))
                for off, span in sorted(spans):
                    # Only a quotation attributed to another clause is in scope — the sentence
                    # around it names the clause it quotes. Scare quotes that ask what a rung
                    # answers, or name a table's columns, are not quotations of clause text and
                    # are not this check's business; demanding they occur elsewhere is how the
                    # first version of the check found 34 quotations in a tree that had none.
                    window = para[max(0, off - 160):off + len(span)]
                    if not re.search(r"\bERS-\d+\b|§0\.\d", window):
                        continue
                    before = para[:off].rstrip()
                    if before.endswith("†") or len(span.split()) < 4 or not PROSE.match(span):
                        continue
                    if not span[:1].isalpha() and not span[:1] in "`":
                        continue
                    out.append((text.count("\n", 0, para_start + off) + 1, span))
            return out

        for src in SOURCES:
            if not src.exists():
                continue
            text = src.read_text()
            mine = sections(text, CLAUSE if src == ERS else SECTION) or {"(whole)": text}
            for own, body in mine.items():
                for line, span in quoted_in(body):
                    checked += 1
                    target = norm(span)
                    if any(own != name.split(":")[-1] and target in other
                           for name, other in units):
                        continue
                    if target in ledger:
                        continue
                    base = text[:text.index(body)].count("\n") if body != text else 0
                    bad_quotes.append((src.name, base + line, " ".join(span.split())))

    msg = f"ref-lint: {checked} reference(s), {len(dangling)} dangling, {len(bad_quotes)} unverified quotation(s)"
    if bad_quotes:
        print(msg, file=sys.stderr)
        for where, line, what in bad_quotes:
            print(f"  {where}:{line}: no such text in this tree — {what!r}", file=sys.stderr)
        for where, line, what in dangling:
            print(f"  {where}:{line}: {what}", file=sys.stderr)
        return 1
    if dangling:
        print(msg, file=sys.stderr)
        for where, line, what in dangling:
            loc = f"{where}:{line}" if line else where
            print(f"  {loc}: {what}", file=sys.stderr)
        return 1
    if not args.quiet:
        print(msg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
