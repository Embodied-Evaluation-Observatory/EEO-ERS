# Release process — tags, DOIs, and the 1.0 gate

**Status: released, 1.0.1.** While the series was draft, the README header, `VERSION`,
`CITATION.cff` and every tag carried `draft`. The marker left all four together at 1.0.0, which is
the one version where it can: §0.9 makes the transition a fact about claims on the record, so the
label followed the claims rather than the other way round.

## 0. Before the tag: the acceptance gate

**Before the tag, the section becomes a version.** Rename `## Unreleased — …` to
`## <version>, <date> — <the same title>`, and move it to its date position in the file. A tag cut
while the newest heading is `Unreleased` deposits a correction that no version owns: the 1.0.1
archive happened to one such section, and it sat between 0.10.2 and 0.10.1 for two releases before
this rule existed. The gate below fails on the count, so the rename is not a thing to remember.

A tag cannot be moved, so every check that would have caught a defect afterwards runs
before it. All of these must pass on the commit being tagged, and the output of the third
is what the release notes quote:

```bash
bash tests/run_fixture.sh              # corpus: verdicts, clauses, rule IDs
python3 tools/ref_lint.py              # IDs resolve; quotations attributed to a clause are verbatim
python3 tools/gen_closure.py --check   # the closure map matches the schema, the policy and its census
python3 tools/acceptance_delta.py --all --write-doc spec/closure-impact.md
                                       # only when this version changes the acceptance set. The doc
                                       # is one release's closure list, and the README and the 0.11.0
                                       # entry cite it for that release: rewriting it at a new base
                                       # replaces fifteen rows with "0 rows" and makes those citations
                                       # point at a table that no longer exists. A patch runs the next
                                       # line and leaves the doc alone.
python3 tools/acceptance_delta.py --all --base-rev v1.0.0   # the tag this release follows
                                       # and again from the tag it follows: a major or a patch that
                                       # claims to change nothing must print 0 closure hunks and 0
                                       # field hunks against it, not merely a delta that looks
                                       # small next to an older base
                                       # coverage both ways, prose against the field table,
                                       # acceptance parameters against clause text and against the
                                       # validator's constants, the orphan ratchet, closure policy
                                       # and delta with added/removed, structural delta of the
                                       # verification surface, probes, field witnesses, replay
python3 tools/meta_check.py          # VERSION, .zenodo.json, CITATION.cff and the README status line
                                     # describe this version, its tag, and no DOI registry.md lacks
python3 tools/gen_matrix.py && python3 tools/gen_counts.py
python3 tools/gen_manifest.py --check  # hashes the index; refuses a tree that differs from it
git diff --exit-code                   # a generated file that changed is a file to commit
test "$(grep -c '^## Unreleased' CHANGELOG.md)" -eq 0   # release mode: no Unreleased heading
                                       # survives the tag. It is renamed to `## <version>, <date>`
                                       # and moved into date order first — the step is above, because
                                       # a guard without the action it guards is the failure it
                                       # detects. Between releases the count is 1, and that is the
                                       # point: a correction to a deposited version has to live
                                       # somewhere, and it lives in the next version's entry.
test "$(grep -c 'uses: actions/checkout' .github/workflows/validate.yml)" \
  -eq "$(grep -c 'fetch-depth: 0' .github/workflows/validate.yml)"
                                       # sha-lint reads history, and actions/checkout defaults to
                                       # depth 1: a shallow clone makes that branch print `skipped`
                                       # and check nothing. The gate binds the setting to each
                                       # checkout step by count: a second checkout without the
                                       # setting, or the string left in a comment, leaves the two
                                       # counts unequal and fails here. The step this guards is
                                       # `with: fetch-depth: 0` on every `actions/checkout` in that
                                       # file — the action sits beside the gate, like the rename above.
bash tests/run_status.sh               # the status page is derived, and its refusals still fire
                                       # (it pins --today: the runner is UTC and a signature carries
                                       # the signer's date, so an unpinned check is red for eight
                                       # hours after any evening signature east of Greenwich)
gh api repos/Embodied-Evaluation-Observatory/EEO-ERS/issues/1 --jq .author_association
                                       # re-read every external claim's account fact at tag time:
                                       # author_association is computed on read and changes if an
                                       # outside reviewer later contributes; the claim records the
                                       # date and endpoint it was read from, and this re-reads it
gh run list --limit 1                  # the run on the commit being tagged must be green
```

One item is about the release page rather than about this tree, and only half of it is mechanical:
**the release page must give a code URL and a data URL that resolve.** The mechanical half: `curl -sIL`
on each returns 200, and the code URL's archive hash equals the deposit row's sha256 — the comparison
`record_deposit.py --tag-archive` already makes. The other half cannot be automated: a URL resolves
for a reader who is logged in and is dead for everyone else, so open both in a private window before
the tag, and put the archive's own link beside them. A release that says it ships bug fixes or
revised settings and gives a reader nowhere to fetch them is not a release that can be read, only
believed — the September 2026 VLA benchmark audit (arXiv:2609.37771) announces exactly that and
carries no repository address.

The workflow is part of the gate, and it is the one check that can only be read remotely. It has
been green for most of this series; its earlier reds sit on the `0.10.0-draft` and `0.10.1-draft`
deposit commits and on two commits whose titles are metadata edits, whose logs no longer return a
failed step. From the 0.11.0 acceptance set it went red on every push for a reason its own
log states — `cannot read schema at v0.10.2-draft` — because `acceptance_delta.py` measures
against the previous release tag while `checkout@v4` clones a single commit and no tags, so that
step dies before any other runs. Seven pushes. `fetch-depth: 0` fixes the clone; running
`gh run list` before a tag fixes the habit. Both halves matter — a check that cannot finish is not
a check, and a badge nobody reads is not one either.

The clean tree is not a formality. `spec/closure-impact.md`, `spec/matrix.md`, the counts
and `MANIFEST.json` are all generated, so a clean tree after regeneration is the evidence
that the published list and the measured delta are the same object — ERS-0 §0.8 asks for
exactly that, and a hand-written impact list is what the generator replaces.

**MANIFEST between cuts.** A reading-level correction in the `## Unreleased` entry is still a
working-tree change: regenerate `MANIFEST.json` so its hashes match the current tree
(`gen_manifest.py --write`, then `--check`), but leave `version` and `status` at the last released
version. Both fields are read off `VERSION`; they move only at the cut, when `VERSION` bumps and the
manifest is regenerated with the new version. The previous deposited archive is immutable: it keeps
the manifest it was deposited with, and the main-tree manifest describing the pre-cut tree is not a
claim that the deposited bytes changed. A tree that holds the next release's reading corrections
while its `version` still names the prior release is the normal between-releases state, not a
modified release.

The gate is also the check the release class leans on. A **patch** needs a verification surface
identical to the version it patches — the schema with annotations stripped, byte for byte, and
an unchanged `tools/validate.py`; the corpus replay is carried as evidence and is not what makes
the claim. A **minor** version needs every hunk of that surface mapped to a row of
`spec/closure-impact.md` with a witness, and `acceptance_delta.py` fails on an unwitnessed hunk,
which is how the sixteenth row of this release (a field's value shape, invisible to any closure
map) got written down instead of argued.

Two of those checks are ratchets rather than gates, and they fail in the direction a gate usually
does not: a tolerance that appears in `tools/validate.py` without a row in `schema/params.json`
fails, and so does an orphan ledger entry that has been fixed but not removed. Both are printed
with the version — the debt count is in `spec/closure-impact.md` — because a number that only goes
down is worth watching, and a number nobody prints is not.

`acceptance_delta.py` measures against `--base-rev` (default `v1.0.0`, the release before this
one; it was `v0.10.2-draft` until the 1.0.0 deposit moved it). Bump that
default, and the `.zenodo.json` / `CITATION.cff` DOI fields, only after the tag exists and
the deposit is recorded.

## 1. Tag

The `## Unreleased` section was renamed into a version at the start of §0; this section assumes the
newest heading is a version, and the gate there is what enforces the order.

```bash
git tag -a v0.9.1-draft -m "EEO-ERS 0.9.1-draft: draft for comment"
git push origin main --tags
```

The tag has to stand on `main` before it is pushed. `git rev-parse HEAD origin/main` prints the
same hash twice on the commit being tagged; `--verify` takes a single revision, which is why it
cannot be the check. A tag whose parent is not on `origin/main` is not a release, because a clone
of `main` cannot reach it. The deposit row is written after the DOI exists, so each release
leaves one bookkeeping commit behind — it must be pushed before the next tag is cut, which is the
only place the gap can be inherited.

Tags are immutable from the first push. A correction gets a new tag (`v0.9.1-draft`), never
a moved one, for the same reason clause numbers are permanent: a report cites the version it
followed, and that citation must resolve to what it followed.

One exception is recorded here rather than hidden in the reflog: `v0.9.0-draft` was created
locally at `d3cf84d`, then re-pointed once to the tip that carries the review-round amendments
while the repository had never been pushed anywhere. Nothing had cited it, so nothing could
resolve to the wrong content. From the first push onward the rule above applies without
exception.

A second exception is recorded for the same reason. `v0.9.1-draft` was pushed at `2ea8e14`
with `.zenodo.json` alone, before the version bump reached `VERSION`, `CITATION.cff`, the
spec headers, the schema, the README and the fixture `ers_version`; the tag's own contents
therefore called themselves 0.9.0. No release was created and no DOI was minted, so nothing
could cite it. The tag was re-pointed to the commit carrying the bump, and from the first
deposit onward the rule applies without exception. The erroneous commit stays in `main`'s
history rather than being rewritten out of it: a tag that had to be moved is worth being
able to see.

A third exception, same test and a different cause. `v1.0.1` was first tagged on a commit whose
`.zenodo.json` still ended its description at 1.0.0 and whose `notes` said "Released 1.0.0", with
`CITATION.cff` dated `2026-12-25` — three prose fields `meta_check` does not read, and the three the
Zenodo deposit copies verbatim. No deposit had been made, no release page published, and nothing
cited it, so the tag was re-pointed once, to the commit that names 1.0.1 in all three. This is the
case the exception exists for: a tag may move while it is still unreachable by any citation, and it
may not move after a DOI or a release page exists.

## 2. DOI, per tag

DOIs are minted **by hand**. Zenodo's GitHub integration has never produced a deposit for
this organisation: no repository under it carries a webhook, and the two `EEO-Archive`
records that exist were uploaded file by file, which the integration cannot do — it uploads
one archive. `EEO-ERS` 0.9.1-draft was deposited manually on 2026-12-09 for that reason.
`.zenodo.json` stays in the tree as the record of the intended metadata; it does not drive
deposits, and any deposit that is made by hand must be filled in to match it.

Once per tag:

1. `New upload`, resource type `Publication / Technical note`. One concept per standard.
   Later versions use `New version` on that concept; a second `New upload` creates a second
   concept and splits the citation, which is what happened to `EEO-Archive` in 2026-11.
2. Creators: `Embodied Evaluation Observatory`, type `Organisation`. Licence `CC BY 4.0`.
   Version and publication date as the tag states them. Related identifier `IsIdenticalTo`
   → the release tag URL, scheme `URL`, type `Software`.
3. Upload the archive GitHub serves for the tag
   (`https://codeload.github.com/.../tar.gz/refs/tags/<tag>`), and put its sha256 in the
   description. Do not re-pack the tree: the archive is what makes the deposit checkable
   against `MANIFEST.json`. When a rebuild is deposited instead, say so and give both hashes,
   labelled, each with its own file and size — two labelled numbers are checkable, one that
   matches neither is a false claim. `0.11.0-draft` is the recorded case: the deposited file is
   a content-identical rebuild, and its registry row carries both.
4. Publish, then copy the **concept DOI** into `CITATION.cff` (`doi:`) and into the citation
   block in `README.md`, and the **version DOI** into the GitHub release notes. The other two
   places that carry the version DOI are written by step 5, not typed.

5. Record it, rather than typing the DOI into four files:

   ```bash
   python3 tools/record_deposit.py EEO-ERS-0.10.0-draft.tar.gz --record \
       --version 0.10.0-draft --doi 10.5281/zenodo.XXXXXXX --concept 10.5281/zenodo.24982254 \
       --tag-archive EEO-ERS-0.10.0-draft-codeload.tar.gz
   ```

   The archive is checked against `MANIFEST.json` first — an extra file, a missing file or a
   differing hash fails before anything is written, because step 3's claim that the archive is
   what makes the deposit checkable is false if nobody checks it. On success the script writes
   what it can observe: `deposit archive`, the size, and the sha256 of the bytes it hashed, plus
   the version DOI, into the registry row, and appends the DOI to the changelog section for that
   version, regenerating `COUNTS.json` and `MANIFEST.json`. It does not commit: the metadata is a
   reviewable diff written after the tag exists, which makes it the commit §1 says must be pushed
   before the next tag.

   `--tag-archive` turns the other relation into a measurement instead of a label:
   `byte-identical` when the two sha256 agree, `content-identical — N files, same per-file
   sha256` when the manifest check passes on both, and no note at all when it does not — an
   unverifiable relation is not written. `--check-archive` alone runs only the archive
   comparison; `--self-test` checks the checker in both directions on a throwaway archive built
   from `HEAD`. `--check-archive` is a deposit-time check, not a standing one: it compares the
   archive with the tree that wrote it, so any later correction to a reading makes it fail by
   design — the 1.0.1 archive now differs from `main` in two readings for exactly that reason.
   Nothing in `.github/workflows/validate.yml` runs it, and nothing should: pinning it to
   `git show <tag>:MANIFEST.json` would compare two immutable things — a deposited archive and the
   manifest it shipped — and pass forever while testing nothing. What it tests is an act: that the
   deposit trusted nothing it could not check. That is a claim about a moment, not a property of a
   tree, and a permanent check cannot carry it.

Two consequences of how this failed are now rules. The repository carries the concept DOI
because it is the only identifier that stays correct across versions. And a tag can never
contain its own version DOI, because the DOI is minted after the tag exists.

## 3. Binding the standard to the paper

`CITATION.cff` (CFF 1.2) has no related-identifier field, so the two-way binding is recorded
where it can actually be machine-read: in the Zenodo deposition metadata, at mint time.

- **Standard → paper:** related identifier `isDerivedFrom`, pointing at the paper's DOI
  (arXiv DOI after posting, `10.48550/arXiv.XXXX.XXXXX`) — `isDerivedFrom`, not
  `isSupplementTo`: the standard governs and the paper is its informative rationale, so the
  DataCite relation must not state the reverse of the normative hierarchy. Until the paper
  has a DOI, the entry stays out rather than pointing at a placeholder that resolves to
  nothing.
- **Paper → standard:** the paper's Zenodo/arXiv metadata carries `isSupplementedBy` with
  the **concept DOI** of this standard, so a reader of the paper always lands on the
  current version, not on the version the paper happened to cite.
- **In-repo:** `CITATION.cff` carries the concept DOI — a tag cannot contain a DOI minted
  after it exists — and the `references` entry for the report; the version DOI of each
  deposit is recorded in `CHANGELOG.md`, `registry.md` and the release notes.

The rule that follows from this: never publish a tag whose `CITATION.cff` names a DOI that
does not yet resolve. A draft tag may say "DOI to be minted"; a 1.0 tag may not.

The chicken-and-egg has a standard answer, and it is not "publish, then fix": Zenodo can
**reserve** a DOI on an unpublished deposition. The order is: create the deposition draft,
reserve the DOI, write it into `CITATION.cff`, upload, publish. Either the tag is cut after
upload and before publication, or immediately after publication — either way no tag ever
names a DOI that does not resolve.

The inverse of `isDerivedFrom` is `IsSourceOf` (DataCite), not `IsSupplementedBy`: if the
paper's record ever names this standard, that is the relation to use, and the pair must not
claim supplementation in either direction.

What `CITATION.cff` can and cannot say: CFF 1.2 has no typed-relation field, so
`isDerivedFrom`/`isSupplementedBy` are DataCite relations and belong in Zenodo metadata. The
CFF carries this work's own identifiers and states the relation to the paper as prose in
`references[].notes`; putting the paper's DOI in `identifiers` would claim it as an
identifier of this work, which is false.

## 4. Registry

Every adopted release gets a row in `registry.md` **with the version it cites**. A row
without a version is not an adoption, because the standard changes and the row would
otherwise silently follow it.

## 5. The 1.0 gate

1.0 was not a schedule, it was a condition: at least one external organisation had adopted a
clause in a public release, **or** the draft had drawn a substantive public review (an issue
or a paper that engages with the clause text, not a mention). §0.9 derives that condition from
`status.json` now instead of restating it here; it was met on 2026-12-22 on branch B, and the
election was signed on 2026-12-25. While it was unmet:

- `VERSION` stayed inside the 0.x draft series;
- the README header said `draft`;
- the registry listed adoptions and implementations only, and carried no record of correspondence;
- the clause text could be amended in place, recorded against the clause ID in `CHANGELOG.md`.

Meeting the gate froze the clause text: amendments now require a new clause number or a
documented erratum, and the 0.x series stays available for citation.
