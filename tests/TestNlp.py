# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test parsing of strings that are phrases
"""

import datetime
import unittest

import parsedatetime as pdt
from parsedatetime.context import pdtContext

from . import utils


class test(unittest.TestCase):
    # a special compare function for nlp returned data

    @utils.assertEqualWithComparator
    def assertExpectedResult(self, result, check, dateOnly=False):
        target = result
        value = check

        if target is None and value is None:
            return True

        if (target is None and value is not None) or (
            target is not None and value is None
        ):
            return False

        if len(target) != len(value):
            return False

        for i in range(0, len(target)):
            target_date = target[i][0]
            value_date = value[i][0]

            if (
                target_date.year != value_date.year
                or target_date.month != value_date.month
                or target_date.day != value_date.day
                or target_date.hour != value_date.hour
                or target_date.minute != value_date.minute
            ):
                return False
            if target[i][1] != value[i][1]:
                return False
            if target[i][2] != value[i][2]:
                return False
            if target[i][3] != value[i][3]:
                return False
            if target[i][4] != value[i][4]:
                return False

        return True

    def setUp(self):
        self.cal = pdt.Calendar()
        (
            self.yr,
            self.mth,
            self.dy,
            self.hr,
            self.mn,
            self.sec,
            self.wd,
            self.yd,
            self.isdst,
        ) = utils.FIXED_NOW.timetuple()

    def testLongPhrase(self):
        # note: these tests do not need to be as dynamic as the others because
        #       this is still based on the parse() function, so all tests of
        #       the actual processing of the datetime value returned are
        #       applicable to this. Here we are concerned with ensuring the
        #       correct portions of text and their positions are extracted and
        #       processed.
        start = datetime.datetime(2013, 8, 1, 21, 25, 0).timetuple()
        target = (
            (
                datetime.datetime(2013, 8, 5, 20, 0),
                pdtContext(
                    pdtContext.ACU_MONTH | pdtContext.ACU_DAY | pdtContext.ACU_HOUR
                ),
                17,
                37,
                "At 8PM on August 5th",
            ),
            (
                datetime.datetime(2013, 8, 9, 21, 0),
                pdtContext(pdtContext.ACU_DAY | pdtContext.ACU_HOUR),
                72,
                90,
                "next Friday at 9PM",
            ),
            (
                datetime.datetime(2013, 8, 1, 21, 30, 0),
                pdtContext(pdtContext.ACU_MIN),
                120,
                132,
                "in 5 minutes",
            ),
            (
                datetime.datetime(2013, 8, 8, 9, 0),
                pdtContext(pdtContext.ACU_WEEK),
                173,
                182,
                "next week",
            ),
        )

        # positive testing
        self.assertExpectedResult(
            self.cal.nlp(
                "I'm so excited!! At 8PM on August 5th i'm going to fly to "
                "Florida. Then next Friday at 9PM i'm going to Dog n Bone! "
                "And in 5 minutes I'm going to eat some food! Talk to you "
                "next week.",
                start,
            ),
            target,
        )

        target = datetime.datetime(self.yr, self.mth, self.dy, 17, 0, 0).timetuple()

    def testQuotes(self):
        # quotes should not interfere with datetime language recognition
        start = datetime.datetime(2013, 8, 1, 21, 25, 0).timetuple()
        target = self.cal.nlp(
            "I'm so excited!! At '8PM on August 5th' i'm going to fly to "
            "Florida. Then 'next Friday at 9PM' i'm going to Dog n Bone! "
            "And in '5 minutes' I'm going to eat some food! Talk to you "
            '"next week"',
            start,
        )

        self.assertEqual(target[0][4], "At '8PM on August 5th")
        self.assertEqual(target[1][4], "next Friday at 9PM")
        self.assertEqual(target[2][4], "in '5 minutes")
        self.assertEqual(target[3][4], "next week")

    def testPrefixes(self):
        # nlp has special handling for on/in/at prefixes
        start = datetime.datetime(2013, 8, 1, 21, 25, 0).timetuple()

        target = self.cal.nlp("Buy a balloon on Monday", start)
        self.assertEqual(target[0][4], "on Monday")

        target = self.cal.nlp("Buy a balloon at noon", start)
        self.assertEqual(target[0][4], "at noon")

        target = self.cal.nlp("Buy a balloon in a month", start)
        self.assertEqual(target[0][4], "in a month")

        # Should no longer pull "on" off the end of balloon
        target = self.cal.nlp("Buy a balloon Monday", start)
        self.assertEqual(target[0][4], "Monday")

    def testTrailingCurrentModifier(self):
        start = datetime.datetime(2013, 8, 1, 21, 25, 0).timetuple()
        for text in (
            "Remind me in 5 minutes this could be broken",
            "Remind me in 5 minutes this",
            "Remind me in 5 minutes end of this",
            "Remind me in 5 minutes this could happen tomorrow",
        ):
            with self.subTest(text=text):
                result = self.cal.nlp(text, start)
                self.assertEqual(result[0][0], datetime.datetime(2013, 8, 1, 21, 30))
                self.assertEqual(result[0][2:], (10, 22, "in 5 minutes"))
                self.assertEqual(result[0][1], pdtContext(pdtContext.ACU_MIN))
        self.assertEqual(result[1][4], "tomorrow")

    def testTrailingCurrentModifierLocales(self):
        start = datetime.datetime(2013, 8, 1, 21, 25, 0).timetuple()
        for locale, text in (
            ("fr_FR", "5 minutes ce texte"),
            ("de_DE", "5 minuten dieser Text"),
            ("nl_NL", "5 minuten deze tekst"),
        ):
            with self.subTest(locale=locale):
                cal = pdt.Calendar(pdt.Constants(localeID=locale, usePyICU=False))
                result = cal.nlp(text, start)
                self.assertEqual(result[0][0], datetime.datetime(2013, 8, 1, 21, 30))
                self.assertEqual(result[0][2:], (0, 9, text[:9]))

    def testCurrentAndTrailingRelativeModifiers(self):
        start = datetime.datetime(2013, 8, 1, 21, 25, 0).timetuple()
        for text in (
            "this morning",
            "this week",
            "5 minutes ago",
            "5 minutes before noon",
            "end of this month",
        ):
            with self.subTest(text=text):
                result = self.cal.nlp(text, start)
                expected, context = self.cal.parseDT(text, sourceTime=start)
                self.assertEqual(result, ((expected, context, 0, len(text), text),))

    def testEndOfPeriodAbbreviations(self):
        start = datetime.datetime(2026, 12, 23, 10, 30)
        eod = datetime.datetime(2026, 12, 23, 17)
        end = datetime.datetime(2026, 12, 31, 9)
        for text, check in (
            ("eod", [(eod, 0, "eod")]),
            ("Send it by EOD, please", [(eod, 11, "EOD")]),
            ("call me at eod", [(eod, 8, "at eod")]),
            ("the bill is due eom", [(end, 16, "eom")]),
            ("the budget is due eoy.", [(end, 18, "eoy")]),
            (
                "eod or tomorrow noon",
                [(eod, 0, "eod"), (datetime.datetime(2026, 12, 24, 12), 7, None)],
            ),
            ("eod tomorrow", [(datetime.datetime(2026, 12, 24, 17), 0, None)]),
            ("2 hours before eod", [(datetime.datetime(2026, 12, 23, 15), 0, None)]),
        ):
            with self.subTest(text=text):
                result = self.cal.nlp(text, start)
                self.assertEqual(
                    [
                        (match[0], match[2], found and match[4])
                        for match, (_, _, found) in zip(
                            result or (), check, strict=True
                        )
                    ],
                    check,
                )

    def testFalsePositives(self):
        # negative testing - no matches should return None
        start = datetime.datetime(2013, 8, 1, 21, 25, 0).timetuple()
        self.assertExpectedResult(
            self.cal.nlp(
                "Next, I'm so excited!! So many things that are going to "
                "happen every week!!",
                start,
            ),
            None,
        )
        self.assertExpectedResult(self.cal.nlp("$300", start), None)
        self.assertExpectedResult(self.cal.nlp("300ml", start), None)
        self.assertExpectedResult(self.cal.nlp("nice ass", start), None)
