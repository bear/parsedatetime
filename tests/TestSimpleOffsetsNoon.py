# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Test parsing of 'simple' offsets
"""

import datetime
import unittest

import parsedatetime as pdt
from parsedatetime.context import pdtContext

from . import utils


class test(unittest.TestCase):
    @utils.assertEqualWithComparator
    def assertExpectedResult(self, result, check, **kwargs):
        return utils.compareResultByTimeTuplesAndFlags(result, check, **kwargs)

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

    def testOffsetAfterNoon(self):
        s = datetime.datetime(self.yr, self.mth, self.dy, 10, 0, 0)
        t = datetime.datetime(
            self.yr, self.mth, self.dy, 12, 0, 0
        ) + datetime.timedelta(hours=5)

        start = s.timetuple()
        target = t.timetuple()

        self.assertExpectedResult(
            self.cal.parse("5 hours after 12pm", start),
            (target, pdtContext(pdtContext.ACU_HOUR)),
        )
        self.assertExpectedResult(
            self.cal.parse("five hours after 12pm", start),
            (target, pdtContext(pdtContext.ACU_HOUR)),
        )
        self.assertExpectedResult(
            self.cal.parse("5 hours after 12 pm", start),
            (target, pdtContext(pdtContext.ACU_HOUR)),
        )
        self.assertExpectedResult(
            self.cal.parse("5 hours after 12:00pm", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("5 hours after 12:00 pm", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("5 hours after noon", start),
            (target, pdtContext(pdtContext.ACU_HALFDAY | pdtContext.ACU_HOUR)),
        )
        self.assertExpectedResult(
            self.cal.parse("5 hours from noon", start),
            (target, pdtContext(pdtContext.ACU_HALFDAY | pdtContext.ACU_HOUR)),
        )

    def testOffsetBeforeNoon(self):
        s = utils.FIXED_NOW
        t = datetime.datetime(
            self.yr, self.mth, self.dy, 12, 0, 0
        ) + datetime.timedelta(hours=-5)

        start = s.timetuple()
        target = t.timetuple()

        self.assertExpectedResult(
            self.cal.parse("5 hours before noon", start),
            (target, pdtContext(pdtContext.ACU_HALFDAY | pdtContext.ACU_HOUR)),
        )
        self.assertExpectedResult(
            self.cal.parse("5 hours before 12pm", start),
            (target, pdtContext(pdtContext.ACU_HOUR)),
        )
        self.assertExpectedResult(
            self.cal.parse("five hours before 12pm", start),
            (target, pdtContext(pdtContext.ACU_HOUR)),
        )
        self.assertExpectedResult(
            self.cal.parse("5 hours before 12 pm", start),
            (target, pdtContext(pdtContext.ACU_HOUR)),
        )
        self.assertExpectedResult(
            self.cal.parse("5 hours before 12:00pm", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )
        self.assertExpectedResult(
            self.cal.parse("5 hours before 12:00 pm", start),
            (target, pdtContext(pdtContext.ACU_HOUR | pdtContext.ACU_MIN)),
        )

    def testOffsetBeforeModifiedNoon(self):
        # A contrived test of two modifiers applied to noon - offset by
        # -5 from the following day (-5 + 24)
        s = utils.FIXED_NOW
        t = datetime.datetime(
            self.yr, self.mth, self.dy, 12, 0, 0
        ) + datetime.timedelta(hours=-5 + 24)

        start = s.timetuple()
        target = t.timetuple()

        self.assertExpectedResult(
            self.cal.parse("5 hours before next noon", start),
            (target, pdtContext(pdtContext.ACU_HALFDAY | pdtContext.ACU_HOUR)),
        )


if __name__ == "__main__":
    unittest.main()
