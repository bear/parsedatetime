# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

import datetime
import types
import unittest

import parsedatetime as pdt
from parsedatetime.context import pdtContext
from parsedatetime.pdt_locales import es


def _dotted_es_locale():
    attrs = {k: getattr(es, k) for k in dir(es) if not k.startswith("_")}
    attrs["localeID"] = "es_dotted_test"
    attrs["shortMonths"] = [m + "." for m in es.shortMonths]
    attrs["shortWeekdays"] = [d + "." for d in es.shortWeekdays]
    attrs["re_values"] = es.re_values.copy()
    attrs["MonthOffsets"] = {}
    attrs["WeekdayOffsets"] = {}
    return types.SimpleNamespace(**attrs)


class TestPunctuatedAbbreviations(unittest.TestCase):
    def setUp(self):
        self.start = datetime.datetime(2026, 12, 23, 10, 0, 0)
        self.start_tuple = self.start.timetuple()
        self.cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))

    def test_locale_with_dotted_short_months_and_weekdays(self):
        locale = _dotted_es_locale()
        pdt.pdtLocales[locale.localeID] = locale
        self.addCleanup(pdt.pdtLocales.pop, locale.localeID, None)

        cal = pdt.Calendar(pdt.Constants(locale.localeID, usePyICU=False))
        full_date = pdtContext(
            pdtContext.ACU_YEAR | pdtContext.ACU_MONTH | pdtContext.ACU_DAY
        )

        for phrase in ("3 ene. 2014", "3 ene 2014", "3 ene. de 2014", "3 ene., 2014"):
            with self.subTest(phrase=phrase):
                dt, ctx = cal.parseDT(phrase, self.start)
                self.assertEqual(dt, datetime.datetime(2014, 1, 3, 10, 0))
                self.assertEqual(ctx, full_date)

        # Must not crash when the period is immediately followed by digits.
        dt, ctx = cal.parseDT("3 ene.2014", self.start)
        self.assertTrue(ctx.hasDate)
        self.assertEqual((dt.month, dt.day), (1, 3))

        # Weekday abbreviations with periods in the locale definition.
        for phrase in ("lun.", "lun"):
            with self.subTest(weekday=phrase):
                dt, ctx = cal.parseDT(phrase, self.start)
                self.assertEqual(dt.date(), datetime.date(2026, 12, 28))
                self.assertEqual(ctx, pdtContext(pdtContext.ACU_DAY))

    def test_parse_date_text_with_abbreviated_month_periods(self):
        cases = [
            ("Jan. 3, 2014", (2014, 1, 3)),
            ("3 Jan. 2014", (2014, 1, 3)),
            ("3 Jan., 2014", (2014, 1, 3)),
            ("Jan., 2014", (2014, 1, 1)),
            ("Feb. 14", (2027, 2, 14)),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                result = self.cal.parseDateText(text, self.start_tuple)
                self.assertEqual(result[:3], expected)

    def test_parse_and_nlp_with_period_before_comma(self):
        full_date = pdtContext(
            pdtContext.ACU_YEAR | pdtContext.ACU_MONTH | pdtContext.ACU_DAY
        )
        dt, ctx = self.cal.parseDT("3 Jan., 2014", self.start)
        self.assertEqual(dt, datetime.datetime(2014, 1, 3, 10, 0))
        self.assertEqual(ctx, full_date)

        dt, ctx = self.cal.parseDT("Jan., 2014", self.start)
        self.assertEqual(dt, datetime.datetime(2014, 1, 1, 10, 0))
        self.assertEqual(ctx, pdtContext(pdtContext.ACU_YEAR | pdtContext.ACU_MONTH))

        matches = self.cal.nlp("Due 3 Jan., 2027.", self.start)
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0][0], datetime.datetime(2027, 1, 3, 10, 0))
        self.assertEqual(matches[0][1], full_date)

    def test_eval_ranges_with_abbreviated_month_periods(self):
        cases = [
            ("Jan. 3 - Jan. 5, 2027", (2027, 1, 3), (2027, 1, 5)),
            ("Jan. 5 - 8, 2027", (2027, 1, 5), (2027, 1, 8)),
            ("3 Jan. - 5 Jan. 2027", (2027, 1, 3), (2027, 1, 5)),
            ("Jan. 3 - Feb. 5, 2027", (2027, 1, 3), (2027, 2, 5)),
            ("25 - 31 Dec.", (2026, 12, 25), (2026, 12, 31)),
        ]
        for text, expected_start, expected_end in cases:
            with self.subTest(text=text):
                start_dt, end_dt, flag = self.cal.evalRanges(text, self.start_tuple)
                self.assertEqual(flag, 1)
                self.assertEqual(start_dt[:3], expected_start)
                self.assertEqual(end_dt[:3], expected_end)

    def test_sentence_ending_period_after_month_is_not_consumed(self):
        matches = self.cal.nlp("Meet in May. Next week", self.start)
        self.assertEqual(len(matches), 2)
        self.assertEqual(matches[0][4], " May")
        self.assertEqual(matches[1][4], "Next week")
