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
        # 16,001 characters took 2 s and 32,001 took 8 s before the limit; at
        # the limit it takes about 0.2 s
        half = self.cal.max_nlp_length // 2 - 1
        start = time.time()
        self.cal.evalRanges("9" * half + "-" + "9" * half, self.start)
        self.assertLess(time.time() - start, 2)
