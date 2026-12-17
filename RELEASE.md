# Release process — tags, DOIs, and the 1.0 gate

**Status: draft series 0.9.** While the series is draft, the README header, `VERSION`,
`CITATION.cff` and every tag carry `draft`. Nothing in this file changes that.

## 1. Tag

```bash
git tag -a v0.9.1-draft -m "EEO-ERS 0.9.1-draft: draft for comment"
git push origin main --tags
```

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
   against `MANIFEST.json`.
4. Publish, then copy the **concept DOI** into `CITATION.cff` (`doi:`) and into the citation
   block in `README.md`, and the **version DOI** into `CHANGELOG.md`, `registry.md` and the
   GitHub release notes.

5. Record it, rather than typing the DOI into four files:

   ```bash
   python3 tools/record_deposit.py EEO-ERS-0.10.0-draft.tar.gz --record \
       --version 0.10.0-draft --doi 10.5281/zenodo.XXXXXXX --concept 10.5281/zenodo.24982254
   ```

   The archive is checked against `MANIFEST.json` first — an extra file, a missing file or a
   differing hash fails before anything is written, because step 3's claim that the archive is
   what makes the deposit checkable is false if nobody checks it. On success the script replaces
   the registry row's `not deposited` placeholder with the version DOI and the archive sha256,
   appends the same to the changelog section for that version, and regenerates `COUNTS.json`
   and `MANIFEST.json`. It does not commit: the deposit metadata is a reviewable diff, and it is
   the last ordinary commit before the tag stops moving.

   `--check-archive` alone runs only the archive comparison; `--self-test` checks the checker
   in both directions on a throwaway archive built from `HEAD`.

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

1.0 is not a schedule, it is a condition: at least one external organisation has adopted a
clause in a public release, **or** the draft has drawn a substantive public review (an issue
or a paper that engages with the clause text, not a mention). Until then:

- `VERSION` stays `0.9.x-draft`;
- the README header says `draft`;
- the registry lists adoptions and implementations only, and carries no record of correspondence;
- the clause text may be amended in place, recorded against the clause ID in
  `CHANGELOG.md`.

When the gate is met, 1.0 freezes the clause text: amendments then require a new clause
number or a documented erratum, and the 0.9 series stays available for citation.
