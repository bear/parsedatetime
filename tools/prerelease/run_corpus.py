# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Run a phrase set through the parsedatetime installed in this interpreter

    python -I run_corpus.py CORPUS.json RESULT.json [--locales]

CORPUS.json is {group: [phrase, ...]} from corpus.py, or with --locales the
locales.json it writes. RESULT.json gets, for every phrase, what parse(),
evalRanges() and nlp() return (or the name of the exception they raise).

The clock is fixed, so the results do not depend on when this runs, and the
interpreter is started with -I so that it uses the installed package and not a
checkout in the current directory.
"""

import datetime
import json
import sys
import time

FIXED = time.mktime((2026, 12, 23, 10, 0, 37, 0, 0, -1))
_localtime = time.localtime
time.localtime = lambda secs=None: _localtime(FIXED if secs is None else secs)
time.time = lambda: FIXED

import parsedatetime as pdt  # noqa: E402

REFERENCE = datetime.datetime(2026, 12, 23, 10, 0)
SOURCE = REFERENCE.timetuple()


def attempt(call):
    try:
        return call()
    except Exception as err:
        return "ERR " + type(err).__name__


def run_one(cal, text):
    def parse():
        value, context = cal.parse(text, SOURCE)
        return [list(value[:9]), context.accuracy]

    def ranges():
        start, end, valid = cal.evalRanges(text, SOURCE)
        return [list(start[:9]), list(end[:9]), valid]

    def nlp():
        found = cal.nlp(text, REFERENCE) or []
        return [
            [str(x) if i != 1 else x.accuracy for i, x in enumerate(m)] for m in found
        ]

    return {"parse": attempt(parse), "ranges": attempt(ranges), "nlp": attempt(nlp)}


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    with open(args[0], encoding="utf-8") as handle:
        corpus = json.load(handle)
    results = {"version": pdt.__version__, "groups": {}}
    if "--locales" in argv:
        for key, entry in corpus.items():
            if entry.get("error"):
                results["groups"][key] = {"": "ERR " + entry["error"]}
                continue
            try:
                ptc = pdt.Constants(key.split("+")[0], usePyICU=entry["icu"])
            except Exception as err:
                results["groups"][key] = {"": "ERR " + type(err).__name__}
                continue
            cal = pdt.Calendar(ptc)
            results["groups"][key] = {t: run_one(cal, t) for t in entry["phrases"]}
    else:
        cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
        for group, texts in corpus.items():
            results["groups"][group] = {t: run_one(cal, t) for t in texts}
    with open(args[1], "w", encoding="utf-8") as handle:
        json.dump(results, handle)
    print(
        "%s: %d phrases"
        % (pdt.__version__, sum(len(g) for g in results["groups"].values()))
    )


if __name__ == "__main__":
    main(sys.argv)
