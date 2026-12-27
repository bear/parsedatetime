# Pre-release checks

Tools a maintainer runs before a release. They are not part of the test suite
or the sdist, and they do not run in CI on pull requests.

```
just prerelease 2.8        # from the top: compare the working tree with 2.8
```

or, from this directory, `just setup 2.8`, `just differential`, `just selftest`.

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

`differential.py` fails when a difference is not listed in
`expected-differences.jsonl`. It writes `build/differential/expected-candidates.jsonl`:
copy the lines you accept into `expected-differences.jsonl` and fill in the
`reason` (an issue or pull request number and why).
