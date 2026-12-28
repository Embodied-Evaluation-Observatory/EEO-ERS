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

## Adding a field: what the closure rule means (answers to #3)

The schema is closed by rule: fifteen data objects carry `additionalProperties: false`, and the list
is generated, not asserted — `spec/closure-impact.md` names each object with its JSON Pointer and the
clause that owns it, and `tools/acceptance_delta.py` regenerates it from the schema pair. A key inside
one of those objects, and not named in its `properties`, is not "not yet in the schema": it is
rejected.

**Q1 — which objects are closed.** Exactly the fifteen listed there (`artifacts` and its three
sub-objects, `correlation`, `degenerate`, `preregistration`, `report` and `report.release`, `rung`,
`triple` and its two sub-objects, `type1[]` items, `units`), plus every object whose schema entry
says `additionalProperties: false` in `schema/ers-report.schema.json`. The two lists are the same
list; the document is the readable projection of it. The criterion is not editorial: an object is
closed when a clause enumerates its fields, because an enumerated field set that a report may extend
is not an enumeration.

**Q2 — is there an extension mechanism.** Not today. There is no `extensions` namespace, no
`schema_version` with a migration path, and no declared rule that additions ride a minor release —
though the last is what happens in practice, since a field the clauses enumerate is a schema change
and a schema change is a version. An `extensions` object with a declared naming convention is the
leading candidate and remains undecided: it trades the discipline that produces a decidable field set
for the ability to add a field without a release, and that trade is the same decision as #7's
question about negative declarations and as the rung a model-based release belongs to. One decision,
three faces; this file does not take it.

**Q3 — how the validator treats an unknown field.** It rejects, and it names both the object and the
key. Two messages, and the difference between them is the answer to the question:

```console
$ python3 tools/validate.py /tmp/probe_b2.json
  [       fail] ERS-2 R-SCHEMA  schema violation at correlation: Additional properties are not allowed ('se_clust' was unexpected)
```

That is an **unknown field**: the object is named (`correlation`) and the key is named
(`se_clust`). An **invalid value** reads differently — same rule ID, same shape, a different
sentence:

```console
  [       fail] ERS-9 R-SCHEMA  schema violation at rung/claimed: 'out-of-ladder' is not one of ['A', 'A-', 'B', 'C']
```

A reporter can therefore tell "the schema does not know this field" from "the schema knows this field
and refuses this value" without reading the schema. There is no provisional namespace, and no warning
tier: unknown fields do not warn.

**Q4 — is adding a field a versioned act.** Yes, and it is now stated: a field the clauses enumerate
is added in a minor version, with the clause text, `schema/clauses.json`, the regenerated closure map,
`spec/matrix.md` and the golden fixtures moving together. The alternative — a field in the text that
the schema does not declare — is the mismatch that produced issue #1, and the closure rule exists to
make it fail loudly instead of passing quietly.

*Cost, measured and then admitted unmeasurable.* `tools/whatif_triggers.py --corpus` prices a schema
change against this repository's own reports: 32 of them, 6 accepted, all produced by one generator.
Whatever a new field costs a release outside this tree is unknown here, which is why additions wait
for the version rather than riding a patch.

---

## 3. Change the standard

- One clause per pull request, and the PR title starts with the clause ID (`ERS-2: …`).
- Text changes go in `spec/`, machine-readable changes in `schema/clauses.json`. Run
  `python3 tools/gen_matrix.py` afterwards; the matrix is generated, never hand-edited.
- A new requirement takes the next free number. A retired clause keeps its number and moves
  to `spec/retired/` with a pointer. Nothing is ever renumbered.
- Run `bash tests/run_fixture.sh`. If a change alters a verdict, either the golden fixture or
  the rule is wrong; say which in the PR.

## A path is a citation

A repository-relative path in backticks is checked by `tools/ref_lint.py`, and the check prints the
boundary of its own rule beside its count: backticked paths under `readings`, `spec`, `schema`,
`tools`, `tests`, `examples`, `scripts`, ending `.md`, `.json`, `.py`, `.sh` or `.csv`. Root-level
files, `.github/`, and any path written outside backticks are outside it, and the output says so —
a count without its scope reads as "every citation resolves", which is how a narrow check gets
mistaken for a wide one.

Four consequences follow, and the first one is the one people argue with.

**"Planned" is not an exemption.** A path that resolves to no file fails the check, and there is no
allowlist to add it to. If a companion document is not published yet, say so in prose — "the
computation, unpublished" — and do not write a path that promises it. A path is a promise a reader
can follow; prose is a statement about what does not exist yet. The two are not interchangeable, and
the check is what keeps them from becoming so.

**A backticked hex token is a commit id, by convention.** A 7-to-40 character lowercase-hex token
written alone in backticks must be an object in this clone and an ancestor of `HEAD`; a commit
reachable from no branch is the same defect as a path to no file. The linter cannot distinguish a
commit from a date, a mask or a hash fragment of the same shape, so the rule is on the writer: do not
write a bare date such as 20261210, or a bare mask such as deadbeef, that way — they read as commit
ids, and the check will say so. A full 64-character sha256 is out of scope by length, and an
id written with an ellipsis is out because the ellipsis breaks the token. `path:line` — the locator
the linter prints — is accepted and checked against the path before the colon.

**A commit cannot cite itself.** Reachability is read against the `HEAD` that exists when the gate
runs, so a measurement is pinned to a commit that already exists and this commit's own id is recorded
by the next entry — the same ordering rule as a tag that does not name its own DOI.

**The reference and its target land in the same commit.** A path in this tree pointing at a file in
an unpushed patch is not a citation, it is a plan. This is the same discipline as a claim and its
re-signature landing together: what a reader can clone is the only thing that exists.

## Style

One requirement per clause, one sentence per requirement where possible. Numbers carry
their units (operations, episodes, clusters) or they do not go in. If a clause needs a
formula, the formula belongs in `spec/annex-A.md`, not in a footnote.
