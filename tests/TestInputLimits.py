# -*- coding: utf-8 -*-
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
        text = ('1.1.1.1.1.1.1.1.1.1 ' * 100)[:self.cal.max_parse_length]
        self.cal.parse(text, self.start)

    def testParseOverLimitRaises(self):
        text = 'x' * (self.cal.max_parse_length + 1)
        with self.assertRaises(ValueError):
            self.cal.parse(text, self.start)
        with self.assertRaises(ValueError):
            self.cal.parseDT(text, self.start)

    def testNlpOverLimitRaises(self):
        text = 'x' * (self.cal.max_nlp_length + 1)
        with self.assertRaises(ValueError):
            self.cal.nlp(text, self.start)

    def testLimitIsConfigurable(self):
        text = 'tomorrow ' * 200
        with self.assertRaises(ValueError):
            self.cal.parse(text, self.start)
        self.cal.max_parse_length = None
        self.cal.parse(text, self.start)
        self.cal.max_parse_length = 10
        with self.assertRaises(ValueError):
            self.cal.parse('x' * 11, self.start)

    def testWorstCaseInputIsBounded(self):
        # quadratic-time inputs must stay cheap at the default limits
        for text, meth, limit in (
                ('1.1.1.1.1.1.1.1.1.1 ' * 500, self.cal.parse,
                 self.cal.max_parse_length),
                ('tomorrow and ' * 500, self.cal.nlp,
                 self.cal.max_nlp_length)):
            start = time.time()
            meth(text[:limit], self.start)
            self.assertLess(time.time() - start, 5)
