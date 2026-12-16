#!/usr/bin/env python3
"""Write the fixture counts from the fixtures themselves, never from prose.

The counts in `registry.md` and `README.md` are the ones a reader uses to decide
whether the validator is exercised at all, so they drifted once already (nine
golden cases became eleven integer cases and the prose kept the nine). This
script is the only writer: it reads `tests/golden/expected.json`, runs the grid
arithmetic test, and rewrites the numbers between markers in place.

    python3 tools/gen_counts.py            # rewrite markers + COUNTS.json
    python3 tools/gen_counts.py --check    # exit 1 if any number is stale

Markers are HTML comments so they are invisible in the rendered markdown:

    <!--counts:golden-->9<!--/counts:golden-->
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [ROOT / "registry.md", ROOT / "README.md"]
COUNTS = ROOT / "COUNTS.json"


def golden_counts():
    expected = json.loads((ROOT / "tests/golden/expected.json").read_text())
    verdicts = [v["verdict"] for v in expected.values()]
    return {
        "golden": len(verdicts),
        "accepted": sum(1 for v in verdicts if v == "ACCEPTED"),
        "rejected": sum(1 for v in verdicts if v == "REJECTED"),
    }


def grid_counts():
    r = subprocess.run([sys.executable, str(ROOT / "tests/test_grid_arithmetic.py")],
                       capture_output=True, text=True, cwd=ROOT)
    m = re.search(r"PASS: (\d+) cases", r.stdout + r.stderr)
    if not m:
        raise SystemExit("gen_counts: could not read the case count from tests/test_grid_arithmetic.py\n"
                         + (r.stdout + r.stderr)[-400:])
    return {"grid": int(m.group(1)), "grid_pass": r.returncode == 0}


def sub_marker(text, key, value):
    pat = re.compile(r"(<!--counts:%s-->)(.*?)(<!--/counts:%s-->)" % (key, key), re.S)
    return pat.sub(lambda m: m.group(1) + str(value) + m.group(3), text)


def main():
    check = "--check" in sys.argv
    counts = {**golden_counts(), **grid_counts()}
    stale = []

    for f in FILES:
        if not f.exists():
            continue
        text = f.read_text()
        new = text
        for key in ("golden", "accepted", "rejected", "grid"):
            new = sub_marker(new, key, counts[key])
        if new != text:
            stale.append(f.name)
            if not check:
                f.write_text(new)

    old = json.loads(COUNTS.read_text()) if COUNTS.exists() else None
    if old != counts:
        stale.append("COUNTS.json")
        if not check:
            COUNTS.write_text(json.dumps(counts, indent=2) + "\n")

    if check:
        if stale:
            print("FAIL: counts are stale in " + ", ".join(stale)
                  + "\n      run python3 tools/gen_counts.py")
            return 1
        print("counts match the fixtures (%d golden: %d accepted, %d rejected; %d grid cases)"
              % (counts["golden"], counts["accepted"], counts["rejected"], counts["grid"]))
        return 0

    print("wrote counts: %d golden (%d accepted, %d rejected), %d grid cases -> %s"
          % (counts["golden"], counts["accepted"], counts["rejected"], counts["grid"],
             ", ".join(sorted(set(stale))) or "already current"))
    return 0


if __name__ == "__main__":
    sys.exit(main())