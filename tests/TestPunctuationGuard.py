# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
parse() and nlp() only run their period and quote substitutions on text that
has a period or a quote in it (issue #461). parse() must read text with one the
same as text where those marks were already replaced by spaces, and nlp() must
keep returning what it did before the substitutions were skipped.
"""

import re
import unittest

import parsedatetime as pdt

from . import utils

TEXTS = (
    "tomorrow. at 5pm",
    "meet me tomorrow. then lunch",
    "'tomorrow' at noon",
    '"next friday" works',
    'see you "tomorrow"',
    "see you tomorrow' at 5pm",
    "the 'day after tomorrow' at 3pm",
    "dec. 25 at 5 p.m. sharp",
    "5 p.m. tomorrow",
    "it's tomorrow at noon",
    "rock 'n' roll on friday",
    "'",
    '"',
    ".",
    ". tomorrow",
    "tomorrow .",
    "x'y tomorrow",
    'a "b" c tomorrow "d"',
    "monday. tuesday. wednesday.",
    "3 days ago.\nnext week.",
)


def cleaned(text):
    text = re.sub(r"(\w)(\.)(\s)", r"\1 \3", text)
    text = re.sub(r'(\w)([\'"])(\s|$)', r"\1 \3", text)
    return re.sub(r'(\s|^)([\'"])(\w)', r"\1 \3", text)


class test(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar(pdt.Constants("en_US", usePyICU=False))
        self.start = utils.FIXED_NOW.timetuple()

    def testParseReadsPunctuatedTextAsCleanedText(self):
        for text in TEXTS:
            with self.subTest(text=text):
                got = self.cal.parse(text, self.start)
                want = self.cal.parse(cleaned(text), self.start)
                self.assertEqual(got[0][:9], want[0][:9])
                self.assertEqual(got[1].accuracy, want[1].accuracy)

    def testNlpResultsWithPunctuation(self):
        # what nlp() returned for these before the substitutions were skipped
        # on text without a period or a quote
        wanted = {
            "meet me tomorrow. at 5pm": [
                ("2024-06-13 09:00:00", 8, 8, 16, "tomorrow"),
                ("2024-06-12 17:00:00", 32, 18, 24, "at 5pm"),
            ],
            "'tomorrow' at noon": [
                ("2024-06-13 09:00:00", 8, 1, 9, "tomorrow"),
                ("2024-06-12 12:00:00", 16, 11, 18, "at noon"),
            ],
            'see you "tomorrow" or "next friday"': [
                ("2024-06-13 09:00:00", 8, 9, 17, "tomorrow"),
                ("2024-06-21 09:00:00", 8, 23, 34, "next friday"),
            ],
            "dec. 25 at 5 p.m. sharp": [
                ("2024-12-25 17:00:00", 42, 0, 17, "dec. 25 at 5 p.m."),
            ],
            "it's tomorrow at noon.\nthen 3 days ago.": [
                ("2024-06-13 12:00:00", 24, 5, 21, "tomorrow at noon"),
                ("2024-06-09 10:30:00", 8, 28, 38, "3 days ago"),
            ],
            "tomorrow' at 5pm": [
                ("2024-06-13 09:00:00", 8, 0, 8, "tomorrow"),
                ("2024-06-12 17:00:00", 32, 10, 16, "at 5pm"),
            ],
        }
        for text, expected in wanted.items():
            with self.subTest(text=text):
                got = [
                    (str(r[0]), r[1].accuracy, r[2], r[3], r[4])
                    for r in self.cal.nlp(text, utils.FIXED_NOW) or []
                ]
                self.assertEqual(got, expected)
