# Pre-release checks

Tools a maintainer runs before a release. They are not part of the test suite
or the sdist, and they do not run in CI on pull requests.

```
just prerelease 2.8        # from the top: compare the working tree with 2.8
```

or, from this directory, `just setup 2.8`, `just differential`, `just timing`, and the self-tests `just selftest` and `just timing-selftest` (both sides the same version: they must pass, and show how noisy this machine is).

Both versions are installed side by side (the baseline from PyPI, the working
tree as a wheel, both with PyICU if it can be built) and every check runs on
both, on this machine, in the same run. Numbers from another machine are never
used as a baseline.

| file | what it does |
| --- | --- |
| `corpus.py` | writes the phrase sets: about 48,000 phrases, the same upper-cased, 6,000 long texts, and per-locale phrases |
| `run_corpus.py` | runs one phrase set through the parsedatetime installed in one interpreter |
| `differential.py` | runs every set through both versions and lists each difference |
| `expected-differences.jsonl` | differences that are known and intended, each with a reason |
| `timing.py`, `timing_worker.py` | time both versions on this machine, in fresh `python -I` processes with no pytest or coverage, alternating which goes first and keeping the fastest round of each |
| `icu_drift.py` | compares each bundled locale with ICU (names, separators, date order, AM/PM, spelled-out numbers, ICU's relative phrases such as "tomorrow" and "3 days ago" run through our parser); reports only, see `notes/ICU.md` |
| `icu-waivers.toml` | ICU differences that are accepted, each with a reason |
| `thresholds.toml` | how much slower than the baseline each measure may be (ratios only: no absolute times) |
| `waivers.toml` | slowdowns accepted for a release, each with a reason and an issue number |

`differential.py` fails when a difference is not listed in
`expected-differences.jsonl`. It writes `build/differential/expected-candidates.jsonl`:
copy the lines you accept into `expected-differences.jsonl` and fill in the
`reason` (an issue or pull request number and why).

## Running everything

`just prerelease 2.8` (or `just all 2.8` here) runs every check even when one fails:
the differential, the timing check and the selftest of each. Each check writes
`build/<check>/result.json`, and `summary.py` merges them into `build/summary.json`,
prints one line per check and exits 1 if any check failed or did not finish (a check
that crashed has no result and is reported as MISSING). Old results are cleared first,
so a check that does not run again cannot pass on an earlier result.

## ICU drift and the weekly run

`just icu-drift` needs PyICU (without it the check says "skip"). It never fails: it
writes `build/icu-drift/differences.jsonl`, one line per difference with a key such as
`fr_FR:shortMonths:janv`, and counts the new ones (not in `icu-waivers.toml`) in the
summary. The process for deciding what to do with a difference is in `notes/ICU.md`.

`just prerelease-weekly` (from the top; `just weekly BASELINE` here) runs only the
timing check, the ICU drift check and the timing selftest, against a release or against
`latest` (the newest on PyPI). It is meant for a CircleCI scheduled pipeline with the
pipeline parameters `prerelease-baseline` = `latest` and `prerelease-recipe` =
`prerelease-weekly`.

## Timing

`just timing` measures first use (import, and `Constants` + `Calendar` + the first
`parse()`), six named phrases, a long sentence for `nlp()`, the median over a seeded
sample of 600 corpus phrases for `parse()` and `nlp()`, and the input-limit cases at
their full size (a run of 5,000 spaces, "next" repeated, and so on) and at a quarter
of the size, so that the growth of the time can be told.

It fails when a time is more than its threshold times the baseline's, or when a limit
case grows faster than linear by more than the baseline does. To accept a slowdown for
a release, add a `[[waiver]]` to `waivers.toml` in the release pull request, with the
measure, the new allowed value and a reason: it is then visible in review, and a
waiver that is no longer needed is reported.

Run it on a quiet machine. The report warns when the load average was high, and a
failure on a busy machine should be run again before it is believed. Profiling is for
finding out why a number moved and is never part of a timed run: use
`python -m cProfile` on the same phrases by hand.
