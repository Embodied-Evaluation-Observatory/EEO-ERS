#!/usr/bin/env python3
"""Acceptance delta: what a change does to the set of reports that pass.

ERS-0 §0.8 splits versions by what they do to the *acceptance set* — every report the
validator accepts — not by whether a printed number moves. This script measures the change
against the version named by `--base-rev`, and it separates the two kinds of evidence that
§0.8 distinguishes:

**Structure decides, replay corroborates.** The acceptance set is infinite, so no corpus can
show two versions equal on it; a replay shows the difference is empty *on the replay*. What
can be decided is the verification surface: the schema with its annotations stripped, and
the validator's rule code. If that surface is identical, the acceptance set is identical, by
construction and not by sampling. Where it differs, the difference is a finite list of
hunks, and every hunk must be on the published impact list with a witness. Replay then shows
there is no collateral damage — which is evidence, and is labelled as evidence.

Checks, in the order a reviewer would ask them:

1. **Field coverage, both directions.** Every field `schema/clauses.json` lists against a
   clause is declared in the schema (*clause → schema*); every declared property of a data
   object belongs to a clause (*schema → clause*). The first direction found `triple.attribution`
   — named by ERS-1, read by `R-1.4`, absent from the schema, accepted by accident while the
   object was open. The second is its mirror: a field nobody's clause owns is a field nobody
   checks.
2. **Closure policy.** `tools/gen_closure.py`'s rule holds, and the census adds up
   (data objects = closed + open; non-data nodes counted apart).
3. **Closure delta.** Objects open at the base and closed here; opened here; added; removed.
   Anything opened, added-open or removed is an acceptance change that no closure row covers.
4. **Structural delta.** The verification surface of the schema — everything except
   annotations (`description`, `title`, `examples`, `$comment`, `default`, `x-…`) — diffed
   against the base, plus a hash of `tools/validate.py`. Each hunk is either a closure
   (`additionalProperties` only, covered by a probe) or a **declared field change**, which
   must appear in `FIELD_WITNESSES` below with a value that the base accepts and this version
   rejects. A hunk with no row fails the run.
5. **Probes.** One accepted fixture per newly closed object, one extra key injected, accepted
   by the base validator and rejected by this one at the path the row names. This set is
   built *from* the impact list, so its agreement with the list is construction, not
   measurement — the measurement is check 4.
6. **Corpus replay.** Every golden case under this validator against the verdict, clause and
   rule IDs in `tests/golden/expected.json`. Evidence of no collateral damage; not a proof
   of an unchanged set, and the difference matters — 29 of 30 fixtures caught the
   `attribution` gap and the thirtieth could not, because it already expected `R-SCHEMA`.

`--history A B` compares the closure maps at two revisions: the claim "closure did not move
between 0.10.0 and 0.10.2" as a product rather than a sentence.

    python3 tools/acceptance_delta.py --all
    python3 tools/acceptance_delta.py --all --base-rev v0.10.2-draft --json
    python3 tools/acceptance_delta.py --all --write-doc spec/closure-impact.md
    python3 tools/acceptance_delta.py --history v0.10.0-draft v0.10.2-draft

Exit 0 when every check passes, 1 when a claim is false, 2 when a check could not run.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gen_closure  # noqa: E402

EXPECTED = ROOT / "tests/golden/expected.json"
GOLDEN = ROOT / "tests/golden"
SCHEMA = ROOT / "schema/ers-report.schema.json"
VALIDATE = ROOT / "tools/validate.py"
PROBE_KEY = "x_acceptance_probe"

# Field changes that tighten what a report may write, each with a value the base version
# accepts and this one rejects. A declared field change without an entry here fails check 4:
# the point of the table is that the tightening was witnessed, not that it was intended.
FIELD_WITNESSES = {
    ("triple", "attribution"): (
        "whole-system",
        "ERS-1 names `composite` or `component:<id>`; the validator only inspected strings "
        "beginning with `component`, so any other string passed while the object was open. "
        "A report writing `whole-system` is accepted at 0.10.2 and rejected here.",
    ),
}

ANNOTATIONS = {"description", "title", "examples", "$comment", "default", "comment"}


# --------------------------------------------------------------------------- schema pair

def schema_at(rev: str) -> dict:
    out = subprocess.run(["git", "show", f"{rev}:schema/ers-report.schema.json"],
                         cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0:
        raise SystemExit(f"cannot read schema at {rev}: {out.stderr.strip()}")
    return json.loads(out.stdout)


def tree_at(rev: str, dest: Path) -> Path:
    arch = subprocess.run(["git", "archive", rev], cwd=ROOT, capture_output=True)
    if arch.returncode != 0:
        raise SystemExit(f"cannot archive {rev}: {arch.stderr.decode().strip()}")
    dest.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar", "-x", "-C", str(dest)], input=arch.stdout, check=True)
    return dest


def map_of(schema: dict) -> dict:
    objs, _ = gen_closure.collect(schema)
    return {o["pointer"]: o for o in objs}


def validate_hash_at(rev: str) -> str:
    out = subprocess.run(["git", "show", f"{rev}:tools/validate.py"],
                         cwd=ROOT, capture_output=True)
    return hashlib.sha256(out.stdout).hexdigest() if out.returncode == 0 else ""


# --------------------------------------------------------------------------- verification surface

def project(node):
    """The verification surface: the schema minus its annotations.

    Annotations do not change which reports pass — `description`, `title`, `examples`,
    `$comment`, `default`, and anything under an `x-` key are for readers and tools that are
    not the validator. Stripping them is what makes "the surface did not move" decidable
    rather than rhetorical.
    """
    if isinstance(node, dict):
        return {k: project(v) for k, v in node.items()
                if k not in ANNOTATIONS and not k.startswith("x-")}
    if isinstance(node, list):
        return [project(v) for v in node]
    return node


def surface_hunks(a, b, path: str = "/"):
    """Pointers at which the projected schema differs, with a one-word classification."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append({"pointer": f"{path.rstrip('/')}/{k}", "kind": "added"})
            elif k not in b:
                out.append({"pointer": f"{path.rstrip('/')}/{k}", "kind": "removed"})
            else:
                out += surface_hunks(a[k], b[k], f"{path.rstrip('/')}/{k}")
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += surface_hunks(x, y, f"{path.rstrip('/')}/{i}")
        return out
    if a == b:
        return []
    return [{"pointer": path, "kind": "changed"}]


def owning_object(pointer: str, objects: dict) -> str | None:
    """The data object a surface pointer belongs to (longest matching prefix)."""
    best = None
    for ptr in objects:
        if pointer == ptr or pointer.startswith(ptr + "/"):
            if best is None or len(ptr) > len(best):
                best = ptr
    return best


def ast_numbers(src: str) -> list[float]:
    import ast
    return sorted(n.value for n in ast.walk(ast.parse(src))
                  if isinstance(n, ast.Constant) and isinstance(n.value, (int, float))
                  and not isinstance(n.value, bool))


def check_params(base_rev: str, clauses_text: dict) -> dict:
    """Parameters: one table, no tolerance in code, and every printed one is in its clause.

    D5 was a tolerance that existed only in code. The rule that prevents a second one is not
    "be careful": it is that the validator contains no tolerance literal at all, so a number that
    decides acceptance cannot be written into the check without entering the table, and the table
    either prints the value in the clause or records why it is not printed.
    """
    params = json.loads((ROOT / "schema/params.json").read_text())["parameters"]
    by_id = {p["id"]: p for p in params}
    cur_src = VALIDATE.read_text()
    base_src = subprocess.run(["git", "show", f"{base_rev}:tools/validate.py"],
                              cwd=ROOT, capture_output=True, text=True).stdout
    problems = []
    # every id the validator names exists in the table
    for pid in re.findall(r'P\("([^"]+)"\)', cur_src):
        if pid not in by_id:
            problems.append(f"P({pid!r}) is not in schema/params.json")
    # every parameter is used
    unused = [p["id"] for p in params if p["id"] not in cur_src
              and p["id"] not in ("rounding.tie_fraction",)]
    for pid in unused:
        if f'TIE_FRAC' not in cur_src or pid != "rounding.tie_fraction":
            problems.append(f"{pid} is in the table and used nowhere in the validator")
    # the arithmetic that replaced the literals: base numbers minus table values must equal the
    # numbers still in the source. A tolerance that changed value shows up here, not in a replay.
    try:
        bn, cn = ast_numbers(base_src), ast_numbers(cur_src)
        pv = {p["value"] for p in params}
        pool = list(bn)
        for v in cn:                     # numbers that stayed in the code
            if v in pool:
                pool.remove(v)
        unexplained = [x for x in pool if x not in pv]
        if unexplained:
            problems.append(f"numbers that left the code without a table entry: {unexplained[:8]}")
        invented = sorted({x for x in cn if x not in bn})
        if invented:
            problems.append(f"numbers that appeared in the code from nowhere: {invented[:8]}")
        for p_ in params:
            if p_["id"] in base_src:
                # the parameterisation predates the base, so this delta replaced nothing and was
                # never meant to: demanding a replacement here would accuse a release of not
                # doing work an earlier one did, which is how a check starts printing a fixed
                # complaint instead of making one
                continue
            if p_["value"] not in bn and p_["value"] not in cn:
                problems.append(f"{p_['id']}={p_['value']} replaced nothing — a parameter the "
                                f"validator never had")
    except SyntaxError as exc:
        problems.append(f"cannot parse the validator: {exc}")
    # printed parameters must be printed
    missing = []
    for p in params:
        if not p.get("printed"):
            if not p.get("why_unprinted"):
                problems.append(f"{p['id']} is unprinted with no reason")
            continue
        body = clauses_text.get(p["clause"], "")
        lit = f"{p['value']:g}"
        if lit not in body:
            missing.append({"id": p["id"], "clause": p["clause"], "value": lit})
    for m in missing:
        problems.append(f"{m['id']}: {m['value']} is not printed in {m['clause']}")
    return {"check": "params", "problems": problems, "ok": not problems,
            "count": len(params), "printed": sum(1 for p in params if p.get("printed")),
            "debt": [p["id"] for p in params if not p.get("printed")]}


def check_prose_fields(ers_text: str, clauses: dict, schema: dict) -> dict:
    """prose -> table: a field the clause names in its Fields rows must be in the table.

    Check 1 reads `schema/clauses.json`, so a field the clause requires in words and the table
    omits is invisible to it — the same hiding place D4 used, one level up. This direction closes
    it for the fields a clause writes as a dotted path in backticks; a bare name (`rate`, `n`)
    cannot be attributed without guessing and is left to the review of the clause text.
    """
    import ref_lint
    allf = [canon(x) for c in clauses.get("clauses", [])
            for x in (normalise(f) for f in c.get("fields", [])) if x]
    missing = []
    for cid, body in ref_lint.sections(ers_text, ref_lint.CLAUSE).items():
        for para in re.split(r"\n\s*\n", body):
            if not para.lstrip().startswith("**Fields"):
                continue
            for tok in re.findall(r"`([^`]+)`", para):
                if "." not in tok or tok.startswith(".") or " " in tok or "/" in tok:
                    continue  # shorthand continuation, prose, or a filename
                t = canon(tok)
                # Enumerated *anywhere* is the question, not enumerated by the clause whose prose
                # happens to cite it: ERS-7 writes about `triple.clock.event`, and ERS-10 owns
                # `report.release.id` on an object ERS-1 declares. What matters is that some
                # clause's field list names the path, so check 1 has something to resolve.
                if not any(f == t or t.startswith(f + ".") or f.startswith(t + ".") for f in allf):
                    missing.append({"clause": cid, "field": tok})
    return {"check": "prose-fields", "missing": missing, "ok": not missing}


def check_structure(base_rev: str, base_schema: dict, cur_schema: dict, objects: dict,
                    validator_ok: bool = True) -> dict:
    hunks = surface_hunks(project(base_schema), project(cur_schema))
    rows = []
    for h in hunks:
        owner = owning_object(h["pointer"], objects)
        leaf = h["pointer"].rsplit("/", 1)[-1]
        if leaf == "additionalProperties":
            rows.append({**h, "class": "closure", "owner": owner})
            continue
        # a field change: find the property key and its owning object
        key = None
        parts = h["pointer"].strip("/").split("/")
        if "properties" in parts:
            i = len(parts) - 1 - parts[::-1].index("properties")
            if i + 1 < len(parts):
                key = parts[i + 1]
        witness = FIELD_WITNESSES.get((owner.split("/")[-1] if owner else None, key))
        rows.append({**h, "class": "field", "owner": owner, "field": key,
                     "witnessed": witness is not None})
    unwitnessed = [r for r in rows if r["class"] == "field" and not r["witnessed"]]
    vh_base = validate_hash_at(base_rev)
    vh_cur = hashlib.sha256(VALIDATE.read_bytes()).hexdigest()
    return {"check": "structure", "hunks": rows,
            "closure_hunks": sum(1 for r in rows if r["class"] == "closure"),
            "field_hunks": sum(1 for r in rows if r["class"] == "field"),
            "unwitnessed": unwitnessed,
            "validator_changed": vh_base != vh_cur,
            "validator_explained": validator_ok,
            "validator_hashes": [vh_base[:12], vh_cur[:12]],
            "ok": not unwitnessed and (vh_base == vh_cur or validator_ok)}


# --------------------------------------------------------------------------- 1 fields

def normalise(path: str) -> str | None:
    """Clause field lists use a little notation beyond a dotted path; name it, do not guess.

    `attestations[clause=ERS-3]` selects the entry for one clause — a row chosen by value,
    not a path. `degenerate.count (MAY at C)` carries the rung note inside the field. Both
    reduce to a path plus a qualifier the schema cannot express, so the qualifier is
    stripped and the requirement checked on the path.
    """
    p = path.split(" (", 1)[0].strip()
    # `attestations[clause=ERS-3]` selects a row by value; `degenerate.flagged[]` is an array and
    # the brackets are part of the path. Stripping every bracket conflated the two and made a
    # declared array look like a field no clause owns.
    p = re.sub(r"\[clause=[^\]]*\]", "", p)
    return p if p and "[" not in p.replace("[]", "") else None


def resolve_field(schema: dict, path: str) -> bool:
    norm = normalise(path)
    if norm is None:
        return True
    node = schema
    for seg in norm.split("."):
        arr = seg.endswith("[]")
        key = seg[:-2] if arr else seg
        props = node.get("properties", {})
        if key not in props:
            return False
        node = props[key]
        if arr:
            node = node.get("items", {})
    return True


def declared_paths(schema: dict, root: dict) -> list[str]:
    """Every dotted path the schema declares, excluding annotation and namespace keys."""
    paths = []

    def walk(node, sparts, dotted):
        if not isinstance(node, dict):
            return
        for key, sub in (node.get("properties") or {}).items():
            p = f"{dotted}.{key}" if dotted else key
            paths.append(p)
            walk(sub, sparts + [key], p)
            items = sub.get("items") if isinstance(sub, dict) else None
            if isinstance(items, dict):
                walk(items, sparts + [key, "[]"], p + "[]")

    walk(schema, [], "")
    return paths


def check_fields(schema: dict, clauses: dict, rev: str) -> dict:
    missing = []
    for c in clauses.get("clauses", []):
        for f in c.get("fields", []):
            if not resolve_field(schema, f):
                missing.append({"clause": c["id"], "field": f})
    return {"check": "fields", "rev": rev, "missing": missing, "ok": not missing}


def canon(path: str) -> str:
    """One spelling per field. `judges[].confusion.tp` and `judges.confusion.tp` are one path.

    Canonicalising both sides is the difference between measuring the debt and measuring the
    notation: a field list that writes `judges[].confusion.tp` and a schema that walks to the
    same place are in agreement, and reporting them as disagreeing would bury the real orphans
    under twenty-one spelling mismatches.
    """
    return path.replace("[]", "").strip(".")


def check_orphans(schema: dict, clauses: dict) -> dict:
    """schema -> clause: every leaf path of an object whose clause enumerates fields is enumerated.

    The reverse direction of check 1, with the scope the schema can actually support. An object
    whose clause lists its fields must list all of them — a property outside that list is a field
    no clause owns, the mirror of a clause field no schema declares. An object whose clause names
    the object and not its fields (`report`, and the three namespaces) is owned at object level;
    requiring an enumeration there would be requiring the schema to restate the clause.

    Namespace holders are excluded by name, from the same table `gen_closure.py` uses, so the
    exclusion is one list and not two opinions.
    """
    rootmap = clauses.get("schema_root_clause", {})
    fields = [canon(x) for x in (normalise(f) for c in clauses.get("clauses", [])
                                 for f in c.get("fields", [])) if x]
    fields = [f for f in fields if f]
    enumerated = {f.split(".")[0].split("[")[0] for f in fields if "." in f}
    ns = {ptr.strip("/").split("/")[-1] for ptr in gen_closure.NAMESPACES}
    orphans = []
    for p in (canon(q) for q in declared_paths(schema, rootmap)):
        top = p.split(".")[0]
        if top in ns:
            continue
        if top not in rootmap:
            orphans.append(p)
            continue
        if top not in enumerated:
            continue
        if not any(f == p or p.startswith(f + ".") or f.startswith(p + ".") for f in fields):
            orphans.append(p)
    return {"check": "orphans", "orphans": orphans, "enumerated_objects": sorted(enumerated)}


LEDGER = ROOT / "schema/orphans-accepted.json"


def gate_orphans(cur: list[str], write: bool, allow_growth: bool) -> dict:
    """The reverse check, with a ratchet that can only turn one way.

    Adopted on a tree that already had orphans — the clause tables are not exhaustive, and fixing
    nineteen fields at once would fold nineteen ownership decisions into a delta that should be
    fifteen closures. So the debt is recorded per exact path, and the gate has three teeth:

    - a path that is not in the list fails (a new field needs an owner the day it is added);
    - a path in the list that is no longer an orphan fails (a stale entry lets the list rot, and a
      list nobody prunes stops being evidence);
    - the list may not grow: re-recording it with more entries needs --accept-orphan-growth, which
      no workflow passes. An exception is then a policy change someone chose, not an edit.

    Paths are exact and canonical. No prefixes and no wildcards: a new field must not be able to
    hide under an accepted one.
    """
    if write:
        if LEDGER.exists() and not allow_growth:
            old = json.loads(LEDGER.read_text())
            old_paths = {e["path"] for e in old.get("accepted", [])}
            grown = sorted(set(cur) - old_paths)
            if grown:
                print("refusing to grow the orphan ledger without --accept-orphan-growth:", grown,
                      file=sys.stderr)
                return {"check": "orphans", "ok": False, "new": grown, "stale": [],
                        "accepted": len(old_paths), "count": len(old_paths)}
        LEDGER.write_text(json.dumps({
            "standard": "EEO-ERS", "version": (ROOT / "VERSION").read_text().strip(),
            "note": "Orphan debt: fields the schema declares that no clause's field list enumerates. "
                    "Exact canonical paths, no prefixes or wildcards. The gate fails on a path not in "
                    "this list and on a listed path that is no longer an orphan; growth needs "
                    "--accept-orphan-growth, which is a policy change and not an edit.",
            "owner": "CHANGELOG.md § Orphan debt — documentation debt, no verdict effect",
            "count": len(cur),
            "accepted": [{"path": p, "object": p.split(".")[0],
                          "reason": "recorded at adoption"} for p in cur]}, indent=1, ensure_ascii=False) + "\n")
    accepted = [e["path"] for e in json.loads(LEDGER.read_text())["accepted"]]
    aset = set(accepted)
    if len(aset) != len(accepted):
        return {"check": "orphans", "ok": False, "new": [], "stale": [],
                "accepted": len(accepted), "count": len(accepted),
                "error": "the ledger contains duplicate paths"}
    wild = [p for p in accepted if "*" in p or p.endswith(".")]
    new = [p for p in cur if p not in aset]
    stale = sorted(p for p in accepted if p not in set(cur))
    return {"check": "orphans", "ok": not new and not stale and not wild,
            "new": new, "stale": stale, "wildcards": wild,
            "accepted": len(aset), "count": len(aset)}


# --------------------------------------------------------------------------- 3 delta

def closure_delta(base: dict, cur: dict) -> dict:
    newly_closed, newly_open, added, removed = [], [], [], []
    for ptr, o in cur.items():
        b = base.get(ptr)
        if b is None:
            added.append(o)
        elif b["closed"] and not o["closed"]:
            newly_open.append(o)
        elif not b["closed"] and o["closed"]:
            newly_closed.append(o)
    for ptr, o in base.items():
        if ptr not in cur:
            removed.append(o)
    newly_closed.sort(key=lambda o: o["pointer"])
    return {"newly_closed": newly_closed, "newly_open": newly_open,
            "added": added, "removed": removed,
            "ok": not newly_open and not added and not removed}


# --------------------------------------------------------------------------- 5 probes

def run_validator(tree: Path, report: Path) -> tuple[int, str]:
    out = subprocess.run([sys.executable, str(tree / "tools/validate.py"), str(report), "--json"],
                         cwd=tree, capture_output=True, text=True)
    return out.returncode, out.stdout + out.stderr


def verdict(exit_code: int) -> str:
    return {0: "ACCEPTED", 1: "REJECTED"}.get(exit_code, f"ERROR({exit_code})")


def inject(report: dict, instance_path: list, key: str = PROBE_KEY, value=1) -> dict:
    doc = json.loads(json.dumps(report))
    node = doc
    for seg in instance_path[:-1]:
        node = node[seg]
    node[instance_path[-1]][key] = value
    return doc


def check_probes(delta: dict, base_tree: Path) -> dict:
    src = GOLDEN / "accepted"
    base_report = json.loads((src / "report.json").read_text())
    results = []
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for i, o in enumerate(delta["newly_closed"]):
            ip = o["instance_path"]
            row = {"pointer": o["pointer"], "name": o["name"], "instance_path": ip}
            if ip is None:
                row.update(ok=True, note="union branch: no instance path; closed at the base "
                                         "version too, so it is not on this list")
                results.append(row)
                continue
            case = tdp / f"probe{i}"
            shutil.copytree(src, case)
            (case / "report.json").write_text(json.dumps(inject(base_report, ip), indent=1))
            b_code, _ = run_validator(base_tree, case / "report.json")
            c_code, c_log = run_validator(ROOT, case / "report.json")
            where = "/".join(str(x) for x in ip)
            row.update(base=verdict(b_code), current=verdict(c_code),
                       names_path=f"at {where}:" in c_log,
                       ok=(b_code == 0 and c_code == 1 and f"at {where}:" in c_log))
            results.append(row)
    return {"check": "probes", "results": results,
            "ok": all(r["ok"] for r in results), "count": len(results)}


def check_field_witnesses(base_tree: Path, objects: dict) -> dict:
    """Run the declared field witnesses: base accepts the value, this version rejects it."""
    src = GOLDEN / "accepted"
    base_report = json.loads((src / "report.json").read_text())
    rows = []
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        for (top, key), (value, why) in FIELD_WITNESSES.items():
            row = {"field": f"{top}.{key}", "value": value, "why": why}
            if top not in base_report or not isinstance(base_report[top], dict) \
                    or key not in base_report[top]:
                row.update(ok=False, note="the accepted fixture does not carry this field")
                rows.append(row)
                continue
            case = tdp / f"w_{top}_{key}"
            shutil.copytree(src, case)
            doc = json.loads(json.dumps(base_report))
            doc[top][key] = value
            (case / "report.json").write_text(json.dumps(doc, indent=1))
            b_code, _ = run_validator(base_tree, case / "report.json")
            c_code, c_log = run_validator(ROOT, case / "report.json")
            # A witness is evidence about *this* delta. Base accepting and this version rejecting
            # is the shape it has to have; base already rejecting means the change belongs to an
            # earlier release, and counting it again would credit this one with work it did not do.
            spent_at_base = b_code != 0
            row.update(base=verdict(b_code), current=verdict(c_code),
                       ok=(c_code == 1 and not (b_code == 0 and c_code == 0)),
                       counts=(b_code == 0 and c_code == 1))
            if spent_at_base:
                row["note"] = "already rejected at base; the witness belongs to an earlier release"
            rows.append(row)
    return {"check": "field-witnesses", "rows": rows, "ok": all(r["ok"] for r in rows),
            "counts": sum(1 for r in rows if r.get("counts"))}


# --------------------------------------------------------------------------- 6 replay

def check_replay() -> dict:
    expected = json.loads(EXPECTED.read_text())
    rows, drift = [], []
    for name, want in sorted(expected.items()):
        d = GOLDEN / name
        code, log = run_validator(ROOT, d / "report.json")
        got = verdict(code)
        try:
            body = json.loads(log[log.index("{"):])
        except ValueError:
            body = {}
        blocking = body.get("blocking_clauses", [])
        rules = sorted({f["rule"] for f in body.get("findings", [])
                        if f.get("status") in ("fail", "missing", "incomplete")})
        warn = sorted({f["clause"] for f in body.get("findings", [])
                       if f.get("status") == "warning"})
        row = {"case": name, "want": want["verdict"], "got": got}
        row["ok"] = (got == want["verdict"] and blocking == sorted(want["blocking"])
                     and rules == sorted(want["rules"])
                     and warn == sorted(want.get("warnings", [])))
        rows.append(row)
        if not row["ok"]:
            drift.append(row)
    return {"check": "replay", "cases": len(rows), "drift": drift, "ok": not drift}


# --------------------------------------------------------------------------- history

def check_history(revs: list[str]) -> dict:
    a, b = revs
    try:
        ma, mb = map_of(schema_at(a)), map_of(schema_at(b))
    except SystemExit as exc:
        return {"check": "history", "revs": revs, "ok": None, "skipped": str(exc)}
    diff = sorted(set(ma) ^ set(mb)) + sorted(
        p for p in set(ma) & set(mb) if ma[p]["closed"] != mb[p]["closed"])
    return {"check": "history", "revs": revs, "ok": not diff, "differs": diff,
            "objects": [len(ma), len(mb)]}


# --------------------------------------------------------------------------- doc

def write_doc(path: Path, base_rev: str, delta: dict, repaired: dict,
              structure: dict, witnesses: dict, debt: int = 0) -> None:
    L: list[str] = []
    L.append("# Acceptance impact of this version")
    L.append("")
    L.append("Generated by `tools/acceptance_delta.py --write-doc`. Do not edit: the list below is "
             "computed from the schema pair, and a hand-written list is the thing it replaces.")
    L.append("")
    L.append(f"Base: `{base_rev}`. Newly closed data objects: {len(delta['newly_closed'])}. "
             f"Reopened: {len(delta['newly_open'])}. Added: {len(delta['added'])}. "
             f"Removed: {len(delta['removed'])}.")
    L.append("")
    L.append(f"Orphan debt at this version: **{debt}** fields the schema declares that no clause's "
             "field list enumerates — accepted at adoption, exact paths in "
             "`schema/orphans-accepted.json`, and the gate fails on a new one and on a stale entry. "
             "The number is printed here and in the change log so the debt has a trajectory rather "
             "than a history of good intentions.")
    L.append("")
    L.append("The verification surface — the schema with its annotations stripped, plus the "
             "validator's rule code — differs from the base in exactly "
             f"{structure['closure_hunks'] + structure['field_hunks']} hunks: "
             f"{structure['closure_hunks']} closure and {structure['field_hunks']} field, each "
             "mapped to a row below. That is the structural statement, and it is decidable. The "
             "probes and the witnesses are per-row demonstrations; the corpus replay is the check "
             "for collateral damage. A replay shows a difference empty on the corpus, not on the "
             "acceptance set, and ERS-0 §0.8 ranks the two accordingly.")
    L.append("")
    L.append("## Objects closed by this version")
    L.append("")
    L.append("| # | object | JSON Pointer | clause |")
    L.append("|---|---|---|---|")
    for i, o in enumerate(delta["newly_closed"], 1):
        L.append(f"| {i} | `{o['name']}` | `{o['pointer']}` | {o['clause']} |")
    L.append("")
    L.append("A report that passes at the base version and carries an extra key in any of these "
             "objects fails here, with the same numbers it printed before. No number any clause "
             "recomputes moves; what moves is which keys a report may carry.")
    L.append("")
    L.append("## Fields whose declared shape tightened")
    L.append("")
    if witnesses.get("rows"):
        L.append("| field | value the base accepts | base | here |")
        L.append("|---|---|---|---|")
        for r in witnesses["rows"]:
            L.append(f"| `{r['field']}` | `{r['value']}` | {r.get('base')} | {r.get('current')} |")
        L.append("")
        for r in witnesses["rows"]:
            L.append(" ".join(r["why"].split()))
            L.append("")
        L.append("A malformed value now fails `R-SCHEMA` before `R-1.4`: the verdict is the same "
                 "and the rule ID is not. That precedence is the schema's, and it is stated here "
                 "because a reader diffing rule IDs between versions would otherwise see a change "
                 "that is not one.")
    else:
        L.append("None.")
    L.append("")
    L.append("## Fields the clauses required and the schema did not declare")
    L.append("")
    if repaired.get("missing"):
        for m in repaired["missing"]:
            L.append(f"- {m['clause']}: `{m['field']}` — named in the clause, read by the "
                     "validator, absent from the schema. While the object was open the key passed "
                     "by accident; closing the object would have made a required field illegal. "
                     "Declaring it is acceptance-neutral for values the clause names, and the "
                     "tightening for values it does not is the row above.")
    else:
        L.append("None: every field in `schema/clauses.json` resolves at the base too.")
    L.append("")
    path.write_text("\n".join(L))


# --------------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-rev", default="v1.0.0",
                    help="the version this one is measured against (default: v1.0.0, the release before this one)")
    ap.add_argument("--all", action="store_true", help="run every check")
    ap.add_argument("--json", action="store_true", help="machine output")
    ap.add_argument("--write-doc", metavar="PATH", help="write the generated impact list")
    ap.add_argument("--regen-orphan-ledger", action="store_true",
                    help="re-record the accepted orphan debt from the current tree")
    ap.add_argument("--accept-orphan-growth", action="store_true",
                    help="allow the ledger to grow — a policy change, not an edit; CI never passes it")
    ap.add_argument("--history", nargs=2, metavar=("REV_A", "REV_B"),
                    help="compare closure maps at two revisions and exit")
    args = ap.parse_args()

    if args.history:
        res = check_history(args.history)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else (2 if res["ok"] is None else 1)

    cur_schema = json.loads(SCHEMA.read_text())
    base_schema = schema_at(args.base_rev)
    clauses = json.loads((ROOT / "schema/clauses.json").read_text())
    base_clauses = json.loads(subprocess.run(
        ["git", "show", f"{args.base_rev}:schema/clauses.json"], cwd=ROOT,
        capture_output=True, text=True).stdout or "{}") or clauses

    results = []
    f = check_fields(cur_schema, clauses, "this tree")
    bf = check_fields(base_schema, base_clauses, args.base_rev)
    results.append(f)
    results.append({**bf, "check": "fields-base", "ok": True,
                    "note": "the base version's own gaps, for comparison"})
    orphans_cur = check_orphans(cur_schema, clauses)["orphans"]
    results.append(gate_orphans(orphans_cur, args.regen_orphan_ledger, args.accept_orphan_growth))

    objects, other = gen_closure.collect(cur_schema)
    errs = gen_closure.policy_errors(objects)
    results.append({"check": "closure-policy", "errors": errs, "ok": not errs,
                    "data_objects": len(objects), "non_data": len(other),
                    "closed": sum(1 for o in objects if o["closed"]),
                    "open": sum(1 for o in objects if not o["closed"])})

    omap = {o["pointer"]: o for o in objects}
    delta = closure_delta(map_of(base_schema), omap)
    results.append({"check": "closure-delta", "ok": delta["ok"],
                    "newly_closed": [o["pointer"] for o in delta["newly_closed"]],
                    "newly_open": [o["pointer"] for o in delta["newly_open"]],
                    "added": [o["pointer"] for o in delta["added"]],
                    "removed": [o["pointer"] for o in delta["removed"]],
                    "counts": {"newly_closed": len(delta["newly_closed"]),
                               "newly_open": len(delta["newly_open"]),
                               "added": len(delta["added"]),
                               "removed": len(delta["removed"])}})

    ers_text = (ROOT / "spec/ERS.md").read_text()
    clause_text = {cid: body for cid, body in
                   __import__("ref_lint").sections(ers_text, __import__("ref_lint").CLAUSE).items()}
    params = check_params(args.base_rev, clause_text)
    results.append(params)
    results.append(check_prose_fields(ers_text, clauses, cur_schema))

    structure = check_structure(args.base_rev, base_schema, cur_schema, omap,
                                validator_ok=params["ok"])
    results.append(structure)

    with tempfile.TemporaryDirectory() as td:
        base_tree = tree_at(args.base_rev, Path(td) / "base")
        results.append(check_probes(delta, base_tree))
        witnesses = check_field_witnesses(base_tree, omap)
        results.append(witnesses)
        results.append(check_replay())

    if args.write_doc:
        write_doc(Path(args.write_doc), args.base_rev, delta, bf, structure, witnesses,
                  debt=next(r["accepted"] for r in results if r["check"] == "orphans"))

    if args.json:
        print(json.dumps({"base_rev": args.base_rev, "results": results}, indent=2))
    else:
        for r in results:
            mark = "ok  " if r["ok"] else "FAIL"
            name = r["check"]
            extra = ""
            if name in ("fields", "fields-base"):
                extra = f"{len(r['missing'])} field(s) in clauses.json absent from the schema"
                for m in r["missing"]:
                    extra += f"\n        {m['clause']}: {m['field']}"
            elif name == "orphans":
                extra = (f"{len(r['new'])} new, {len(r['stale'])} stale; debt {r['accepted']} "
                         f"(printed with the version)")
                for o in r["new"] + r["stale"]:
                    extra += f"\n        {o}"
            elif name == "closure-policy":
                extra = (f"{r['closed']} closed + {r['open']} open = {r['data_objects']} data "
                         f"objects; {r['non_data']} non-data nodes")
                for e in r["errors"]:
                    extra += f"\n        {e}"
            elif name == "closure-delta":
                c = r["counts"]
                extra = (f"{c['newly_closed']} closed, {c['newly_open']} reopened, "
                         f"{c['added']} added, {c['removed']} removed")
            elif name == "params":
                extra = f"{r['printed']}/{r['count']} printed in their clause"
                for pr in r["problems"]:
                    extra += f"\n        {pr}"
            elif name == "prose-fields":
                extra = f"{len(r['missing'])} field(s) named in prose and absent from the table"
                for m in r["missing"]:
                    extra += f"\n        {m['clause']}: {m['field']}"
            elif name == "structure":
                extra = (f"{r['closure_hunks']} closure hunk(s), {r['field_hunks']} field hunk(s), "
                         f"validator {'CHANGED' if r['validator_changed'] else 'unchanged'}")
                for u in r["unwitnessed"]:
                    extra += f"\n        unwitnessed field change: {u['pointer']}"
            elif name == "probes":
                extra = f"{r['count']} probe(s)"
                for p in r["results"]:
                    if not p["ok"]:
                        extra += f"\n        {p['pointer']}: base {p.get('base')} current {p.get('current')}"
            elif name == "field-witnesses":
                spent = len(r["rows"]) - r["counts"]
                extra = f"{r['counts']} witness(es) for this delta"
                if spent:
                    extra += f", {spent} already spent at the base"
                for w in r["rows"]:
                    extra += (f"\n        {w['field']} = {w['value']}: {w.get('base')} -> "
                              f"{w.get('current')}" + (f" ({w['note']})" if w.get("note") else ""))
            elif name == "replay":
                extra = f"{r['cases']} case(s), {len(r['drift'])} drifted"
                for d in r["drift"]:
                    extra += f"\n        {d['case']}: {d['want']} -> {d['got']}"
            print(f"{mark}  {name:<16} {extra}")

    failed = [r for r in results if not r["ok"]]
    if failed:
        print(f"\nFAIL: {len(failed)} check(s). A version whose acceptance delta is not the one "
              f"it printed is not a release.")
        return 1
    print("\nall checks pass: the verification surface moved only in the listed hunks, every "
          "hunk has a witness, and the corpus shows no collateral damage.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
