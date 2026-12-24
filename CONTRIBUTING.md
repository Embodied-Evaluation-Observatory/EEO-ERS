# Contributing to EEO-ERS

The draft series closed at 1.0.0 and the clause text is frozen, so a hostile reading is still
the useful contribution: it becomes an erratum or the next version, not an edit in place. Three
ways in, in ascending order of effort.

To break the standard rather than adapt to it — a clause that can be satisfied without saying
anything, a reading that changes nothing, a validator that passes the wrong report — `ATTACK.md`
states what counts as an attack, what an answer must look like, and which doors are closed. Its
rules are not this file's rules: an attack is answered with a patch or a refusal, and never with a
patch request.

## 1. Run the validator on a release you know

```bash
python3 tools/validate.py your_report.json
```

Every REJECTED verdict names a clause and a rule. If the reason is wrong — the clause does
not say what the validator thinks it says — that is a bug in one of the two, and it is the
most valuable report you can send. Open an issue with the report JSON (redact what you
must) and the verdict.

## 2. Adopt a clause

`registry.md` explains the entry format. A partial adoption is a valid entry: one column is
enough to be listed, and ERS-2 alone changes how a table is read.

## 3. Change the standard

- One clause per pull request, and the PR title starts with the clause ID (`ERS-2: …`).
- Text changes go in `spec/`, machine-readable changes in `schema/clauses.json`. Run
  `python3 tools/gen_matrix.py` afterwards; the matrix is generated, never hand-edited.
- A new requirement takes the next free number. A retired clause keeps its number and moves
  to `spec/retired/` with a pointer. Nothing is ever renumbered.
- Run `bash tests/run_fixture.sh`. If a change alters a verdict, either the golden fixture or
  the rule is wrong; say which in the PR.

## Style

One requirement per clause, one sentence per requirement where possible. Numbers carry
their units (operations, episodes, clusters) or they do not go in. If a clause needs a
formula, the formula belongs in `spec/annex-A.md`, not in a footnote.
