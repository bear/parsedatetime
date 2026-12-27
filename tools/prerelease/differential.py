# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Compare what two installed versions of parsedatetime return for the same phrases

    python differential.py --baseline PYTHON --current PYTHON \\
        --corpus DIR --out DIR [--expected FILE]

PYTHON is the interpreter of the virtual environment each version is installed
in (`just setup` builds them). DIR for --corpus is the output of corpus.py.
Every phrase set is run through both versions at the same time, and every
difference is written to OUT/differences.jsonl.

--expected names a file of differences that are known and intended, one JSON
object per line: {"set": "phrases", "group": "units", "text": "...",
"reason": "#NNN why"}. A difference listed there is counted but does not fail
the run; one that is not listed does. Entries that no longer differ are
reported, so the file does not collect old entries.

Exit status: 0 when every difference is expected, 1 otherwise.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETS = (
    ("phrases", "phrases.json", False),
    ("phrases_upper", "phrases_upper.json", False),
    ("long_texts", "long_texts.json", False),
    ("locales", "locales.json", True),
)
SHOW = 5
FIELDS = ("parse", "ranges", "nlp")


def clip(value, width=100):
    text = value if isinstance(value, str) else json.dumps(value)
    return text if len(text) <= width else text[: width - 3] + "..."


def start(python, corpus, result, locales):
    cmd = [python, "-I", str(HERE / "run_corpus.py"), str(corpus), str(result)]
    if locales:
        cmd.append("--locales")
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def read_expected(path):
    expected = {}
    if path and Path(path).exists():
        for number, line in enumerate(Path(path).read_text("utf-8").splitlines(), 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            entry = json.loads(line)
            if not entry.get("reason"):
                sys.exit(
                    "%s:%d: every expected difference needs a reason" % (path, number)
                )
            expected[(entry["set"], entry["group"], entry["text"])] = entry
    return expected


def compare(name, old, new):
    """Yield (group, text, old result, new result) for each difference"""
    for group in sorted(set(old["groups"]) | set(new["groups"])):
        before = old["groups"].get(group, {})
        after = new["groups"].get(group, {})
        for text in sorted(set(before) | set(after)):
            if before.get(text) != after.get(text):
                yield group, text, before.get(text), after.get(text)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--current", required=True)
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--expected")
    args = ap.parse_args(argv)
    corpus, out = Path(args.corpus), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").unlink(missing_ok=True)
    expected = read_expected(args.expected)

    jobs = []
    for name, filename, locales in SETS:
        for side, python in (("baseline", args.baseline), ("current", args.current)):
            result = out / ("%s.%s.json" % (name, side))
            jobs.append(
                (name, side, result, start(python, corpus / filename, result, locales))
            )
    for name, side, result, proc in jobs:
        output = proc.communicate()[0].decode().strip()
        if proc.returncode:
            sys.exit("%s on %s failed:\n%s" % (name, side, output))

    unexpected = seen = 0
    differing = set()
    lines = []
    for name, _filename, _locales in SETS:
        old = load(out / ("%s.baseline.json" % name))
        new = load(out / ("%s.current.json" % name))
        diffs = list(compare(name, old, new))
        differing.update((name, d[0], d[1]) for d in diffs)
        total = sum(len(g) for g in new["groups"].values())
        known = [d for d in diffs if (name, d[0], d[1]) in expected]
        seen += len(known)
        unexpected += len(diffs) - len(known)
        print(
            "%-14s %6d phrases  %5d differences  (%d expected)"
            % (name, total, len(diffs), len(known))
        )
        for group, text, before, after in diffs:
            known_one = (name, group, text) in expected
            lines.append(
                json.dumps(
                    {
                        "set": name,
                        "group": group,
                        "text": text,
                        "expected": known_one,
                        "baseline": before,
                        "current": after,
                    }
                )
            )
        shown = [d for d in diffs if (name, d[0], d[1]) not in expected][:SHOW]
        for group, text, before, after in shown:
            print("    [%s] %s" % (group, clip(repr(text), 90)))
            for field in FIELDS:
                if not isinstance(before, dict) or not isinstance(after, dict):
                    print("        baseline %s\n        current  %s" % (before, after))
                    break
                if before[field] != after[field]:
                    print("        %-6s baseline %s" % (field, clip(before[field])))
                    print("        %-6s current  %s" % ("", clip(after[field])))
    candidates = [
        json.dumps(
            {"set": d["set"], "group": d["group"], "text": d["text"], "reason": ""}
        )
        for d in map(json.loads, lines)
        if not d["expected"]
    ]
    (out / "expected-candidates.jsonl").write_text(
        "\n".join(candidates) + ("\n" if candidates else ""), encoding="utf-8"
    )
    (out / "differences.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    versions = [
        load(out / ("phrases.%s.json" % s))["version"] for s in ("baseline", "current")
    ]
    print("baseline %s, current %s" % tuple(versions))
    stale = [key for key in expected if key not in differing]
    for key in stale:
        print("expected difference no longer differs: %s / %s / %r" % key)
    print(
        "%d unexpected differences, %d expected, details in %s"
        % (unexpected, seen, out / "differences.jsonl")
    )
    (out / "result.json").write_text(
        json.dumps(
            {
                "check": out.name,
                "passed": not unexpected,
                "failures": unexpected,
                "expected": seen,
                "stale": len(stale),
                "details": "differences.jsonl",
            },
            indent=1,
        ),
        encoding="utf-8",
    )
    return 1 if unexpected else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
