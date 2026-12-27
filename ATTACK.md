# Attack this standard

ERS is a reporting standard: thirteen clauses, four rungs, a validator, a generated matrix and a
corpus anyone can run. It is published in draft so that it can be broken in public before it is
fixed in private. This page is the standing invitation. It says what counts as an attack, what
happens to one, and where the soft spots already are — because a standard that hides its own weak
points is asking to be read generously, and this one is not.

Compliance means a report made its numbers checkable. It never means the benchmark is good, the
robot is capable, or the number is true (`spec/ERS.md`, *What compliance does not mean*). An attack
that starts from "this does not prove the benchmark is good" is answered by that sentence and
nothing else; the attacks worth sending start from "this clause does not do what it says it does".

## What counts as an attack

Three things, or it is not yet one:

1. **A target**, named precisely: a clause ID, a rule ID (`R-2.1`), a sentence in `spec/matrix.md`,
   or a function in `tools/validate.py`.
2. **A reproduction**: a command, a file, or a report JSON that anyone can run. Anonymise what you
   must; invent nothing, because a fabricated input tests the fabricator, not the standard.
3. **The claim under attack**, quoted, and one paragraph saying why the observed behaviour
   contradicts it.

Copy this into the issue body:

```
Layer:     clause | reading | tool
Target:    ERS-7 / R-2.1 / spec/matrix.md line / tools/validate.py:check_ers2
Quoted:    "the sentence you are attacking"
Ran:       the command, or the attached file
Observed:  the output, verbatim
Why wrong: one paragraph
```

If a piece is missing we will ask for it before answering. That is not a delay tactic: an attack
that cannot be re-run cannot be fixed, and it cannot be credited either.

## The three layers, and what breaking each one buys

### 1. A clause — is it worth what it costs?

**Break it by** showing a clause that can be satisfied while the number stays unreadable, or one
that a competent release cannot satisfy without inventing evidence, or one whose requirement is not
falsifiable at all — a sentence that no report could fail.

**What happens:** if the clause can be evaded, it is a defect, with a patch and a probe that fires on
the evasion. If it is merely expensive, the cost goes into the clause's rationale and into
`spec/closure-impact.md` — and the clause may still stand, because a standard is allowed to ask for
work. What it is not allowed to do is ask for nothing and read as if it asked for something.

### 2. A reading — does compliance change the number you trust?

**Break it by** taking a published number and showing that the clauses change nothing that matters:
the effective-size column reorders nothing, the gap the standard calls noise is outside it, or the
standard is silent exactly where the number becomes wrong. The reverse attack is equally welcome —
a number that is clearly inside the noise and that ERS lets pass.

A number this repository prints that contradicts its own example belongs here too — the class D3
belonged to, where prose and fixture disagreed about a count — because the attack is a reading of
two texts against each other, not a bug in a function.

`examples/reading-public-numbers.md` shows the form: on one published leaderboard, the figure that
circulated first (679 independent observations, one arm, gap rounded to a whole point) and the
convention that page adopts (1 275, two arms, unrounded) differ by 1.88× for the same 5.16-point row,
and the page states both rather than picking the flattering one. A reading that finds that arithmetic
applied wrongly to a real leaderboard is a stronger attack than any argument about wording.

### 3. A tool — false accept, false reject, or a check that cannot fire

**Break it by** producing any of these:

- a report that is `ACCEPTED` and whose headline is wrong in a way a clause was supposed to catch;
- a correct report that is `REJECTED`, with the rule and the clause sentence that disagree;
- a rule whose message does not match its clause (the class D2 belonged to: a clause quoting
  something its target clause never said);
- a check that passes because it never ran (the class fixed in 0.9.0 round 4: a test that could not
  fire).

Attach the report JSON and the verbatim output. `tests/run_fixture.sh` prints the counts it holds
(30 golden reports, 11 grid cases); if your case should be a fixture, say so and it will become one.

## What is not an attack here

- **"ERS does not certify the benchmark."** Correct, and stated. It audits reporting.
- **"The validator cannot know whether an attestation is true."** Correct, and stated: it checks the
  shape of an attestation, never its truth. Free-text fields will accept a placeholder, and that is
  the declared/attested boundary, not a hole in it.
- **"A rung-C benchmark is worse than a rung-A one."** A rung measures how much of the number a
  stranger can re-derive, not how good the robot is.
- **Requests to certify, rank, endorse, or review a paper.** Out of scope for this repository.
- **Safety or capability claims about any system.** Nothing here speaks to them.

## Soft spots we already know — aim here first

1. **Conditional clauses pass vacuously.** ERS-6, 7, 11, 12 and 13 are recorded as satisfied when
   their trigger is absent, and the matrix says so. The open issue asks whether an absent claim
   should have to be declared; its exhibit is a report that is `ACCEPTED` with all five clauses
   `vacuous`. It also names its own hardest case: a fully automated benchmark, where ERS-7's
   "annotation quality" is arguably an absent component rather than a missing claim.
2. **Free-text identity is unverified.** `report.benchmark` is a string, and `"TODO: name"` there is
   `ACCEPTED` and printed as the report's name, because nothing in the standard asks a validator to
   know what a release is called. (A field in the wrong place is a different matter: an unknown
   top-level key is a schema violation under ERS-10, so the boundary is shape, not vocabulary.) If you can show that this
   boundary lets through something worse than a placeholder — a report that misidentifies which
   system it measured, while every checkable field stays consistent — that is a real attack.
3. **The rung is declared, not proven.** A release says which rung it reaches; the clauses then
   check that its numbers are consistent with that rung, not that the data could not have supported
   a higher one. Over-claiming (A- with data that does not pin the intraclass correlation) is what
   the clauses are built to catch; under-claiming is legal and costs only auditability.
4. **Applicability is generated.** `spec/matrix.md` derives which clauses apply at which rung. If it
   lists a clause as applicable at a rung where the artifact it needs cannot exist, that is a
   generated inconsistency — the class this project treats as a defect even when the code is right.
5. **The corpus is one generator's output.** Thirty golden reports plus two worked examples: 32
   reports, 6 accepted, and 0 of them would flip if the vacuity proposal were adopted — so this
   repository cannot price that migration for anyone else. Your report can.

## What we owe you

An answer has two forms: a patch, with a probe that fires on the failure and a witness in
`CHANGELOG.md`; or a recorded refusal that names your argument and says why it does not carry.
"We will consider it" is not an answer this repository gives. An attack we cannot refute is
**accepted**, not refused — inability to answer the argument is the patch path, not a third outcome.

The issue's state is the status. An ATTACK issue is closed only by one of those two forms, never as
stale. An open ATTACK issue with no editor response is a fact about this project's capacity — one
editor, no funding — and the tracker shows it as such. This page promises the form of an answer, not
a delivery date.

- **Credit, by public handle.** The CHANGELOG entry for the version that answers you names whoever
  sent the attack. The ledger is already written that way — "a defect ledger that understates itself
  is a gate that opens early. Attribution is per item" — and every defect in it is attributed to the
  issue that reported it (D1 to issue #3, D3 to issue #6). An attribution list that only ever names
  its own editors measures the editors, not the standard. A handle is enough; this page already asks
  you to anonymise what you must.
- **A decline has a deadline.** You may decline the credit, but you have to do it before the release
  that answers you is deposited: a DOI fixes its bytes, so a late decline can be noted in the next
  version and cannot rewrite the archived one.
- **No condition of agreement.** You do not have to adopt a clause, cite the standard, or think it is
  a good idea to have your attack accepted.

## Where to send it

Open an issue in this repository with the title `ATTACK: <layer> <target>` — for example
`ATTACK: tool R-2.1` or `ATTACK: reading fangcheng-2026-12` — and the body in the shape above.
There is no private channel: this repository publishes no mailbox, so anything sent here is public.
Redact what you must before you send it, not after.

Contributions that are patches rather than attacks — a clause change, an adoption entry — go through
`CONTRIBUTING.md`, which is a different door with different rules.

**Issues take defects, Discussions take decisions.** If what you have is a claim that this document,
its schema, its validator or a rung is wrong, open an issue: it will be answered in one of the two
forms above. If what you have is a question whose answer is a choice — should an absent claim be a
required declaration, should a release be able to say "not on your ladder", what a model-base release
belongs to — open a Discussion in the `Decisions` category: a decision is recorded with its reasoning
and, when it lands, with the clause it moved, and it never counts as an unanswered attack. Putting a
decision in the issue tracker makes the tracker read as backlog; putting a defect in Discussions makes
it read as opinion. The two doors are how this page keeps the first from happening.
