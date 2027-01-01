# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test the input length limits that bound parse()/nlp() cost on untrusted text
"""

import time
import unittest

import parsedatetime as pdt

from . import utils


class test(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar()
        self.start = utils.FIXED_NOW.timetuple()

    def testParseAtLimitIsAccepted(self):
        text = ("1.1.1.1.1.1.1.1.1.1 " * 100)[: self.cal.max_parse_length]
        self.cal.parse(text, self.start)

    def testParseOverLimitRaises(self):
        text = "x" * (self.cal.max_parse_length + 1)
        with self.assertRaises(ValueError):
            self.cal.parse(text, self.start)
        with self.assertRaises(ValueError):
            self.cal.parseDT(text, self.start)

    def testNlpOverLimitRaises(self):
        text = "x" * (self.cal.max_nlp_length + 1)
        with self.assertRaises(ValueError):
            self.cal.nlp(text, self.start)

    def testLimitIsConfigurable(self):
        text = "tomorrow " * 200
        with self.assertRaises(ValueError):
            self.cal.parse(text, self.start)
        self.cal.max_parse_length = None
        self.cal.parse(text, self.start)
        self.cal.max_parse_length = 10
        with self.assertRaises(ValueError):
            self.cal.parse("x" * 11, self.start)

    def testWorstCaseInputIsBounded(self):
        # quadratic-time inputs must stay cheap at the default limits
        for text, meth, limit in (
            ("1.1.1.1.1.1.1.1.1.1 " * 500, self.cal.parse, self.cal.max_parse_length),
            ("tomorrow and " * 500, self.cal.nlp, self.cal.max_nlp_length),
        ):
            start = time.time()
            meth(text[:limit], self.start)
            self.assertLess(time.time() - start, 5)

    def testJoinedQuantitiesThatFailToMatchAreFast(self):
        # A quantity glued to the next one, as in "1h30m", was matched through
        # "{units}|{qunits}", and the two lists share words such as "m". A text
        # that failed the closing word boundary, as "1m1m1m...x" does, tried
        # every way of reading each "m", so the time doubled with every quantity
        # (tripled in de_DE and nl_NL, where "m" is listed twice): 22 repeats
        # took 4 s in en_US and 26 took over 25 s. Each word is listed once now.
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
                        began = time.perf_counter()
                        meth(text, self.start)
                        took = time.perf_counter() - began
                        self.assertLess(took, 1, "took %.3fs" % took)

    def testEvalRangesAtLimitIsAccepted(self):
        text = "5pm - 6pm" + " " * (self.cal.max_nlp_length - 9)
        self.assertEqual(len(text), self.cal.max_nlp_length)
        self.cal.evalRanges(text, self.start)

    def testEvalRangesOverLimitRaises(self):
        text = "x" * (self.cal.max_nlp_length + 1)
        with self.assertRaises(ValueError) as caught:
            self.cal.evalRanges(text, self.start)
        self.assertIn("evalRanges input", str(caught.exception))
        self.assertIn("Calendar.max_nlp_length", str(caught.exception))

    def testEvalRangesLimitIsConfigurable(self):
        text = "5pm - 6pm" + " " * 5100
        with self.assertRaises(ValueError):
            self.cal.evalRanges(text, self.start)
        self.cal.max_nlp_length = None
        self.cal.evalRanges(text, self.start)

    def testEvalRangesWorstCaseInputIsBounded(self):
        # a long run of digits on each side of the dash took quadratic time:
        # 16,000 digits took 4 s and 32,000 took 16 s before the limit
        half = self.cal.max_nlp_length // 2 - 1
        start = time.time()
        self.cal.evalRanges("9" * half + "-" + "9" * half, self.start)
        self.assertLess(time.time() - start, 5)

    def testWhitespaceRunAtTheLimitIsFast(self):
        # CRE_DATE3 was tried from every space of a run of whitespace, and it is
        # skipped without a month name. Before, a run of spaces at the limit
        # took 12 s in nlp() and 0.7 s in parse() on 2.8 (GHSA-pr4m-c66j-pfph).
        for meth, limit, seconds in (
            (self.cal.nlp, self.cal.max_nlp_length, 1),
            (self.cal.parse, self.cal.max_parse_length, 0.2),
        ):
            for text in (" " * limit, "a" + " " * (limit - 2) + "b"):
                began = time.perf_counter()
                meth(text, self.start)
                took = time.perf_counter() - began
                self.assertLess(took, seconds, "%s took %.3fs" % (meth.__name__, took))

    def testWhitespaceRunBeforeMonthAtTheLimitIsFast(self):
        # with a month name the pattern still runs: a match may only start at
        # the first space of the run, not at each of them
        for meth, limit, seconds in (
            (self.cal.nlp, self.cal.max_nlp_length, 3),
            (self.cal.parse, self.cal.max_parse_length, 0.3),
        ):
            text = "a" + " " * (limit - 8) + "b june"
            began = time.perf_counter()
            meth(text, self.start)
            took = time.perf_counter() - began
            self.assertLess(took, seconds, "%s took %.3fs" % (meth.__name__, took))
