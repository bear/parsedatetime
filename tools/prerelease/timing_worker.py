# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Measure parsedatetime in one fresh interpreter. Run by timing.py, not by hand:

    python -I timing_worker.py MODE SAMPLE.json

MODE is "calls" (first use and per-call times) or "limits" (the input-limit
cases). The measurements are printed as one line of JSON. Nothing here uses
pytest, coverage or a fixed clock: it is parsedatetime as a program imports and
calls it, with the default garbage collector and the real clock.
"""

import json
import statistics
import sys
import time
from functools import partial

clock = time.perf_counter

LONG_SENTENCE = (
    "I will meet you next tuesday at 3pm near the office, then again in two "
    "weeks for lunch with the whole team"
)
NAMED_PHRASES = [
    "tomorrow at 5pm",
    "december 25 2026",
    "dec 25 - dec 31",
    "2 hours ago",
    "in 3 days",
    "next friday at noon",
]

# (name, method, function that builds the text for a size, small size, full size)
# The full sizes are the input limits (1,000 characters for parse(), 5,000 for
# nlp()) or the largest that matches the cases in tests/TestInputScaling.py.
LIMIT_CASES = [
    ("nlp spaces", "nlp", lambda n: "a" + " " * n + "b", 1250, 4990),
    ("nlp spaces then month", "nlp", lambda n: "a" + " " * n + "b june", 1250, 4990),
    ("parse spaces", "parse", lambda n: "a" + " " * n + "b", 250, 990),
    ("parse spaces then month", "parse", lambda n: "a" + " " * n + "b june", 250, 990),
    ("parse repeated modifier", "parse", lambda n: "next " * (n // 5), 250, 1000),
    ("nlp repeated modifier", "nlp", lambda n: "next " * (n // 5), 1250, 5000),
    ("nlp repeated durations", "nlp", lambda n: "3 days and " * (n // 11), 1250, 5000),
    ("nlp repeated dates", "nlp", lambda n: "tomorrow and " * (n // 13), 1250, 5000),
    (
        "parse repeated dots",
        "parse",
        lambda n: "1.1.1.1.1.1.1.1.1.1 " * (n // 20),
        250,
        1000,
    ),
]


def best_of(call, rounds, repeat=1):
    """The fastest of `rounds` timings, each the average of `repeat` calls"""
    best = None
    for _ in range(rounds):
        began = clock()
        for _ in range(repeat):
            call()
        took = (clock() - began) / repeat
        best = took if best is None else min(best, took)
    return best


def calls(sample):
    began = clock()
    import parsedatetime as pdt

    imported = clock() - began
    began = clock()
    cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
    cal.parse("tomorrow")
    first_use = clock() - began

    result = {"import_ms": imported * 1e3, "first_use_ms": first_use * 1e3}
    for text in NAMED_PHRASES:
        result["parse: " + text] = best_of(partial(cal.parse, text), 7, 100) * 1e6
    result["nlp: long sentence"] = best_of(lambda: cal.nlp(LONG_SENTENCE), 7, 20) * 1e6
    for method in ("parse", "nlp"):
        call = getattr(cal, method)
        times = [best_of(partial(call, text), 2, 10) for text in sample]
        result["median %s over %d phrases" % (method, len(sample))] = (
            statistics.median(times) * 1e6
        )
    return result


def time_limit(call, make, size, rounds):
    return best_of(lambda: call(make(size)), rounds)


def limits():
    import parsedatetime as pdt

    cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
    result = {}
    for name, method, make, small, full in LIMIT_CASES:
        call = getattr(cal, method)
        call(make(10))  # warm up: compile the patterns first
        quick = time_limit(call, make, small, 3)
        slow = time_limit(call, make, full, 2)
        result[name] = {"small": quick, "full": slow, "sizes": [small, full]}
    return result


def main(argv):
    mode = argv[1]
    if mode == "calls":
        with open(argv[2], encoding="utf-8") as handle:
            data = calls(json.load(handle))
    elif mode == "limits":
        data = limits()
    else:
        sys.exit(__doc__)
    import parsedatetime as pdt

    print(json.dumps({"version": pdt.__version__, "data": data}))


if __name__ == "__main__":
    main(sys.argv)
