# ICU and the bundled locales

How parsedatetime uses PyICU, and how differences between ICU and our own
locale data are found and handled. Background: #515.

## What ICU does

- A locale we bundle (`parsedatetime.pdt_locales.locales`) always uses its own
  data, with or without PyICU installed. `Constants()` with no locale is the
  bundled `en_US`.
- A locale we do not bundle, such as `it_IT`, is read from ICU when PyICU is
  installed: month and weekday names, date and time formats, the date order,
  and the spelled-out numbers 0 to 99. The words for "tomorrow", units and
  modifiers are still the English ones, because ICU does not provide them.
- Without PyICU an unbundled locale falls back to `en_US` with a warning.

`get_icu()` builds on the English word lists, so it must not be used for a
bundled locale: that would replace its own words with English ones.

The module PyICU installs is `icu`, not `PyICU`.

## Drift between ICU and the bundled locales

This part describes the process agreed in #515.

ICU follows CLDR, and our data is written by hand, so the two can disagree.
`tools/prerelease/icu_drift.py` compares them for each bundled locale (months
and weekdays, full and short; AM and PM; date and time separators; date order;
numbers 0 to 99, and the relative phrases of ICU's date formatter: "tomorrow",
"next week", "in 3 days", "3 days ago", "in 2 hours"). It reports an ICU name
that none of our alternatives match. For the relative phrases it runs our
parser on ICU's wording and reports a phrase it does not read as what it
means: that says the wording is not read, not that the language is not
supported, because there are usually other ways to say the same.
It does not report alternatives we have that ICU lacks, because those are
deliberate (unaccented spellings, abbreviations). The report does not fail a
run. It prints the ICU version, so that
a difference that appears with no change on our side can be traced to an ICU
upgrade.

Each difference has a stable key, for example `fr_FR:months:janvier`, and is
in one of three states:

- **new**: not waived and not fixed. Only these are shown in the summary.
- **waived**: listed in `tools/prerelease/icu-waivers.toml` with a reason (an issue or pull
  request number, or a one-line reason, for example "ICU has no abbreviation
  we want"). A waiver that no longer matches a difference is reported so it
  can be deleted.
- **fixed**: our data was changed, and the difference is gone.

### Where it is reported

- The weekly run (`just prerelease-weekly`, a CircleCI scheduled pipeline with
  `prerelease-baseline` = `latest` and `prerelease-recipe` =
  `prerelease-weekly`) stores the report as an artifact, like the other
  checks. The schedule itself is created in the CircleCI project settings. Nothing is filed in the issue
  tracker automatically, because that needs a GitHub token stored as a secret.
- A difference that is a real problem in our data gets an ordinary issue,
  filed by hand from the report, with the usual labels and a milestone.
  Structure (date order, separators, AM and PM) is fixed in our data unless
  the reason says why ours is right. A missing or extra name is added or
  waived case by case.
- The first run may find many differences. If so, they are collected in one
  issue for that first batch, and the artifact and the waiver file are used
  after that.

### Who decides

The maintainer decides, in review: a waiver is a pull request to the waiver
file, and merging it is the decision. There is no sign-up and no vote. A
speaker of a bundled language who is willing to review the reports for it is
welcome to say so on the issue; that is an offer, not a duty.

### Before a release

The number of new differences in the pre-release summary should be zero.
Each remaining difference is fixed, waived with a reason, or listed in the
release notes as known. An ICU major version change is reviewed once, as one
batch, and not each week.
