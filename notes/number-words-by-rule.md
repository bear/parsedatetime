# Number words by rule (a design note, not built)

Written 2026-12-27 while looking at the first ICU drift run (#530). Nothing
here is implemented. It records what we looked at and what we would try first.

## The problem

The ICU drift check found that `de_DE`, `es`, `nl_NL` and `pt_BR` have no
native number words (they carry the English ones), and `fr_FR` and `ru_RU`
miss the compound forms above 20: 553 differences in all (#523 to #529).
Those locales read "in 2 tagen" but not "in zwei tagen".

Adding the words the obvious way, as entries in `locale.numbers`, has a cost.
The number pattern (`RE_NUMBER` and the units patterns that embed it) is an
alternation of every word in `numbers`:
`self.locale.re_values["numbers"] = _re_alternation(self.locale.numbers)`.
English stays compact because `_re_alternation` writes shared continuations
once ("twenty" to "ninety" each followed by "one" to "nine"). Compound
languages share almost nothing ("einundzwanzig", "eenentwintig", "veintiuno"),
so a list of 100 words per locale makes the patterns larger. That costs first
use (#476) and every search. #412 already shows the cost of more number words
(first use about 1.12 times, `nlp()` about 1.04 times).

## Not worth it: rewrite the text first

Replacing number words with digits before parsing looks simple, and is not:

- `nlp()` returns the start and end of each match in the original text, so
  every replacement shifts later positions, and a position map is needed.
- Several number words are also articles: de "ein", fr "un", pt "um", en "a".
  Rewriting "ein Tag" or "the one" before the patterns see it changes what
  they match. English handles this inside the patterns, with boundaries and
  context.
- A pass over the text runs on every `parse()` and `nlp()` call, with or
  without a number word.

## What to try first: a rule in the pattern, and a converter

- Locale data keeps a small table: units, teens, tens, "hundred" (about 30
  words, not 100).
- Each locale writes its compound as a pattern, for example German
  `(?:{units}und)?{tens}`; Dutch the same with "en"; Spanish "veinti" plus a
  unit and "treinta y uno"; French and Portuguese with hyphens or "e"; Russian
  "tens unit".
- A converter turns a matched word into its number. It replaces the
  `self.ptc.numbers[quantity]` lookup in `_quantityToReal()` and the table
  lookups in `_convertUnitAsWords()`.
- The rule pattern is built only when a locale that has one is used, so the
  other locales (and `en_US`) pay nothing, and no text is rewritten.

## Before building it

- Add a number-word phrase set for the non-English locales to
  `tools/prerelease/corpus.py`, so `just timing` and `just differential`
  measure first use and per-call time per locale.
- Prototype `de_DE` first: the most rule-like compounds, and a reviewer
  (naslouby-salahe, #523).
- Check all 100 ICU spellings against the converter in a test.

## What it changes in the drift check

`icu_drift.py` asks whether the ICU spelling of a number is a key in
`ours.numbers`. With rules it must run each ICU word through the locale's
converter and compare the value, or it reports differences that are not
there. Change it in the same pull request as the first locale.

## Open questions

- Is the converter a method on the locale data (each `pdt_locales/*.py`
  gets a function), or a table of rules interpreted in one place?
- Does `_convertUnitAsWords()` (used for "one hundred twenty days", #412) take
  the same converter, so English could move to it later?
- Where do the locale's article words ("ein", "un") stay: only in the
  patterns that already treat them as "1"?
