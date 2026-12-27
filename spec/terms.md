# ERS-0 — Terms

**Version** EEO-ERS 1.0.0 · **Status** released, 2026-12-25 · **Normative**

This section is normative. Every other clause in the standard uses these words with
exactly the meanings given here, and a report that uses them differently is not
compliant, however good its numbers are. The definitions are deliberately narrow: they
name the object a number is about, not the machinery that produced it.

## 0.1 Units of measurement

**Trial unit** — the unit that receives one binary outcome. Synonyms in the literature
include *attempt*, *rollout*, *trial*. A report MUST say which of these it means and
MUST NOT use two of them for one object.

**Scope of the endpoint** — this standard governs binary endpoints. A report whose only
outcomes are continuous — latent prediction error, effective rank, spectral statistics,
distance to a goal in representation space — is outside it: such an outcome has no trial
unit, so no conformance report can be assembled from one, and it MUST NOT claim
conformance. A report that carries both MUST name the binary endpoint its downstream
decision consumes — success at a declared budget, a verifier's acceptance — and that
endpoint is the trial unit. The scope is stated rather than left to inference because a
standard that does not say what it excludes lets every excluded report be read as
compliant.

**Operation** — an action performed by the robot inside an episode (a placement, a grasp,
an insert). Operations are trials only when the reported event is defined per operation.

**Episode** — one run of one task by one policy, from reset to termination. An episode
contains zero or more operations and yields one task-level outcome. An episode is the
canonical *cluster* for operation-level outcomes, and the canonical *trial* for
task-level outcomes. Which one it is must be stated, because the same word covers both.

**Cell** — the reporting unit of a leaderboard: a (policy, task) or (policy, object) pair,
or any declared finest cross-classification. Whether a cell is a cluster or a stratum
depends on the estimand, and the dependency runs one way only:

- **estimand = a population average over cells** (a suite mean) → the cell *is* the cluster,
  and the between-cell share is the correlation that matters;
- **estimand = that cell's own rate** → the cell *is* the stratum, and the cluster is the
  nesting inside it (episode, session, task instance); if trials inside the cell are
  independent, the cell has no cluster at all.

**A cell is not a cluster by default.** Most level errors in this area come from assuming
it is — including two in the technical report that motivates this standard (a suite-level
design effect moved onto a single cell, and a between-task share read as a per-cell one).

**Cluster** — the unit within which outcomes are assumed correlated, and which is
therefore resampled as a block. The cluster is fixed by the nesting, not by the cell:
operations in one episode cluster on the episode; rollouts in one task cluster on the
task; cells in one suite cluster on the cell only when the estimand is a suite mean.

**Stratum** — a set of clusters, or of cells, sharing a design feature (policy, setting,
embodiment, pipeline). Which of the two depends on the estimand, exactly as for **Cell**.
Strata are averaged, not pooled blindly; the averaging rule is part of the report (ERS-2).

**N** — the number of trials in the reported unit (operations or episodes, per the
declared trial unit). **J** — the number of trials per cluster (the design's nominal
cluster size; `n₀` when sizes differ, see Annex A). **k** — the number of clusters. **m**
— the number of cells or strata averaged.

## 0.2 The triple

Every rate is about an object fixed by three choices, called the **triple**:

1. **trial unit** — what counts as one observation (operation, episode, rollout);
2. **cluster unit** — what is assumed to correlate (episode, task, cell, none);
3. **estimand** — the quantity being estimated, which is one of:
   - **per-cell rate** — the success rate of one declared cell, taken as a property of
     that cell;
   - **population average** — a mean over cells, whose target is the population of cells
     the suite samples (the *cluster-average* form), or the population of trials
     (the *participant-average* form).
   
   When the two forms differ, the report MUST say which it reports. They are different
   numbers on the same data whenever cluster size is informative, and a budget built on
   one is not a budget for the other.

**Single cluster per cell** — the structural condition **one cluster per cell**, counted
off the released cluster table: every cell contains exactly one cluster, so the between-cell
variation *is* the between-cluster variation. (`triple.cell == triple.cluster_unit` is its
frequent case, not its definition: a `(policy, task)` cell whose cluster unit is `task`
has one cluster per cell while the two strings differ, and that is exactly the shape in
which a between-task share gets read as a per-cell one.) In that case a report MUST set `single_cluster_per_cell: true`, MUST declare a
population-average estimand, and MUST NOT present the between-cell share as a per-cell
design effect. The two numbers answer
different questions — "how much do tasks differ from each other" versus "how much does a
task's own outcome vary with its episodes" — and a suite whose cells are its clusters has
no within-cell correlation to report. This condition is checked mechanically (ERS-1), not
merely defined here.

**Clock (τ)** — the definition of the event: the time threshold at which an operation
counts as completed, or the terminal condition for a task-level outcome. A rate without
a clock is not a rate about anything in particular, because the same release at τ = 30 s
and τ = 120 s gives different rates, different correlations and different design effects.

**Booking** — how non-outcomes are counted. **Censoring** removes an operation from the
denominator at the moment the clock expires; **ghosting** keeps it in the denominator as
a failure. The two produce different rates from the same log, so the rule MUST be printed,
not inferred from the code.

## 0.3 Compliance states

Each clause is checked one of three ways, and the state is part of the clause, not a
property of the validator's mood:

**verified** — a third party can recompute the claim from the released artifacts, or
check it mechanically against them (clauses ERS-2, ERS-4, ERS-8, ERS-9). A verified
clause is *pass* or *fail*; there is no middle state, and "we believe it is right" is a
fail.

**attested** — the claim cannot be recovered from the data — a pre-registration cannot be
reverse-engineered from a results table, and a seed cannot prove it was fixed before the
run. The claim is carried by a signed statement from a named maintainer with a dated
evidence link (clauses ERS-3, ERS-5, ERS-6, ERS-7). An attested clause is *attested*,
*missing* or *contradicted*; a validator checks the presence and shape of the attestation,
and the reader checks the evidence.

**declared** — the claim is a declaration whose content a machine can only test for
completeness (clauses ERS-1, ERS-10). A declared clause is *complete* or *incomplete*.

A report that mixes these up — treating a declaration as a verification, or an
attestation as a computation — is not compliant, because the reader can no longer tell
what was checked by whom. That distinction is the reason the standard has a schema at
all.

**What ACCEPTED means.** A report is ACCEPTED when every MUST that applies at its declared
rung is satisfied *in the state its clause declares*: a verified clause is satisfied by
recomputation, an attested clause by a complete, dated, signed statement whose evidence
link resolves, a declared clause by a complete declaration. An attested clause that lacks
its attestation is *missing*; it is never treated as a pass, and an attestation is never
counted as a recomputation. The validator reports the three states separately, so a reader
can see how much of the verdict rests on recomputation and how much on a signature.

## 0.4 Rungs

**Rung** — how much a release's artifacts allow an analyst to compute, independent of
how good the benchmark is. The four rungs are defined in `spec/rungs.md`:

- **A** — exact: per-trial outcomes, cluster identifiers and the timestamps that fix the
  clock;
- **A-** — aggregate-exact: per-cluster counts only;
- **B** — retrospective: a per-cell rate with its cluster-robust standard error and the
  cluster count;
- **C** — certified floor: the cluster count `k` and the trial count `N`, which is the
  interval `[k, N]` the floor is.

A rung is a statement about artifacts, never about quality: a C-level release is not a
worse benchmark than an A-level one, it is a less auditable one. **Certified floor** —
the number of independent observations `k` clusters can stand behind, `k` itself, with
`n_eff` unidentified above it.

## 0.5 Estimators named by this standard

**ICC(1)** — the one-way intraclass correlation for a binary outcome with a single
clustering factor: `ρ = (MSB − MSW)/(MSB + (n₀ − 1)MSW)`, with `MSB`, `MSW` and `n₀`
defined in Annex A. This is the estimator ERS-2 refers to unless the report names
another one and states its formula.

**Design effect (deff)** — `deff = 1 + (J − 1)ρ`, the factor by which the variance of a
rate exceeds the independent-trials variance under the declared clustering.

**Effective sample size (n_eff)** — `n_eff = N/deff`. `N` is already the trial count, so
`n_eff` is never `J/deff`, and it is never `k` unless `ρ = 1`.

**Certified floor** — `k`, and the interval `[k, N]` that `n_eff` is known to lie in when
`ρ` is unknown. `k` is the bottom of that interval.

**Envelope** — the upper bound on `ρ` used for design (`ρ_hi`), as distinct from the point
estimate used for reporting. A design built on a floor cannot fail and therefore cannot
be checked; a design built on an envelope can.

## 0.6 Words this standard avoids

- **"effective N"** without a unit — always write `n_eff` with its trial unit.
- **"trials per cell"** for an operation count — say operations, and say clusters.
- **"n_eff ≤ k"** — the inequality is the other way; see §0.5 and `spec/rungs.md`.
- **"significant"** without the null calibration of ERS-6.

## 0.7 Schema closure and extension

**Closed object** — an object that enumerates its fields. Its schema sets
`additionalProperties: false`, and a report MUST NOT carry a key there that the schema does
not name. The failure is `R-SCHEMA`, and it names the path (`triple`, `judges/0/confusion`,
`cells/3`): an unknown key is not a warning and not a note.

**Namespace** — an object whose contents are named by the artifact it points at rather than
by this standard, and which therefore stays open. There are three: `annotation`, whose keys
are named by the annotation protocol the report prints (ERS-7); `attestations[]`, where each
entry is a signed statement in the signer's own format (ERS-3); and `clusters[]`, one row of
the released per-cluster table, whose extra keys are columns of that table (ERS-4). Being a
namespace is a property of those three objects and of nothing else; an object is not opened
because its fields seemed likely to grow.

**The rule, and why it is a rule.** Closure follows from what an object *is*, not from the
attention it received when the schema was written. Before 0.11 the schema closed seventeen
objects and left eighteen open with no criterion between them: `cells[]` was closed while
`correlation` was open, `judges[]` closed while `type1[]` was open, the root closed while its
own `report` child was open. A reporter reading it could not tell which keys were declarable,
and the answer was "whichever I happened to think of". The map is now generated —
`schema/closure.json` from `tools/gen_closure.py` — and the generator refuses to produce a map
in which an object that enumerates fields is open. A new object therefore arrives closed, or
it arrives with its name on the namespace list and a reason there.

**What counts as an object.** The map is only as good as its census, so the census is a rule
too: a **data object** is a schema node that declares `properties`, is reachable in instance
space, and is not inside an `if`/`then`/`else` branch. Anything else that declares `properties`
is a **non-data node** and is listed and counted apart — today two, `planner`'s `allOf[0].if.not`
and `planner`'s `allOf[0].then`, each of which constrains an object declared elsewhere. The
distinction is not bookkeeping. Counting the two together is how a census of thirty-five objects
and a census of thirty-seven both look right, and the difference of two is exactly the sort of
number a reader has no way to audit. As of this version the map reads thirty-five data objects,
thirty-two closed and three open, and two non-data nodes. Every open node carries its reason, so
five is not a number someone counted but a consequence of the policy read off the tree.

**The trap the non-data list exposes.** `additionalProperties: false` on a parent does not see a
property declared in that parent's `then` branch. A schema can therefore declare a field in a
place where the closed parent forbids it, and nothing fails: not the validator, which reads the
instance, and not a reviewer, who reads the parent. Two rules follow. A conditional branch may
restate constraints on fields the parent declares and MUST NOT introduce one; a field is declared
on the object, and the condition narrows it. And the non-data list is what makes the shape
visible, which is why it is part of the generated map rather than a footnote about the generator.

**Extension.** There is no provisional namespace, no `x-` field by which a report may carry
what this version does not name, and no `extensions` object. A field the standard does not
declare is a field a third party cannot check, and a key that any report may add is a key no
report is accountable for. A field is added by a **minor** release (§0.8), declared in the
schema with its `x-ers-clause`, and named in that clause's field list in the same change —
the clause and the schema move together or the change does not land. Until then a proposed
field waits in the issue tracker; proposing one is not a way of having it.

**Coverage is checked, both ways round.** Every field a clause lists in `schema/clauses.json`
must be declared by the schema, and every field the schema declares must belong to a clause
(`tools/acceptance_delta.py`, checks 1 and 2). The first direction exists because closure found
the case it is for: ERS-1 has required `triple.attribution` since 0.9, the validator reads it,
and the schema never declared it — while `triple` was open that key was accepted by accident,
and closing it would have made a field the clause requires impossible to declare, which is the
failure this standard spent 0.10.1 repairing. The second direction is its mirror: a declared
field no clause owns is a field no clause checks, and it is what a namespace is for saying out
loud. It is scoped to objects whose clause enumerates fields — an object whose clause names the
object and not its fields is owned at object level — and it is adopted on a tree that already
had orphans, which `schema/orphans-accepted.json` records as debt; the gate fails on a **new**
orphan, so the list can only shrink.

**Acceptance parameters have one home.** Every number that decides whether a report passes —
each tolerance, each epsilon, each threshold — is in `schema/params.json`, and the validator reads
them from there and contains none of them. The rule is not tidiness. A tolerance that lives only
in code is a rule a conforming report cannot read, and a paragraph explaining it will explain it
from memory: defect D5 is exactly that, `R-11.7c`'s `0.002` appearing in no clause while the
release rationale described its effect wrongly. So the table carries each parameter with its
clause and rule, and `printed: true` obliges the clause text to contain the value — checked by
`acceptance_delta.py`, not left to review. A parameter that is deliberately not printed carries
its reason in the table instead. A check that adds a tolerance without a table row cannot pass,
because the source is scanned for numeric literals where a tolerance would go.

**Debt is capped, not waved away.** The reverse coverage check was adopted on a tree that already
had fields no clause enumerates. They are recorded one exact path at a time in
`schema/orphans-accepted.json`, with a reason each, and the gate has three teeth: a path that is
not in the list fails, a listed path that is no longer an orphan fails, and the list cannot grow
without an explicit flag that no workflow passes. Nineteen at this version, printed in
`spec/closure-impact.md` and in the change log. The point of the ratchet is that the debt's
trajectory is public. Zero was never the condition — a version that demanded a perfect world
would never ship, and one that demanded nothing would never notice.

**Identity is the pointer.** An object is named by its JSON Pointer into the schema document,
and its human name is an annotation. `scripts[]` is heterogeneous — an item is a string or a
`{path, sha256}` object — so "the object branch of `scripts[]`" has two readings as a sentence
and one as a pointer: `/properties/artifacts/properties/headline_recompute/properties/scripts/
items/oneOf/1`. A sentence can be argued with; a pointer either resolves or it does not.

## 0.8 The acceptance set, and what a version number promises

**Acceptance set** — the set of conformance reports that the validator accepts at a given
version of this standard: every report whose verdict is `ACCEPTED` under that version's
schema and checks.

The set is the object a version number is about. Numbers are not: a version can move every
figure a report prints and leave the acceptance set alone (a rule that changes what a number
must *equal* changes the report, and the report either recomputes or it does not) — and a
version can leave every number untouched while forbidding a key that was legal the day
before. Both happen, and they are not the same kind of event, so the version number
distinguishes them by this test and no other:

- **Patch** — the acceptance set does not change. The obligation is a **structural** one,
  because that is the only one that can be discharged: the verification surface — the schema
  with its annotations stripped (`description`, `title`, `examples`, `$comment`, `default`, and
  `x-` keys) and the rule code of the validator — MUST be identical to the version it patches.
  Identical surface, identical acceptance set, by construction. A replay is carried as well, but
  as **evidence**, not as the proof: a corpus is finite, and a finite corpus can only show that
  the difference is empty on the corpus. This version's own defect D4 is the demonstration — one
  class of acceptance change sat inside the corpus for two releases and the thirtieth fixture
  could not have caught it, because it already failed for another reason.
  A change that touches the verification surface and wants to be called a patch is a minor
  version. Equivalence arguments are not accepted in their place: in general they are
  undecidable, and a promise that cannot be decided is not a promise.
- **Minor** — the acceptance set changes. The obligation is a **row per hunk**: every difference
  in the verification surface maps to one line of the impact list, naming the object or field by
  JSON Pointer, with a witness — a report the old version accepts and the new one rejects, at the
  path the row names. The closure delta is the special case of this, not the whole of it: closing
  fifteen objects produces fifteen hunks of one kind, and tightening a field's value shape
  produces a sixteenth of another, which no closure map can see. The list is generated from the
  schema pair (`tools/acceptance_delta.py --write-doc`), so a minor version whose list is shorter
  than its delta cannot be written by hand into looking complete. The impact list MUST also
  report objects **added** and **removed**, and objects reopened: "no object was reopened" does
  not cover "an object appeared".
- **Major** — reserved for 1.0 and for retirement of a clause; not used in the draft series,
  whose exit is 1.0.0. The number is the test: patch against minor is measured, major is declared,
  and a major release reports its measured delta instead of deriving its class from it.

**Every release states its class** in `CHANGELOG.md`, on the line that names its clauses. A
version that changes the acceptance set and calls itself a patch is a mis-declaration, and
the mis-declaration is the defect, not the change.

**Classified after the fact.** 0.10.2 changed the acceptance set — ERS-13's bounds moved from
the operation count to the effective size, and a report that printed `0.0124` for a 0/240 cell
went from accepted to rejected — so by this section it is a minor version, not a patch. Its
tag is immutable and its number stands; the classification is recorded in this version's change
log, in one line, and the tag keeps the name it was given. Writing the rule down is what makes
that line possible: a series that classifies by precedent has to keep the precedent in its
head, which is how `0.10.2` came to be called an erratum for a day.

**The checks.** `tools/acceptance_delta.py --all` measures the delta against a named base
revision: field coverage in both directions, prose against the field table, the acceptance
parameter table against the clause text and against the validator's source, the orphan ratchet in
both directions, the closure policy and its census, the closure delta with additions and
removals, the structural delta of the verification surface with a declared witness for every
field hunk, the probes, the field witnesses — values the base accepts and this version rejects —
and the corpus replay.

**Where a validator change is explained rather than replayed.** A release may touch
`tools/validate.py` and still be neutral, but not by assertion. The parameter check compares the
numeric constants of the base validator with this one: every number that left the code must be a
row of the table, and every number that appeared must have come from somewhere. A tolerance whose
value moved is not an explanation and fails there, which is where a silent acceptance change would
otherwise hide — the structural delta of the schema cannot see the code. `--history A B` compares the closure maps at
two revisions, so "closure did not move between 0.10.0 and 0.10.2" is a product rather than a
sentence. `spec/closure-impact.md` is that tool's output, so the published list and the measured
delta are the same object.

**What the replay is worth, stated once.** A replay of *n* cases shows the difference is empty on
*n* cases. It is the right check for collateral damage and the wrong one for equality, and the
distinction is not pedantic here: the sentence this section replaced — "the corpus and the probes
together must show an empty difference" — described a measurement as a proof, which is the same
misreading of a check that ERS-2 spends a paragraph forbidding. The proof is the structural one;
the replay is what makes the proof believable.

## 0.9 Status: eligibility is derived, election is signed

`draft` answers two questions, and a page that answers them with one word cannot be checked.
**Eligibility** is whether this series has met the criterion in *Versioning of this document*;
**election** is whether anyone has declared 1.0. This section fixes how both are recorded, and it
does not restate the criterion: where the two differ, the criterion governs and this section is
wrong.

**The two branches, labelled.** The criterion has two branches. The record labels them so that a
claim can be cited and, if it is disputed, argued with by name.

- **§0.9(a), an adoption.** An organisation that is not the publisher of this standard releases a
  conformance report at a declared rung, reporting a non-empty subset of the clauses, with evidence
  a reader can open, and the release enters `registry.md`. Externality belongs to the publisher and
  not to the host: a third party's report hosted in this organisation's archive is still external,
  and this organisation's own releases are self-releases wherever they are hosted — including the
  first releases to carry the clauses.
- **§0.9(b), a review.** A review is a public, linked argument about a clause, a rule, a
  measurement or a claim in this repository, written by someone who is not an editor, that has been
  **dispositioned**: the answer is either an accepted defect, carried into a release with a probe
  and a witness, or an argued refusal that names the argument and says why it does not carry. A
  reply that only acknowledges — thanks, a plan, a promise to look — is not a disposition, and a
  review that received one is not yet a review for this purpose. The disposition's date is the day
  its evidence shipped — the deposit date of the release that carries the fix, or the date the
  refusal was recorded — and not the day someone agreed in a comment. The branch is met on the
  earliest qualifying disposition: one review suffices, and a later one does not postpone the date
  on which the criterion was satisfied.

**Claims, and what makes one admissible.** `status.json` holds the claims. Each claim MUST carry a
public link, an ISO date, a named author, a relation, and the evidence the relation implies; a
claim missing any of these is refused by the generator rather than rendered. A claim marked
`external` MUST carry the account-level fact that makes externality checkable — for a review,
GitHub's `author_association` of `NONE`, with the date and the endpoint it was read from — because
an editor's assertion that someone else is an outsider is not a statement about the outsider. The
fact is necessary and not sufficient: `NONE` records the absence of a commit, pull-request,
collaborator or membership link at the time of reading, and it can change if that account later
contributes. Externality is the stack — `NONE`, an author who is not an editor, and no membership
of the publishing organisation — and the claim records the first of the three mechanically. A review
MUST carry `disposition` as {type, on, evidence}; without it the review is not a claim and does not
appear. A claim whose author is listed
in `editors` MUST be marked `self`, and a `self` claim stays on the page, marked, and is excluded
from the count, so that a reader can see what was discounted rather than have to trust that nothing
was.

**Derivation.** `tools/gen_status.py` validates the claims and renders `STATUS.md` from them; CI
regenerates the page and fails when the committed page disagrees with the committed claims. No
status is typed, and the rendered line has two forms, because "draft" is not one state:

```
eligible via B on 2026-12-22; elect draft until <the condition the election names>
not eligible; draft, by ineligibility
```

The second form is not the first with a missing date. An ineligible series is draft because the
criterion is unmet; an eligible series that stays draft is draft because someone signed an election
that says so. A reader deciding whether to wait or to argue needs that difference, and a page that
prints one word for both withholds it.

**Election.** 1.0 is declared by a sentence that names an author — a person or the organisation
speaking for it — a date and the version it governs. The scope of that sentence is the **series** it
names, major.minor, and not the byte version: an election decides a status transition (0.11 → 1.0),
and the patches inside the transition's series are still the release the signature made possible, so
they do not re-sign it and they are recorded in `CHANGELOG.md` rather than in a second election. A
signature naming another series — the previous one or the next one — is refused by the generator, and
`STATUS.md` prints the scope beside the signature so that a reader is not asked to infer it. A declaration requires eligibility; eligibility
does not require a declaration. An eligible series that remains draft MUST state the condition it
waits for — a deliverable, named as the claim that will record it, or a date — in the election's own
sentence, published next to the status, and the generator refuses a signed sentence whose waiting
condition has since appeared on the record: that signature is stale, and staleness is a failure
rather than a footnote.

The re-signing is event-triggered: when the condition is met, or at the review date, whichever comes
first. A condition that has been met cannot be reused as a reason to stay draft — 1.0 is the default
at that point, and staying draft needs a new reason, because otherwise the threshold rises one
signature at a time and eligibility stops meaning anything. A date there is a commitment to look, not
a threshold the standard moves. An election of 1.0 without eligibility is refused, because it would
be a claim with no basis.

**What a claim is worth.** A claim carries a link, a date, a named author and an evidence field,
and this standard verifies none of them beyond their shape — the declared/attested boundary that
governs every attestation in ERS-3, ERS-5, ERS-6 and ERS-7. A link that rots is not caught by
`gen_status.py`; the reader who follows it is the check. The status page is therefore a derived
reading of claims someone signed, not a certificate that they were true.
