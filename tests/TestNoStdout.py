# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Parsing must not write anything to stdout or stderr (a leftover debug print
did in 2.7)
"""

import contextlib
import datetime
import io
import unittest

import parsedatetime as pdt


class test(unittest.TestCase):
    def setUp(self):
        self.start = datetime.datetime(2020, 6, 15, 8, 0, 0)

    def assertSilent(self, func, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            func(*args)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "")

    def testParseIsSilent(self):
        cal = pdt.Calendar()
        for text in (
            "3 hours ago",
            "in 2 days",
            "tomorrow at 5pm",
            "next friday",
            "1 year from now",
            "Mon, 15 Jun 2020",
        ):
            with self.subTest(text=text):
                self.assertSilent(cal.parse, text, self.start)
                self.assertSilent(cal.parseDT, text, self.start)

    def testNlpIsSilent(self):
        cal = pdt.Calendar()
        self.assertSilent(
            lambda: cal.nlp("Remind me in 5 minutes or tomorrow at noon", self.start)
        )

    def testFlagStyleIsSilent(self):
        with self.assertWarns(pdt.pdt20DeprecationWarning) as caught:
            cal = pdt.Calendar(version=pdt.VERSION_FLAG_STYLE)
        self.assertEqual(caught.filename, __file__)
        self.assertSilent(lambda: cal.parse("3 hours ago", self.start))
