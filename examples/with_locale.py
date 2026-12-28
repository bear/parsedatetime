# -*- coding: utf-8 -*-
# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
Examples of how to use parsedatetime with locale information provided.

Locale information comes from the internal locale classes that are
included with parsedatetime. For a locale that is not included, it can
come from PyICU (if available).
"""

import parsedatetime as pdt

# create an instance of Constants class so we can specify the locale

c = pdt.Constants("en")
p = pdt.Calendar(c)

# print out the values from Constants to show how the locale information
# is being used/stored internally

uses_icu = getattr(c.locale, "icu", None) is not None

values = (c.uses24,                 # 24hr clock?
          c.usesMeridian,           # AM/PM used?
          uses_icu,                 # Did PyICU supply the locale?
          c.meridian,               # list of the am and pm values
          c.am,                     # list of the lowercase and stripped AM string
          c.pm,                     # list of the lowercase and stripped PM string
          c.dateFormats,            # dict of available date format strings
          c.timeFormats,            # dict of available time format strings
          c.timeSep,                # list of time separator, e.g. the ':' in '12:45'
          c.dateSep,                # list of date separator, e.g. the '/' in '11/23/2006'
          c.Months,                 # list of full month names
          c.shortMonths,            # list of the short month names
          c.Weekdays,               # list of the full week day names
          c.localeID                # the locale identifier
          )


print('\n'.join((str(value) for value in values)))


result = p.parse("March 24th")


# create an instance of Constants class and force it not to use PyICU
# and to use the internal Spanish locale class

c = pdt.Constants(localeID="es", usePyICU=False)
p = pdt.Calendar(c)

result = p.parse("Marzo 24")
