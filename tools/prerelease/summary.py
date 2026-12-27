"""Merge the result of every pre-release check into one summary.

    python summary.py --build DIR [--clear] [--only CHECK,CHECK,...]

The icu-drift check only reports: it passes whatever it finds, and says "skip"
when PyICU is not installed.

Each check writes DIR/<check>/result.json when it finishes. This prints one
line per check, writes DIR/summary.json and exits 1 if any check failed or
did not finish (no result.json: it crashed or never ran). --clear removes the
old results first, so a check that does not run again cannot pass on a result
left from an earlier run.
"""

import argparse
import json
import sys
from pathlib import Path

# the checks, in the order they run; selftests show how much noise the machine adds
CHECKS = ("differential", "timing", "icu-drift", "selftest", "timing-selftest")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--build", required=True)
    ap.add_argument("--clear", action="store_true")
    ap.add_argument("--only", help="the checks that were meant to run, comma separated")
    args = ap.parse_args(argv)
    build = Path(args.build)

    if args.clear:
        for name in CHECKS:
            (build / name / "result.json").unlink(missing_ok=True)
        (build / "summary.json").unlink(missing_ok=True)
        return 0

    checks = args.only.split(",") if args.only else CHECKS
    unknown = [name for name in checks if name not in CHECKS]
    if unknown:
        sys.exit("unknown check: %s" % ", ".join(unknown))
    results = []
    for name in checks:
        path = build / name / "result.json"
        if path.exists():
            results.append(json.loads(path.read_text(encoding="utf-8")))
        else:
            results.append(
                {"check": name, "passed": False, "failures": None, "missing": True}
            )
    (build / "summary.json").write_text(
        json.dumps(
            {"passed": all(r["passed"] for r in results), "checks": results}, indent=1
        ),
        encoding="utf-8",
    )

    print("\n%-16s %-8s %s" % ("check", "result", "failures"))
    for r in results:
        if r.get("missing"):
            note = "no result: the check did not finish"
            status = "MISSING"
        else:
            status = "skip" if r.get("skipped") else "pass" if r["passed"] else "FAIL"
            note = r.get("info") or str(r["failures"])
            if r.get("waived"):
                note += " (%d waived)" % r["waived"]
            if r.get("busy"):
                note += " (machine was busy)"
        print("%-16s %-8s %s" % (r["check"], status, note))
    bad = [r["check"] for r in results if not r["passed"]]
    print("\n%s" % ("all checks passed" if not bad else "failed: " + ", ".join(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
