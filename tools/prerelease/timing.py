# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Compare how fast two installed versions of parsedatetime are, on this machine

    python timing.py --baseline PYTHON --current PYTHON --corpus DIR --out DIR \\
        [--thresholds FILE] [--waivers FILE] [--rounds N] [--limit-rounds N]

PYTHON is the interpreter of the environment each version is installed in
(`just setup` builds them). Every measurement runs in a fresh `python -I`
process (timing_worker.py): no pytest, no coverage, no fixed clock. The two
versions are measured in turn, alternating which goes first, and the fastest
of the rounds is kept for each, so a busy moment hits both. Nothing is compared
with a timing from another machine.

What is measured:

  first use    import time, and Constants + Calendar + the first parse()
  per call     six named phrases, a long sentence for nlp(), and the median over
               a seeded sample of the corpus for parse() and nlp()
  limits       the input-limit cases (a run of 5,000 spaces, "next" repeated,
               and so on) at full size, and at a quarter of the size so that
               the growth of the time with the size can be told

A measure fails when the current time is more than its threshold times the
baseline time (thresholds.toml), or when a limit case grows faster than linear
by more than the baseline does. A failure is allowed only by an entry in
waivers.toml, which needs a reason; an entry that is not needed is reported.

Exit status: 0 when nothing fails, 1 otherwise.
"""

import argparse
import json
import os
import platform
import random
import subprocess
import sys
from pathlib import Path

import tomllib

HERE = Path(__file__).resolve().parent
FLOOR = 0.0005  # seconds: keeps a growth ratio finite when the small size is tiny
# seconds: a limit case that takes less than this is too quick to compare by ratio
LIMIT_FLOOR = 0.005


def worker(python, mode, sample=None):
    cmd = [python, "-I", str(HERE / "timing_worker.py"), mode]
    if sample:
        cmd.append(str(sample))
    env = dict(os.environ, PYTHONHASHSEED="0")
    done = subprocess.run(cmd, capture_output=True, text=True, env=env)
    if done.returncode:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), done.stderr or done.stdout))
    return json.loads(done.stdout)


def interleaved(rounds, baseline, current, mode, sample=None):
    """Run both sides `rounds` times, alternating the order: [(side, data)]"""
    runs = []
    for number in range(rounds):
        sides = [("baseline", baseline), ("current", current)]
        if number % 2:
            sides.reverse()
        for side, python in sides:
            runs.append((side, worker(python, mode, sample)))
            print("  %s round %d/%d" % (side, number + 1, rounds), file=sys.stderr)
    return runs


def fastest(runs, side):
    """{measure: fastest value over the rounds} for one side of the "calls" runs"""
    best = {}
    for name, result in runs:
        if name != side:
            continue
        for key, value in result["data"].items():
            best[key] = value if key not in best else min(best[key], value)
    return best


def fastest_limits(runs, side):
    best = {}
    for name, result in runs:
        if name != side:
            continue
        for case, entry in result["data"].items():
            old = best.setdefault(case, dict(entry))
            old["small"] = min(old["small"], entry["small"])
            old["full"] = min(old["full"], entry["full"])
    return best


def threshold_for(measure, ratios):
    if measure == "first_use_ms":
        return ratios["first_use"]
    if measure == "import_ms":
        return ratios["import"]
    if measure.startswith("median "):
        return ratios["median"]
    return ratios["phrase"]


def growth(entry):
    return entry["full"] / max(entry["small"], FLOOR)


def judge(rows, waivers):
    """Mark each row ok, FAIL or waived, and return the unused waivers"""
    used = set()
    for row in rows:
        row["status"] = "ok"
        if row["value"] > row["limit"]:
            waiver = waivers.get(row["measure"])
            if waiver and row["value"] <= waiver["max"]:
                row["status"] = "waived"
                used.add(row["measure"])
            else:
                row["status"] = "FAIL"
    return [name for name in waivers if name not in used]


def table(rows):
    print(
        "%-44s %12s %12s %7s %7s  %s"
        % ("measure", "baseline", "current", "value", "limit", "")
    )
    for row in rows:
        print(
            "%-44s %12s %12s %7.2f %7.2f  %s"
            % (
                row["measure"][:44],
                row["base"],
                row["cur"],
                row["value"],
                row["limit"],
                row["status"],
            )
        )


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--current", required=True)
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--thresholds", default=str(HERE / "thresholds.toml"))
    ap.add_argument("--waivers", default=str(HERE / "waivers.toml"))
    ap.add_argument("--rounds", type=int, default=7)
    ap.add_argument("--limit-rounds", type=int, default=3)
    ap.add_argument("--sample", type=int, default=600)
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").unlink(missing_ok=True)
    thresholds = tomllib.loads(Path(args.thresholds).read_text("utf-8"))
    waivers = {}
    if Path(args.waivers).exists():
        for entry in tomllib.loads(Path(args.waivers).read_text("utf-8")).get(
            "waiver", []
        ):
            if (
                not entry.get("reason")
                or not entry.get("measure")
                or "max" not in entry
            ):
                sys.exit("each waiver needs measure, max and reason: %r" % entry)
            waivers[entry["measure"]] = entry

    phrases = [
        p
        for g in json.loads(
            (Path(args.corpus) / "phrases.json").read_text("utf-8")
        ).values()
        for p in g
    ]
    sample = random.Random(1).sample(phrases, args.sample)
    sample_file = out / "sample.json"
    sample_file.write_text(json.dumps(sample), encoding="utf-8")

    load_before = os.getloadavg()[0]
    print("per-call and first-use rounds", file=sys.stderr)
    call_runs = interleaved(
        args.rounds, args.baseline, args.current, "calls", sample_file
    )
    print("input-limit rounds", file=sys.stderr)
    limit_runs = interleaved(args.limit_rounds, args.baseline, args.current, "limits")
    load_after = os.getloadavg()[0]

    base, cur = fastest(call_runs, "baseline"), fastest(call_runs, "current")
    base_limits, cur_limits = (
        fastest_limits(limit_runs, "baseline"),
        fastest_limits(limit_runs, "current"),
    )
    ratios = thresholds["ratio"]
    rows = []
    for measure in cur:
        rows.append(
            {
                "measure": measure,
                "base": "%.2f" % base[measure],
                "cur": "%.2f" % cur[measure],
                "value": cur[measure] / base[measure],
                "limit": threshold_for(measure, ratios),
            }
        )
    for case, entry in cur_limits.items():
        before = base_limits[case]
        rows.append(
            {
                "measure": "limit: " + case,
                "base": "%.4f s" % before["full"],
                "cur": "%.4f s" % entry["full"],
                "value": entry["full"] / max(before["full"], LIMIT_FLOOR),
                "limit": ratios["limit"],
            }
        )
        # the growth of the time when the size is four times larger: about 4
        # for linear, 16 for quadratic. It may be as bad as the baseline's.
        rows.append(
            {
                "measure": "growth: " + case,
                "base": "%.1f" % growth(before),
                "cur": "%.1f" % growth(entry),
                "value": growth(entry),
                "limit": max(
                    thresholds["growth"]["max"],
                    growth(before) * thresholds["growth"]["baseline"],
                ),
            }
        )
    for case, entry in cur_limits.items():
        if entry["full"] > thresholds["sanity_seconds"]:
            rows.append(
                {
                    "measure": "sanity: " + case,
                    "base": "",
                    "cur": "%.1f s" % entry["full"],
                    "value": entry["full"],
                    "limit": thresholds["sanity_seconds"],
                }
            )
    unused = judge(rows, waivers)

    table(rows)
    versions = [call_runs[0][1]["version"], call_runs[1][1]["version"]]
    fingerprint = {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpus": os.cpu_count(),
        "load_before": load_before,
        "load_after": load_after,
        "python": platform.python_version(),
        "versions": versions,
    }
    (out / "timing.json").write_text(
        json.dumps({"fingerprint": fingerprint, "rows": rows}, indent=1),
        encoding="utf-8",
    )
    print(
        "\n%s on %s, %d CPUs, load %.1f then %.1f; baseline %s, current %s"
        % (
            fingerprint["platform"],
            fingerprint["machine"],
            fingerprint["cpus"],
            load_before,
            load_after,
            *versions,
        )
    )
    if max(load_before, load_after) > (os.cpu_count() or 1) * 0.5:
        print("WARNING: the machine was busy; run again before trusting a failure")
    for name in unused:
        print("waiver not needed: %s" % name)
    failures = [r for r in rows if r["status"] == "FAIL"]
    waived = [r for r in rows if r["status"] == "waived"]
    print(
        "%d failures, %d waived, details in %s"
        % (len(failures), len(waived), out / "timing.json")
    )
    (out / "result.json").write_text(
        json.dumps(
            {
                "check": out.name,
                "passed": not failures,
                "failures": len(failures),
                "waived": len(waived),
                "busy": max(load_before, load_after) > (os.cpu_count() or 1) * 0.5,
                "details": "timing.json",
            },
            indent=1,
        ),
        encoding="utf-8",
    )
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
