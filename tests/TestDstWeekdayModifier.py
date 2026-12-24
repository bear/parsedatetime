import datetime
import time
import unittest
from unittest.mock import patch

import parsedatetime as pdt


class TestDstWeekdayModifier(unittest.TestCase):
    def setUp(self):
        self.cal = pdt.Calendar(pdt.Constants('en_US', usePyICU=False))

    def test_days_before_and_after_weekday_use_wall_clock_delta(self):
        # Simulate a 23-hour spring-forward day inside time.mktime (like America/New_York on 2026-03-08)
        # so this catches elapsed-second drift even on UTC CI runners or Windows.
        real_mktime = time.mktime

        def dst_mktime(st):
            base = real_mktime(st)
            if st[:3] >= (2026, 3, 8):
                return base - 3600
            return base

        with patch('parsedatetime.time.mktime', side_effect=dst_mktime):
            res_before, _ = self.cal.parseDT(
                'one day before monday', datetime.datetime(2026, 3, 7, 12, 0)
            )
            res_after, _ = self.cal.parseDT(
                '3 days after friday', datetime.datetime(2026, 3, 5, 12, 0)
            )

        self.assertEqual(res_before, datetime.datetime(2026, 3, 1, 9, 0))
        self.assertEqual(res_after, datetime.datetime(2026, 3, 9, 9, 0))


if __name__ == '__main__':
    unittest.main()
