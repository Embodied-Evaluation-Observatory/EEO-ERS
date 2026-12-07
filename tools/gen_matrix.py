#!/usr/bin/env python3
"""Generate spec/matrix.md from schema/clauses.json.

The matrix is derived, never hand-edited: a clause that is added to clauses.json
appears in the table on the next run, and a rung whose obligation changes in the
JSON changes in the document. The counts in the prose are derived too — the
earlier draft of this file hard-coded "six of the ten" beside a matrix that
showed eight, which is exactly the kind of drift the matrix exists to prevent.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SYM = {"required": "●", "rowset": "●", "floor": "◐", "conditional": "○"}


def applicable_at(clauses, rung):
    """Clauses a release at this rung must meet in full or in floor form."""
    return [c["id"] for c in clauses if c["rungs"][rung] != "conditional"]


def main() -> None:
    clauses = json.loads((ROOT / "schema/clauses.json").read_text())
    rungs = clauses["rungs"]
    out = []
    out.append("# Clause × rung matrix\n")
    out.append(f"**Version** EEO-ERS {clauses['version']} · **Status** {clauses['status']} · "
               "**Normative**\n")
    out.append("Generated from `schema/clauses.json` by `tools/gen_matrix.py`; do not edit by "
               "hand.\n")
    out.append("| Clause | Requirement | Title | Verification | " + " | ".join(f"Rung {r}" for r in rungs) + " |")
    out.append("|" + "---|" * (4 + len(rungs)))
    for c in clauses["clauses"]:
        cells = []
        for r in rungs:
            state = c["rungs"][r]
            sym = SYM[state]
            if state == "floor":
                sym += " floor form"
            elif state == "conditional":
                sym += " " + c.get("conditional_note", "if the corresponding claim is made")
            elif state == "rowset":
                sym += " " + c.get("artifact_set", {}).get(r, "")
            cells.append(sym)
        out.append(f"| **{c['id']}** | {c['requirement']} | {c['title']} | {c['verification']} | "
                   + " | ".join(cells) + " |")

    c_app = applicable_at(clauses["clauses"], "C")
    c_cond = [c["id"] for c in clauses["clauses"] if c["rungs"]["C"] == "conditional"]
    verified = [c["id"] for c in clauses["clauses"] if c["verification"] == "verified"]
    attested = [c["id"] for c in clauses["clauses"] if c["verification"] == "attested"]
    declared = [c["id"] for c in clauses["clauses"] if c["verification"] == "declared"]
    nums = {f"ERS-{i}": str(i) for i in range(1, 11)}

    out.append("")
    out.append("**Legend.** ● required in full (where ERS-4 names an artifact set for the rung, "
               "that set) · ◐ required in the floor form of `spec/rungs.md` §4 (print `k` and "
               "`[k, N]`, never a point value) · ○ conditional, and the cell says on what: "
               + "; ".join(f"**{c['id']}** " + c.get("conditional_note", "") for c in clauses["clauses"]
                           if c["rungs"]["C"] == "conditional") + ".\n")
    out.append("**How to read it.** A row says what a report must do; a column says what a "
               "release's artifacts allow. The matrix is not a ranking: Rung A is more "
               "auditable, not better, and `deff` depends on `J` and on the cluster "
               "definition before it depends on the benchmark.\n")
    listed = ", ".join(c_app[:-1]) + " and " + c_app[-1]
    out.append(f"**Vertical reading is the useful one.** A benchmark that can only reach Rung C "
               f"still owes {listed}: {len(c_app)} of the {len(clauses['clauses'])} clauses "
               f"apply in full or in floor form, {len(c_cond)} are conditional "
               f"({', '.join(c_cond)}), and none of the {len(c_app)} needs a per-cell row from "
               f"the release. By state: {len(verified)} verified ({', '.join(verified)}), "
               f"{len(attested)} attested ({', '.join(attested)}), {len(declared)} declared "
               f"({', '.join(declared)}). That is why the floor form exists: a release with "
               f"nothing but a success rate, a cluster count and a trial count still has "
               f"{len(c_app)} obligations it can meet.\n")
    import sys
    dest = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else ROOT / "spec/matrix.md"
    dest.write_text("\n".join(out))
    print(f"wrote {dest.relative_to(ROOT) if dest.is_relative_to(ROOT) else dest} ({len(clauses['clauses'])} clauses × {len(rungs)} rungs; "
          f"{len(c_app)} applicable at C, {len(c_cond)} conditional)")


if __name__ == "__main__":
    main()
