#!/usr/bin/env python3
"""Render STATUS.md from recorded claims — and refuse the claims that cannot be made.

ERS-0 §0.9 separates two questions a reader of "draft" is asking. *Eligibility*: has the series
earned the right to become 1.0, by branch A (an external organisation publishes a conforming
release) or branch B (the draft has drawn a substantive public review)? *Election*: has anyone
declared 1.0? The first is derived, the second is signed, and this tool derives the first from
`status.json` so that no one types a verdict.

    python3 tools/gen_status.py            # write STATUS.md
    python3 tools/gen_status.py --check    # exit 1 if STATUS.md disagrees with the claims

A claim is admissible only if it carries what the clause asks for: a public link, a date, a named
author, and a relation. Two refusals are deliberate and both are errors, not warnings:

  * an editor cannot attest externality — `by` naming an editor makes `relation: external` a
    contradiction, because the party being reviewed does not get to be the outside party;
  * a review counts only when it was answered — an unanswered review is an invitation, and an
    invitation is not a review. (It may be answered later, by patch or by recorded refusal.)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLAIMS = ROOT / "status.json"
STATUS = ROOT / "STATUS.md"
VERSION = ROOT / "VERSION"


def load(path: Path) -> dict:
    doc = json.loads(path.read_text(encoding="utf-8"))
    for key in ("editors", "claims", "election"):
        if key not in doc:
            raise ValueError(f"{path}: missing {key!r}")
    return doc


def check_claim(c: dict, editors: set[str], today: dt.date) -> None:
    kind = c.get("kind")
    if kind not in ("adoption", "review", "delivery"):
        raise ValueError(f"claim {c.get('id', '?')}: kind must be adoption, review or delivery")
    for key in ("id", "by", "relation", "on"):
        if not c.get(key):
            raise ValueError(f"claim {c.get('id', '?')}: missing {key!r}")
    if c["relation"] not in ("external", "self"):
        raise ValueError(f"claim {c['id']}: relation must be external or self")
    if c["relation"] == "external" and c["by"] in editors:
        raise ValueError(f"claim {c['id']}: an editor cannot attest externality — {c['by']!r} is "
                         "listed in editors, so relation must be 'self'")
    try:
        on = dt.date.fromisoformat(c["on"])
    except ValueError:
        raise ValueError(f"claim {c['id']}: on must be an ISO date, got {c['on']!r}")
    if on > today:
        raise ValueError(f"claim {c['id']}: dated {on}, which is in the future")
    if kind == "delivery":
        if not c.get("what") or not c.get("evidence"):
            raise ValueError(f"claim {c['id']}: a delivery names what was delivered and where it "
                             "can be opened")
    if kind == "review":
        if c["relation"] == "external" and c.get("association") != "NONE":
            raise ValueError(f"claim {c['id']}: externality is a fact about the account, not a "
                             "claim — association must be NONE (GitHub's author_association) for an "
                             "outside review")
        d = c.get("disposition")
        if not isinstance(d, dict):
            raise ValueError(f"claim {c['id']}: a review counts only when it was dispositioned — "
                             "give disposition {type, on, evidence}")
        if d.get("type") not in ("accepted-defect", "argued-refusal"):
            raise ValueError(f"claim {c['id']}: disposition.type must be accepted-defect or "
                             "argued-refusal; an answer with neither is not a disposition")
        if not d.get("evidence"):
            raise ValueError(f"claim {c['id']}: a disposition needs evidence — the release that "
                             "carries the fix, or the refusal and where it is recorded")
        dt.date.fromisoformat(d["on"])
    if kind == "adoption":
        if not c.get("evidence"):
            raise ValueError(f"claim {c['id']}: an adoption needs evidence a reader can open")
        if not c.get("clauses"):
            raise ValueError(f"claim {c['id']}: an adoption must name the clauses it reports")
    elif kind == "review":
        if not c.get("issue"):
            raise ValueError(f"claim {c['id']}: a review needs a public link")

        if len(c.get("argument", "")) < 80:
            raise ValueError(f"claim {c['id']}: 'argument' must say what the review argued, in at "
                             "least a sentence; an unexplained review is a mention")


def branch(claims: list[dict], kind: str) -> tuple[bool, str]:
    live = [c for c in claims if c["kind"] == kind and c["relation"] == "external"]
    if not live:
        return False, ""
    if kind == "review":
        # the branch is met by the earliest qualifying disposition: one review suffices, and a later
        # one does not move the date the criterion was satisfied
        return True, min(c["disposition"]["on"] for c in live)
    return True, min(c["on"] for c in live)


def render(doc: dict, today: dt.date) -> str:
    version = VERSION.read_text(encoding="utf-8").strip()
    claims = doc["claims"]
    a_met, a_on = branch(claims, "adoption")
    b_met, b_on = branch(claims, "review")
    via, on = ("A", a_on) if a_met else (("B", b_on) if b_met else ("", ""))
    el = doc["election"]
    if not via:
        head, elect = "**Not eligible yet**", "draft, by ineligibility"
    else:
        head = f"**Eligible via {via}** on {on}"
        elect = f"elect {el['state']}"
        if el["state"] == "draft" and el.get("until"):
            elect += f" until {el['until']}"
        waited = el.get("until_claim")
        if waited and any(c["id"] == waited for c in doc["claims"]):
            raise ValueError(f"the election waits for {waited!r} and {waited!r} is now on the "
                             "record: the signed sentence is stale — re-sign it, with 1.0 as the "
                             "default and a new reason if it stays draft")
        if el["state"] == "draft" and el.get("until") and not waited:
            raise ValueError("an election that waits for something must name the claim it waits "
                             "for in until_claim, so the wait can end mechanically")
        if el["state"] == "1.0":
            mc = next(c for c in doc["claims"] if c["id"] == el["met_claim"])
            elect += (f", {mc['id']} met on {mc['on']}, signed by {el['signed_by']} "
                      f"on {el['on']}")
    lines = [
        "# Status",
        "",
        "<!-- generated by tools/gen_status.py from status.json; do not edit -->",
        "",
        f"**{version}** · {head}; {elect}.",
        "",
        "Two questions hide inside the word *draft*, and ERS-0 §0.9 keeps them apart. *Eligibility*",
        "is derived from claims a reader can open: branch A (an external organisation publishes a",
        "conforming release) or branch B (the draft has drawn a substantive public review, which is a",
        "review that got dispositioned). *Election* is a sentence with an author — a person or the",
        "organisation — and a date. The page reports the first and quotes the second; neither is",
        "typed by hand.",
        "",
        "## Eligibility — generated",
        "",
        "| Branch | Met | On | Evidence |",
        "|---|---|---|---|",
    ]
    for name, kind, met, when in (("A — external adoption", "adoption", a_met, a_on),
                                  ("B — substantive review", "review", b_met, b_on)):
        ev = "; ".join(c.get("evidence") or c.get("issue") or "" for c in claims
                       if c["kind"] == kind and c["relation"] == "external") or "—"
        lines.append(f"| {name} | {'yes' if met else 'no'} | {when or '—'} | {ev} |")
    lines += ["", "## Claims on the record", "",
              "| Claim | Kind | By | Relation | On | Note | Opened at |",
              "|---|---|---|---|---|---|---|"]
    for c in sorted(claims, key=lambda c: (c["on"], c["id"])):
        where = c.get("evidence") or c.get("issue") or ""
        if c["kind"] == "review":
            d = c["disposition"]
            note = f"{d['type']} on {d['on']}"
            if c.get("association"):
                note += f"; association {c['association']}"
                if c.get("association_verified"):
                    note += f" (verified {c['association_verified']})"
        elif c["kind"] == "delivery":
            note = c.get("what", "")
        else:
            note = c.get("role", "")
        lines.append(f"| {c['id']} | {c['kind']} | {c['by']} | {c['relation']} | {c['on']} | "
                     f"{note} | {where} |")
    self_claims = [c for c in claims if c["relation"] == "self"]
    if self_claims:
        roles = sorted({c.get("role") for c in self_claims if c.get("role")})
        tail = (f" One of them is a {roles[0]}: a repository the publisher runs, whose releases are "
                "self-releases even when they are the first to carry the clauses.") if roles else ""
        lines += ["", "Claims marked `self` are on the record and are not counted: the publisher of "
                  "a standard cannot be the outsider who certifies it." + tail + " They are listed "
                  "rather than deleted because a ledger that hides what it discounted is a ledger "
                  "that overstates itself."]
    lines += ["", "## Election — signed", "",
              f"{el['state'].upper()} — signed by {el['signed_by']} on {el['on']}, governing "
              f"{el.get('governs', 'the current series')}"
              f" (a status transition: its scope is the "
              f"{'.'.join(str(el.get('governs', version)).split('.')[:2])} series, not the byte "
              "version, so a patch inside it does not re-sign).", ""]
    if el.get("reason"):
        lines += [el["reason"], ""]
    lines += ["## What would move this line", ""]
    if not a_met:
        lines.append("- **A**: an external organisation publishes a release at a declared rung and "
                     "it enters `registry.md` with evidence a reader can open.")
    if not b_met:
        lines.append("- **B**: an outside reviewer argues, in public, that a clause, a rule or a "
                     "measurement is wrong — and the argument is answered, by a patch or by a "
                     "recorded refusal (`ATTACK.md`).")
    if a_met and b_met:
        lines.append("- Nothing on the eligibility side: both branches are met.")
    if via and el["state"] == "draft":
        lines.append("- The election: it stays draft until the condition its own sentence names. "
                     "That is a decision with an author and a date, not a missing derivation, and "
                     "the date in it is a commitment to look again rather than a threshold that "
                     "moves.")
    lines += ["", "A claim whose link rots is not re-checked by this tool; like every attestation in "
              "this standard, its truth is at the link, and the reader is the one who goes there.", ""]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--claims", default=str(CLAIMS), help="claims file (default status.json)")
    ap.add_argument("--out", default=str(STATUS), help="output (default STATUS.md)")
    ap.add_argument("--check", action="store_true", help="fail if the output is stale")
    ap.add_argument("--today", default=None, help="override the date, for tests")
    args = ap.parse_args(argv)
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    try:
        doc = load(Path(args.claims))
        for c in doc["claims"]:
            check_claim(c, set(doc["editors"]), today)
        el = doc["election"]
        if el.get("state") not in ("draft", "1.0"):
            raise ValueError("election.state must be draft or 1.0")
        if not el.get("signed_by") or not el.get("on"):
            raise ValueError("an election is a signed sentence: give signed_by and on")
        dt.date.fromisoformat(el["on"])
        waited = el.get("until_claim")
        if waited and any(c["id"] == waited for c in doc["claims"]):
            raise ValueError(f"the election waits for {waited!r} and {waited!r} is now on the "
                             "record: the signed sentence is stale — re-sign it, with 1.0 as the "
                             "default and a new reason if it stays draft")
        if el["state"] == "draft" and el.get("until") and not waited:
            raise ValueError("an election that waits for something must name the claim it waits "
                             "for in until_claim, so the wait can end mechanically")
        if el["state"] == "1.0":
            a_met, _ = branch(doc["claims"], "adoption")
            b_met, _ = branch(doc["claims"], "review")
            if not (a_met or b_met):
                raise ValueError("an election of 1.0 without eligibility is a claim with no basis")
            if not el.get("governs"):
                raise ValueError("an election of 1.0 must name the version it governs")
            # An election decides a status *transition*, and its scope is the series it names —
            # major.minor — not the byte version. A patch inside that series is still the release
            # the signature made possible, so it does not re-sign; a signature naming another
            # series (0.11, 1.1) is a page about a different artifact, and this refuses it.
            def _series(v: str) -> str:
                return ".".join(v.strip().split(".")[:2])
            if _series(str(el["governs"])) != _series(VERSION.read_text(encoding="utf-8")):
                raise ValueError(f"the election governs {el['governs']!r}, a series other than "
                                 f"this tree's ({VERSION.read_text().strip()}): a signature is "
                                 "about one transition, and 1.0.1 is inside the series 1.0 governs")
            met = el.get("met_claim")
            if not met:
                raise ValueError("an election of 1.0 must name the claim it stands on: give "
                                 "met_claim, so the signature says what met the condition and when")
            hit = next((c for c in doc["claims"] if c["id"] == met), None)
            if hit is None:
                raise ValueError(f"the election stands on {met!r}, which is not on the record")
            if dt.date.fromisoformat(hit["on"]) > dt.date.fromisoformat(el["on"]):
                raise ValueError(f"the election stands on {met!r}, dated {hit['on']}, after the "
                                 f"signature of {el['on']} — a claim cannot be met after the "
                                 f"sentence that cites it")
        text = render(doc, today)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    out = Path(args.out)
    if args.check:
        current = out.read_text(encoding="utf-8") if out.exists() else ""
        if current != text:
            print(f"STATUS.md is stale against {Path(args.claims).name}", file=sys.stderr)
            return 1
        print(f"STATUS.md agrees with {Path(args.claims).name}")
        return 0
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
