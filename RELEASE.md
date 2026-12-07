# Release process — tags, DOIs, and the 1.0 gate

**Status: draft series 0.9.** While the series is draft, the README header, `VERSION`,
`CITATION.cff` and every tag carry `draft`. Nothing in this file changes that.

## 1. Tag

```bash
git tag -a v0.9.0-draft -m "EEO-ERS 0.9.0-draft: first public draft for comment"
git push origin main --tags
```

Tags are immutable. A correction gets a new tag (`v0.9.1-draft`), never a moved one, for
the same reason clause numbers are permanent: a report cites the version it followed, and
that citation must resolve to what it followed.

## 2. DOI, per tag

Zenodo's GitHub integration mints one DOI per release, plus a concept DOI that resolves to
the latest. Enable the repository in the Zenodo dashboard once, then each tag creates a
deposit automatically. Two things must be true before the first mint:

- the tag message states `draft`;
- `CITATION.cff` version and date match the tag.

After the first mint, replace the placeholder identifier block in `CITATION.cff` and the
"Until a DOI is minted" paragraph in `README.md` with the concept DOI, and leave the
per-version DOI in the tag's release notes.

## 3. Registry

Every adopted release gets a row in `registry.md` **with the version it cites**. A row
without a version is not an adoption, because the standard changes and the row would
otherwise silently follow it.

## 4. The 1.0 gate

1.0 is not a schedule, it is a condition: at least one external organisation has adopted a
clause in a public release, **or** the draft has drawn a substantive public review (an issue
or a paper that engages with the clause text, not a mention). Until then:

- `VERSION` stays `0.9.x-draft`;
- the README header says `draft`;
- the registry says `pending` for every invitation without an answer;
- the clause text may be amended in place, recorded against the clause ID in
  `CHANGELOG.md`.

When the gate is met, 1.0 freezes the clause text: amendments then require a new clause
number or a documented erratum, and the 0.9 series stays available for citation.
