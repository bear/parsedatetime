# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Guard how parse()/nlp() cost grows with input length (issue #466)

Each case times the same kind of text at two sizes, one four times the other.
Linear growth gives a ratio near 4 and quadratic growth gives one near 16, so a
ratio above RATIO_LIMIT means the cost is worse than linear. Comparing two
timings from the same run is much less sensitive to a slow or busy machine than
an absolute limit. The faster of several runs is kept: the small size is cheap
and its timing decides the ratio, so it gets more runs than the large one.

Inputs that are still quadratic (repeated matches) cannot pass a ratio test.
They are bounded by an absolute time instead; see assertFasterThan.
"""

import time
import unittest

import parsedatetime as pdt

from . import utils

RATIO_LIMIT = 8
SMALL_ROUNDS = 5
LARGE_ROUNDS = 2
# only keeps the ratio finite: a larger floor hides quadratic growth on a fast
# machine, where the small size takes just a few milliseconds
MIN_SECONDS = 0.0005


class test(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar()
        self.start = utils.FIXED_NOW.timetuple()

    def _best(self, method, text, rounds):
        best = None
        for _ in range(rounds):
            began = time.perf_counter()
            method(text, self.start)
            took = time.perf_counter() - began
            best = took if best is None else min(best, took)
        return best

    def assertScalesLinearly(self, method, make, small):
        large = small * 4
        method(make(10), self.start)  # warm up: compile the patterns first
        fast = self._best(method, make(small), SMALL_ROUNDS)
        slow = self._best(method, make(large), LARGE_ROUNDS)
        ratio = slow / max(fast, MIN_SECONDS)
        self.assertLess(
            ratio,
            RATIO_LIMIT,
            "%s took %.3fs at %d chars and %.3fs at %d chars (ratio %.1f)"
            % (method.__name__, fast, small, slow, large, ratio),
        )

    def testNlpWhitespaceRunBeforeMonth(self):
        self.assertScalesLinearly(self.cal.nlp, lambda n: "a" + " " * n + "b june", 250)

    def testEvalRangesWhitespaceRun(self):
        # RE_RTIMEHMS and RE_RTIMEHMS2 used to start with (\s*|^), so every
        # space in a run retried the pattern (#476).
        self.assertScalesLinearly(
            self.cal.evalRanges, lambda n: "a" + " " * n + "b - c", 1000
        )

    def testTimerngWhitespaceRunsAreLinear(self):
        ptc = self.cal.ptc
        for name, make in (
            ("_cre_rtimehms", lambda n: "a" + " " * n + "b"),
            ("_cre_rtimehms2", lambda n: "a" + " " * n + "b"),
            ("_cre_timerng1", lambda n: "5pm - " + " " * n + "x"),
            ("_cre_timerng2", lambda n: "5:00 - " + " " * n + "x"),
            ("_cre_timerng2", lambda n: "5:00 - 6:00 " + " " * n + "pm"),
            ("_cre_timerng3", lambda n: "5:00 - " + " " * n + "x"),
            ("_cre_timerng4", lambda n: "5:00 - " + " " * n + "x"),
            ("_cre_timerng4", lambda n: "5:00 " + " " * n + "- x"),
        ):
            cre = getattr(ptc, name)
            with self.subTest(pattern=name, sample=make(1)):
                self.assertScalesLinearly(
                    lambda text, _now, c=cre: c.search(text), make, 500
                )

    def assertFasterThan(self, method, text, seconds):
        took = self._best(method, text, 2)
        self.assertLess(
            took,
            seconds,
            "%s took %.3fs on %d characters" % (method.__name__, took, len(text)),
        )

    # Repeated matches: every pass of the parse() and nlp() loops re-scans the
    # rest of the text, so these grow with the square of the length (#466; the
    # restructuring is tracked in #476) and a ratio test cannot pass. They are
    # bounded instead, at about five times the time measured on a busy laptop
    # (shown on each test), which still catches a change that makes them worse.
    # The sizes are the parse() limit and half the nlp() limit.

    def testParseRepeatedModifier(self):
        # 0.18 s
        self.assertFasterThan(self.cal.parse, "next " * 200, 1)

    def testNlpRepeatedModifier(self):
        # 0.63 s
        self.assertFasterThan(self.cal.nlp, "next " * 500, 3)

    def testNlpRepeatedDurations(self):
        # 0.30 s
        self.assertFasterThan(self.cal.nlp, "3 days and " * 227, 1.5)

    def testNlpRepeatedDates(self):
        # 0.21 s
        self.assertFasterThan(self.cal.nlp, "tomorrow and " * 192, 1)

    def testParseRepeatedDots(self):
        # 0.12 s
        self.assertFasterThan(self.cal.parse, "1.1.1.1.1.1.1.1.1.1 " * 50, 0.6)

    def testWhitespaceRunAtTheLimitIsFast(self):
        # CRE_DATE3 is skipped without a month name (#466). Before that, a
        # whitespace run at the limit took 14 s in nlp() and 0.5 s in parse();
        # now it takes about 0.2 s and 0.01 s. What is left grows faster than
        # linearly, but too little for a ratio to tell reliably.
        for meth, limit, seconds in (
            (self.cal.nlp, self.cal.max_nlp_length, 2),
            (self.cal.parse, self.cal.max_parse_length, 0.2),
        ):
            text = "a" + " " * (limit - 2) + "b"
            began = time.perf_counter()
            meth(text, self.start)
            took = time.perf_counter() - began
            self.assertLess(took, seconds, "%s took %.3fs" % (meth.__name__, took))

    def testWhitespaceRunBeforeMonthAtTheLimitIsFast(self):
        # CRE_DATE3 used to be tried from every space of a whitespace run (#466),
        # so nlp() took 20 s on a run of spaces at the limit followed by a month
        # name. Now it takes about 0.02 s, and testNlpWhitespaceRunBeforeMonth checks
        # that it grows linearly; this test keeps the limit itself in check.
        for meth, limit, seconds in (
            (self.cal.nlp, self.cal.max_nlp_length, 3),
            (self.cal.parse, self.cal.max_parse_length, 0.3),
        ):
            text = "a" + " " * (limit - 8) + "b june"
            began = time.perf_counter()
            meth(text, self.start)
            took = time.perf_counter() - began
            self.assertLess(took, seconds, "%s took %.3fs" % (meth.__name__, took))

    def testJoinedQuantitiesThatFailToMatchAreFast(self):
        # A quantity glued to the next one, as in "1h30m", was matched through
        # "{units}|{qunits}", and the two lists share words such as "m". A text
        # that failed the closing word boundary, as "1m1m1m...x" does, tried
        # every way of reading each "m", so the time doubled with every quantity
        # (tripled in de_DE and nl_NL, where "m" is listed twice): 22 repeats
        # took 3.4 s in en_US and 26 took over 25 s. Each word is listed once now.
        for locale in ("en_US", "de_DE", "nl_NL", "fr_FR", "ru_RU", "pt_BR", "es"):
            ptc = pdt.Constants(locale, usePyICU=False)
            cal = pdt.Calendar(ptc)
            words = [w for w in ptc.locale.re_values["qunits"].split("|") if w]
            for word in words:
                for meth, limit in (
                    (cal.parse, cal.max_parse_length),
                    (cal.nlp, cal.max_nlp_length),
                ):
                    one = "1" + word
                    text = one * (limit // len(one) - 1) + "x"
                    with self.subTest(locale=locale, word=word, method=meth.__name__):
                        self.assertFasterThan(meth, text, 1)
