# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

from .base import *  # noqa

# don't use an unicode string
uses24 = False

clockHour = englishClockHour
clockHourFormat = "%s:00"
re_values = re_values.copy()
re_values["nlptime"] = rf"{clockHour}(?:\s*(?:{re_values['meridian']})(?!\w))?"
