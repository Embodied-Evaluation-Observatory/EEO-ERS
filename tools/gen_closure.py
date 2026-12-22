#!/usr/bin/env python3
"""Generate `schema/closure.json` — the closure map of the report schema.

Closure is a rule, not an opinion held at the time the schema was written (ERS-0 §0.7): an
object that enumerates its fields is closed; an object whose contents are named by the
artifact it points at is a namespace and stays open. This script applies that rule and
writes the result. A new object therefore arrives closed, or it arrives on the namespace
list with a reason, and an object that is neither is an error rather than a default.

**The census universe, defined mechanically.** A *data object* is a node that

1. declares `properties`, and
2. is reachable in instance space (`instance_path` is a path, not `None`), and
3. is not inside an `if` / `then` / `else` branch.

Everything else that declares `properties` is a **non-data node**: a conditional fragment
that constrains an object declared elsewhere, or the object branch of a `oneOf`. Non-data
nodes are listed and counted separately, because counting them as objects is how a census
of "35 objects" and a census of "37 objects" both end up looking right.

**Why the distinction is not pedantic.** `additionalProperties: false` on a parent does not
see properties introduced in a `then` branch — a schema can declare a field the closed
parent will never allow, and nothing errors. The non-data list is what makes that shape
visible, and ERS-0 §0.7 states the rule that keeps it from arising.

    python3 tools/gen_closure.py            # rewrite schema/closure.json
    python3 tools/gen_closure.py --check    # exit 1 if the file is stale
    python3 tools/gen_closure.py --list     # human list on stdout, no write

The pointers matter: `scripts[]` is a heterogeneous array whose item is either a string or
a `{path, sha256}` object, and only the object branch has fields to close. Written as a path
it is ambiguous — "scripts[1]" reads as element index 1 — and written as a pointer it is
not: `/properties/artifacts/properties/headline_recompute/properties/scripts/items/oneOf/1`.
Identity is the pointer; the human name is an annotation.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "schema/ers-report.schema.json"
OUT = ROOT / "schema/closure.json"
VERSION = ROOT / "VERSION"

# Data objects whose contents are declared by the artifact they name: a namespace, not a
# field set. Open by rule, and named here so the rule has an exception list rather than a
# memory. Keyed by schema pointer.
NAMESPACES = {
    "/properties/annotation": "namespace: keys are named by the annotation protocol the report "
                              "prints (ERS-7), not by this schema",
    "/properties/attestations/items": "namespace: an attestation is a signed statement in the "
                                      "signer's own format (ERS-3)",
    "/properties/clusters/items": "namespace: one row of the released per-cluster table, whose "
                                  "extra keys are columns of that table (ERS-4)",
}

NAV = {"properties", "items", "additionalProperties", "if", "then", "else", "not",
       "oneOf", "anyOf", "allOf", "contains", "prefixItems"}


def instance_path(sparts: list[str]) -> list | None:
    """Schema pointer segments -> instance path, or None when the node is not instance data.

    A `oneOf` branch is not reachable by path: the instance is the array element, and which
    branch applies depends on the element's shape. A probe cannot be generated for one, and
    the map says so rather than guessing.
    """
    out: list = []
    i = 0
    while i < len(sparts):
        seg = sparts[i]
        if seg == "properties":
            out.append(sparts[i + 1])
            i += 2
            continue
        if seg == "items":
            out.append(0)
            i += 1
            continue
        return None
    return out


def human(sparts: list[str]) -> str:
    out = []
    i = 0
    branch = None
    while i < len(sparts):
        seg = sparts[i]
        if seg == "properties":
            out.append(sparts[i + 1])
            i += 2
            continue
        if seg == "items":
            if out:
                out[-1] += "[]"
            i += 1
            continue
        if seg in ("oneOf", "anyOf", "allOf"):
            branch = f"{seg}/{sparts[i + 1]}"
            i += 2
            continue
        i += 1
    name = ".".join(out) or "(root)"
    if branch:
        name += f" → {branch} branch"
    return name


def clause_of(node: dict, inherited: str | None) -> str | None:
    desc = node.get("description") or node.get("comment") or ""
    if "x-ers-clause:" in desc:
        return desc.split("x-ers-clause:", 1)[1].strip().split()[0].rstrip(".")
    return inherited


def collect(schema: dict, root_clause: str = "ERS-10") -> tuple[list[dict], list[dict]]:
    """(data objects, non-data nodes). Every open data object carries its reason."""
    objects: list[dict] = []
    other: list[dict] = []

    def walk(node, sparts: list[str], clause: str | None):
        if isinstance(node, dict):
            here = clause_of(node, clause)
            if "properties" in node:
                pointer = "".join(f"/{s}" for s in sparts) or "/"
                conditional = any(seg in sparts for seg in ("if", "then", "else"))
                ip = instance_path(sparts)
                if conditional:
                    other.append({"pointer": pointer, "name": human(sparts), "clause": here,
                                  "role": "conditional",
                                  "reason": "constrains an object declared elsewhere; not "
                                            "instance data, so not an object and not counted"})
                else:
                    is_ns = pointer in NAMESPACES
                    closed = node.get("additionalProperties") is False
                    # A `oneOf` branch is still instance data — the element may be this object —
                    # it simply has no fixed instance path, so it is counted as an object and no
                    # probe is generated for it.
                    kind = "namespace" if is_ns else ("union-branch" if ip is None else "object")
                    objects.append({
                        "pointer": pointer,
                        "name": human(sparts),
                        "clause": here,
                        "kind": kind,
                        "closed": closed,
                        "instance_path": ip,
                        "reason": NAMESPACES.get(pointer) if is_ns else
                                  ("closed: enumerates its fields" if closed else None),
                        "probe": None if ip is None else "instance path",
                    })
            for key, val in node.items():
                if key == "properties" and isinstance(val, dict):
                    for pk, pv in val.items():
                        walk(pv, sparts + ["properties", pk], here)
                elif key in NAV:
                    if isinstance(val, list):
                        for j, item in enumerate(val):
                            walk(item, sparts + [key, str(j)], here)
                    else:
                        walk(val, sparts + [key], here)
                elif isinstance(val, dict) and key.startswith("$"):
                    for dk, dv in val.items():
                        walk(dv, sparts + [key, dk], here)
        elif isinstance(node, list):
            for j, item in enumerate(node):
                walk(item, sparts + [str(j)], clause)

    walk(schema, [], root_clause)
    return objects, other


def policy_errors(objects: list[dict]) -> list[str]:
    errs = []
    for o in objects:
        if o["kind"] == "namespace" and o["closed"]:
            errs.append(f"{o['pointer']} is on the namespace list but sets "
                        f"additionalProperties: false")
        if o["kind"] != "namespace" and not o["closed"]:
            errs.append(f"{o['pointer']} ({o['name']}) enumerates fields and is open — close it "
                        f"or add it to NAMESPACES in tools/gen_closure.py (ERS-0 §0.7)")
        if o["clause"] is None:
            errs.append(f"{o['pointer']} ({o['name']}) names no clause — every object carries "
                        f"x-ers-clause so a rejection can be attributed")
        if not o["closed"] and not o["reason"]:
            errs.append(f"{o['pointer']} ({o['name']}) is open with no reason — every open node "
                        f"states why (ERS-0 §0.7)")
    return errs


def build() -> dict:
    schema = json.loads(SCHEMA.read_text())
    objects, other = collect(schema)
    objects.sort(key=lambda o: o["pointer"])
    other.sort(key=lambda o: o["pointer"])
    data = len(objects)
    closed = sum(1 for o in objects if o["closed"])
    return {
        "standard": "EEO-ERS",
        "version": VERSION.read_text().strip(),
        "policy": "ERS-0 §0.7: an object that enumerates its fields is closed; an object whose "
                  "contents are named by the artifact it points at is a namespace and stays "
                  "open. Identity is the JSON Pointer; the name is an annotation.",
        "census": "data object = declares properties + has an instance path + not inside "
                  "if/then/else. Anything else that declares properties is a non-data node and "
                  "is counted separately — counting the two together is what makes a 35-object "
                  "census and a 37-object census both look right.",
        "counts": {
            "data_objects": data,
            "closed": closed,
            "open": data - closed,
            "namespaces": sum(1 for o in objects if o["kind"] == "namespace"),
            "non_data_nodes": len(other),
        },
        "objects": objects,
        "non_data": other,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="exit 1 if schema/closure.json is stale")
    ap.add_argument("--list", action="store_true", help="print the map, write nothing")
    args = ap.parse_args()

    data = build()
    c = data["counts"]
    errs = policy_errors(data["objects"])
    if c["closed"] + c["open"] != c["data_objects"]:
        errs.append("counts do not add up")
    if errs:
        print("closure policy violated (ERS-0 §0.7):", file=sys.stderr)
        for e in errs:
            print(f"  {e}", file=sys.stderr)
        return 2

    if args.list:
        for o in data["objects"]:
            print(f"{'closed' if o['closed'] else 'open  '}  {o['pointer']:<74} {o['name']}")
        for o in data["non_data"]:
            print(f"n/a     {o['pointer']:<74} {o['name']}  ({o['role']})")
        print(f"\ndata objects {c['data_objects']} = {c['closed']} closed + {c['open']} open "
              f"({c['namespaces']} named namespaces); non-data nodes {c['non_data_nodes']}")
        return 0

    text = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    if args.check:
        if not OUT.exists() or OUT.read_text() != text:
            print("schema/closure.json is stale; run python3 tools/gen_closure.py", file=sys.stderr)
            return 1
        print(f"closure map current: {c['closed']} closed + {c['open']} open = "
              f"{c['data_objects']} data objects; {c['non_data_nodes']} non-data nodes")
        return 0
    OUT.write_text(text)
    print(f"wrote {OUT.relative_to(ROOT)}: {c['closed']} closed + {c['open']} open = "
          f"{c['data_objects']} data objects; {c['non_data_nodes']} non-data nodes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
