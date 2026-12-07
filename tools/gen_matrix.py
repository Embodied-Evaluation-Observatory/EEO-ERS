#!/usr/bin/env python3
"""Generate spec/matrix.md from schema/clauses.json.

The matrix is derived, never hand-edited: a clause that is added to clauses.json
appears in the table on the next run, and a rung whose obligation changes in the
JSON changes in the document. This is the same discipline the standard asks of
reports (ERS-5): the artifact is produced, not typed twice.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SYM = {"required": "●", "rowset": "●", "floor": "◐", "conditional": "○"}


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
                sym += " conditional"
            elif state == "rowset":
                sym += " " + c.get("artifact_set", {}).get(r, "")
            cells.append(sym)
        out.append(f"| **{c['id']}** | {c['requirement']} | {c['title']} | {c['verification']} | "
                   + " | ".join(cells) + " |")
    out.append("")
    out.append("**Legend.** ● required in full (at Rung A-/A the artifact set is the one "
               "ERS-4 names for that rung) · ◐ required in the floor form of "
               "`spec/rungs.md` §4 (print `k` and `[k, N]`, never a point value) · "
               "○ applies only when the release makes the corresponding claim.\n")
    out.append("**How to read it.** A row says what a report must do; a column says what a "
               "release's artifacts allow. The matrix is not a ranking: Rung A is more "
               "auditable, not better, and `deff` depends on `J` and on the cluster "
               "definition before it depends on the benchmark.\n")
    out.append("**Vertical reading is the useful one.** A benchmark that can only reach "
               "Rung C still owes ERS-1, 3, 5, 8, 9 and 10, and six of the ten clauses need "
               "no per-cell data at all — four are declarable or attestable and two ask only "
               "for `k` and a count. That is why the floor form exists.\n")
    (ROOT / "spec/matrix.md").write_text("\n".join(out))
    print(f"wrote spec/matrix.md ({len(clauses['clauses'])} clauses × {len(rungs)} rungs)")


if __name__ == "__main__":
    main()
