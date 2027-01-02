#
# vim: sw=2 ts=2 sts=2
#
# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""parsedatetime

Parse human-readable date/time text.
"""

import calendar
import contextlib
import datetime
import email.utils
import functools
import logging
import re
import threading
import time
import warnings

from .context import pdtContext, pdtContextStack
from .pdt_locales import get_icu, load_locale
from .pdt_locales import locales as _locales
from .warns import pdt20DeprecationWarning

__author__ = "Mike Taylor"
__email__ = "bear@bear.im"
__version__ = "2.9.dev0"
__url__ = "https://github.com/bear/parsedatetime"
__download_url__ = "https://pypi.python.org/pypi/parsedatetime"
__description__ = "Parse human-readable date/time text."


debug = False
pdtLocales = dict([(x, load_locale(x)) for x in _locales])


# Copied from feedparser.py
# Universal Feedparser
# Copyright (c) 2002-2006, Mark Pilgrim, All rights reserved.
# Originally a def inside of _parse_date_w3dtf()
def _re_trie(words):
    """Return a regex that matches any of C{words}, preferring the longest.

    Words sharing a prefix are merged, so a long list such as "twenty one",
    "twenty-one", "twenty two", ... compiles to a short pattern that is much
    cheaper to search than one alternative per word.  At every point the
    longer word is tried before the shorter one, as in a list sorted longest
    first.
    """
    trie = {}
    for word in words:
        node = trie
        for char in word:
            node = node.setdefault(char, {})
        node[""] = True  # a word ends here

    def emit(node):
        # letters that continue in exactly the same way share one character
        # class, so "twenty one" and "twenty-one" need no second tail
        tails = {}
        for char, child in sorted(node.items()):
            if char != "":
                tails.setdefault(emit(child), []).append(char)
        branches = [
            (
                re.escape(chars[0])
                if len(chars) == 1
                else "[" + "".join(re.escape(c) for c in chars) + "]"
            )
            + tail
            for tail, chars in tails.items()
        ]
        if not branches:
            return ""
        body = branches[0] if len(branches) == 1 else "(?:" + "|".join(branches) + ")"
        # a word that ends here and also continues: try the continuation first
        return "(?:" + body + ")?" if "" in node else body

    return emit(trie)


def _shared_tails(words):
    """Find the words that are followed by the same set of continuations.

    "twenty one", "twenty-one", "thirty one" ... are a word ("twenty") plus a
    separator and a smaller word.  Return C{(heads, tails)} for the group of
    words that share the largest tail set, or C{None} if no tail set is shared
    by at least two words and has at least four tails.
    """
    tails = {}
    for word in words:
        match = re.match(r"([^ -]+)([ -].+)", word)
        if match and match.group(1) in words:
            tails.setdefault(match.group(1), set()).add(match.group(2))
    groups = {}
    for head, tail in tails.items():
        groups.setdefault(frozenset(tail), []).append(head)
    groups = {t: h for t, h in groups.items() if len(t) >= 4 and len(h) >= 2}
    if not groups:
        return None
    best = max(groups.items(), key=lambda item: len(item[0]) * len(item[1]))
    return sorted(best[1]), sorted(best[0])


@functools.lru_cache(maxsize=64)
def _re_alternation_of(words):
    words = tuple(sorted(words))
    shared = _shared_tails(words)
    if shared is None:
        return _re_trie(words)
    heads, tails = shared
    covered = set(heads) | {head + tail for head in heads for tail in tails}
    rest = [word for word in words if word not in covered]
    # a word of the rest that starts with a head would be tried after the
    # head here but before it in the plain pattern: keep the plain pattern
    if any(word.startswith(head) for word in rest for head in heads):
        return _re_trie(words)
    # one branch for each first letter, as in the plain pattern, so a search can
    # skip a branch on its first letter; within a letter the heads (with their
    # continuations) come before the other words, which is the longest first
    # order the plain pattern has
    tail = _re_trie(tails)
    branches = []
    for first in sorted({word[0] for word in (*heads, *rest)}):
        parts = []
        head_ends = [head[1:] for head in heads if head[0] == first]
        if head_ends:
            parts.append("%s(?:%s)?" % (_re_trie(head_ends), tail))
        rest_ends = [word[1:] for word in rest if word[0] == first]
        if rest_ends:
            parts.append(_re_trie(rest_ends))
        body = parts[0] if len(parts) == 1 else "(?:" + "|".join(parts) + ")"
        branches.append(re.escape(first) + body)
    return "(?:" + "|".join(branches) + ")"


def _re_alternation(words):
    """Return a regex that matches any of C{words}, preferring the longest.

    It matches what L{_re_trie} does, but a group of words that share all of
    their continuations, such as "twenty" to "ninety" each followed by "one" to
    "nine", writes those continuations once for each first letter instead of
    once for each word.  The result is cached: the same word list gives the
    same pattern every time a L{Constants} is made.
    """
    # a set is cheaper to make than a sorted list, which only a new pattern needs
    return _re_alternation_of(frozenset(words))


@functools.lru_cache(maxsize=256)
def _re_join(words):
    """Return a regex that matches any of C{words}, in the given order.

    The result is cached, as each L{Constants} joins the same locale words.
    """
    return "|".join(re.escape(i) for i in words)


@functools.lru_cache(maxsize=256)
def _locale_words(localeData):
    """
    If localeData is defined as ["mon|mnd", 'tu|tues'...] then this
    function splits those definitions on |

    The result is cached, as each L{Constants} splits the same locale words.
    """
    adjusted = []
    for d in localeData:
        parts = d.split("|") if "|" in d else [d]
        for part in parts:
            part = part.rstrip(".")
            if part and part not in adjusted:
                adjusted.append(part)
    return tuple(adjusted)


@functools.lru_cache(maxsize=256)
def _locale_offsets(localeData, indexStart):
    """
    Number the words of localeData from indexStart, splitting "mon|mnd"
    entries on |. The result is cached and must not be changed.
    """
    offsets = {}
    o = indexStart
    for key in localeData:
        parts = key.split("|") if "|" in key else [key]
        for k in parts:
            k = k.rstrip(".")
            if k:
                offsets[k] = o
        o += 1
    return offsets


def _number_words_pattern(locale):
    """
    Return a regex that matches the number words of C{locale}.
    """
    # shared prefixes are merged and the longer word is tried first, so "twenty
    # five" is not read as "twenty"
    if not locale.number_compounds:
        return _re_alternation(locale.numbers)
    # The cost of compiling this grows with its length, so each list of words is
    # in it only once. A number may end after its hundreds or its tens: that is
    # the end of a word, which the check of the first letter keeps from matching
    # where no number has been read.
    words = [word for word, value in locale.numbers.items() if value < 20]
    # most words of a text do not start like a number: check that first
    letters = "".join(sorted({word[0] for word in locale.numbers}))
    return r"(?=[{}])(?:{}(?:[\s-]|\b))?(?:{})(?:{}|(?<=\w)\b)".format(
        letters,
        locale.number_hundreds,
        locale.number_compounds,
        _re_alternation(words),
    )


_ORDINAL_DATE = r"\d{4}-\d{3}"
_BASIC_DATE = r"[0-9]{8}"


def _ordinal_date(year, day):
    """Return the calendar date for a one-based day within the given year."""
    if year == 0 or not 1 <= day <= 365 + calendar.isleap(year):
        return None
    date = datetime.date(year, 1, 1) + datetime.timedelta(days=day - 1)
    return date.year, date.month, date.day


def _extract_date(m):
    year = int(m.group("year"))
    if m.group("julian"):
        return _ordinal_date(year, int(m.group("julian"))) or (0, 0, 0)
    if year < 100:
        year = 100 * int(time.gmtime()[0] / 100) + int(year)
    if year < 1000:
        return 0, 0, 0
    month = m.group("month")
    day = 1
    if month is None:
        month = 1
    else:
        month = int(month)
        day = m.group("day")
        if day:
            day = int(day)
        else:
            day = 1
    return year, month, day


# Copied from feedparser.py
# Universal Feedparser
# Copyright (c) 2002-2006, Mark Pilgrim, All rights reserved.
# Originally a def inside of _parse_date_w3dtf()
def _extract_time(m):
    if not m:
        return 0, 0, 0
    hours = m.group("hours")
    if not hours:
        return 0, 0, 0
    hours = int(hours)
    minutes = int(m.group("minutes") or 0)
    seconds = m.group("seconds")
    if seconds:
        seconds = seconds.replace(",", ".").split(".", 1)[0]
        seconds = int(seconds)
    else:
        seconds = 0
    return hours, minutes, seconds


def _pop_time_accuracy(m, ctx):
    if not m:
        return
    if m.group("hours"):
        ctx.updateAccuracy(ctx.ACU_HOUR)
    if m.group("minutes"):
        ctx.updateAccuracy(ctx.ACU_MIN)
    if m.group("seconds"):
        ctx.updateAccuracy(ctx.ACU_SEC)


# Copied from feedparser.py
# Universal Feedparser
# Copyright (c) 2002-2006, Mark Pilgrim, All rights reserved.
# Modified to return a tuple instead of mktime
#
# Original comment:
#   W3DTF-style date parsing adapted from PyXML xml.utils.iso8601, written by
#   Drake and licensed under the Python license.  Removed all range checking
#   for month, day, hour, minute, and second, since mktime will normalize
#   these later
def __closure_parse_date_w3dtf():
    # the __extract_date and __extract_time methods were
    # copied-out so they could be used by my code --bear
    def __extract_tzd(m):
        """Return the Time Zone Designator as an offset in seconds from UTC."""
        if not m:
            return 0
        tzd = m.group("tzd")
        if not tzd:
            return 0
        if tzd.upper() == "Z":
            return 0
        hours = int(m.group("tzdhours"))
        minutes = int(m.group("tzdminutes") or 0)
        if minutes >= 60:
            raise ValueError(f"UTC offset minutes must be in 00..59: {tzd}")
        offset = (hours * 60 + minutes) * 60
        if tzd[0] == "+":
            return -offset
        return offset

    def _parse_date_w3dtf(dateString):
        m = __datetime_rx.match(dateString)
        if m is None or m.group() != dateString:
            return
        return _extract_date(m) + _extract_time(m) + (0, 0, 0)

    def _w3dtf_offset(m):
        """Return the offset of the time zone designator in seconds east of
        UTC, or None if there is no designator."""
        if not m or not m.group("tzd"):
            return None
        return -__extract_tzd(m)

    __date_re = (
        r"(?P<year>\d\d\d\d)"
        r"(?:(?P<dsep>-|)"
        r"(?:(?P<julian>\d\d\d)"
        r"|(?P<month>\d\d)(?:(?P=dsep)(?P<day>\d\d))?))?"
    )
    __tzd_re = (
        r"(?P<tzd>[-+](?P<tzdhours>\d\d)(?::?(?P<tzdminutes>\d\d))?"
        r"|Z)"
    )
    # __tzd_rx = re.compile(__tzd_re)
    __time_re = (
        r"(?P<hours>\d\d)(?P<tsep>:|)(?P<minutes>\d\d)"
        r"(?:(?P=tsep)(?P<seconds>\d\d(?:[.,]\d+)?))?(?:%s)?" % __tzd_re
    )
    __datetime_re = "%s(?:T%s)?" % (__date_re, __time_re)
    __datetime_rx = re.compile(__datetime_re, re.IGNORECASE)

    return _parse_date_w3dtf, __datetime_rx, _w3dtf_offset


_parse_date_w3dtf, _W3DTF_RX, _w3dtf_offset = __closure_parse_date_w3dtf()
del __closure_parse_date_w3dtf

# Recognize both date/time forms in prose, without matching a prefix of a
# longer malformed timestamp or an identifier.
_W3DTF_TOKEN_RX = re.compile(
    r"(?<![\w+-])(?=\d{4}(?:-\d{2}-\d{2}T\d{2}:|\d{4}T\d{4}))"
    + _W3DTF_RX.pattern
    + r"(?![\w:+-]|[.,]\d)",
    _W3DTF_RX.flags,
)


def _w3dtf_match(s):
    """
    Match a whole ISO 8601 date and time in basic or extended form, such as
    "20201213T154525Z" or "2020-12-13T15:45:25Z".
    """
    m = _W3DTF_RX.fullmatch(s)
    if m is None or not m.group("hours") or not m.group("day"):
        return None
    if (m.group("dsep"), m.group("tsep")) not in (("-", ":"), ("", "")):
        return None
    return m


def _w3dtf_as_text(s):
    """
    Rewrite a whole date and time in ISO 8601 form, such as
    "2020-12-13T15:45:25Z", as "2020-12-13 15:45:25", which the parser reads
    as a date and a time. The time is kept as written: the zone designator and
    any fraction of a second are dropped. Any other text is returned as it is.
    """
    m = _w3dtf_match(s)
    if m is None:
        return s
    text = "%s-%s-%s %s:%s" % (
        m.group("year"),
        m.group("month"),
        m.group("day"),
        m.group("hours"),
        m.group("minutes"),
    )
    if m.group("seconds"):
        text += ":" + m.group("seconds")[:2]
    return text


# "at 5" at the end of the text, but not "at 5 hours"
_AT_HOUR_RX = re.compile(r"\bat\s+([01]?\d|2[0-3])(?=[.!?]?\s*$)")

# "sun mar  4 07:20:44 2018" (ctime) or "sun 4 mar 07:20:44 am cet 2018" (date)
_CTIME_RX = re.compile(
    r"""(?P<date>(?:[^\W\d_]+\.?,?\s+)?
                                    (?:[^\W\d_]+\.?\s+\d{1,2}|\d{1,2}\s+[^\W\d_]+\.?))
                           \s+(?P<time>\d{1,2}:\d{2}:\d{2}
                                    (?:\s+[ap]m)?(?:\s+[a-z]{3,5})?)
                           \s+(?P<year>\d{4})""",
    re.VERBOSE,
)


def _ctime_as_text(s):
    """
    Move the year of a date and time as written by C's ctime() or the Unix
    date command, such as "sun mar  4 07:20:44 2018", in front of the time.
    After the time it would be read as another time, here 20:18. Any other
    text is returned as it is.
    """
    m = _CTIME_RX.fullmatch(s)
    if m is None:
        return s
    return "%s %s %s" % (m.group("date"), m.group("year"), m.group("time"))


_monthnames = set(
    [
        "jan",
        "feb",
        "mar",
        "apr",
        "may",
        "jun",
        "jul",
        "aug",
        "sep",
        "oct",
        "nov",
        "dec",
        "january",
        "february",
        "march",
        "april",
        "may",
        "june",
        "july",
        "august",
        "september",
        "october",
        "november",
        "december",
    ]
)
_daynames = set(["mon", "tue", "wed", "thu", "fri", "sat", "sun"])


# Copied from feedparser.py
# Universal Feedparser
# Copyright (c) 2002-2006, Mark Pilgrim, All rights reserved.
# Modified to return a tuple instead of mktime
def _parse_date_rfc822(dateString):
    """Parse an RFC822, RFC1123, RFC2822, or asctime-style date"""
    data = dateString.split()
    if data[0][-1] in (",", ".") or data[0].lower() in _daynames:
        del data[0]
    if len(data) == 4:
        s = data[3]
        s = s.split("+", 1)
        if len(s) == 2:
            data[3:] = s
        else:
            data.append("")
        dateString = " ".join(data)
    if len(data) < 5:
        dateString += " 00:00:00 GMT"
    return email.utils.parsedate_tz(dateString)


# rfc822.py defines several time zones, but we define some extra ones.
# 'ET' is equivalent to 'EST', etc.
# _additional_timezones = {'AT': -400, 'ET': -500,
#                          'CT': -600, 'MT': -700,
#                          'PT': -800}
# email.utils._timezones.update(_additional_timezones)

VERSION_FLAG_STYLE = 1
VERSION_CONTEXT_STYLE = 2


def _exact_date_result(date, clock, sourceTime, ctx, accuracy):
    """Only a valid calendar date supplies new date fields and context."""
    if date is None or date[0] > datetime.MAXYEAR:
        return time.localtime() if sourceTime is None else sourceTime

    yr, mth, dy = date
    hr, mn, sec, isdst = clock
    wd, yd = datetime.date(yr, mth, dy).timetuple()[6:8]
    ctx.updateAccuracy(*accuracy)
    ctx.dateWritten = True
    return yr, mth, dy, hr, mn, sec, wd, yd, isdst


class Calendar:
    """
    A collection of routines to input, parse and manipulate date and times.
    The text can either be 'normal' date values or it can be human readable.

    Parsing time grows quadratically with input length, so to bound the cost
    of untrusted input L{parse()} / L{parseDT()} reject text longer than
    C{max_parse_length} characters and L{nlp()} / L{evalRanges()} reject text
    longer than C{max_nlp_length} characters, raising C{ValueError}. Both are plain class
    attributes: set them on the class or on an instance to raise or lower the
    limits, or to C{None} to disable the check.
    """

    max_parse_length = 1000
    max_nlp_length = 5000

    def _check_length(self, text, limit, name, limitName=None):
        if limit is not None and len(text) > limit:
            raise ValueError(
                "%s input is %d characters, exceeding the limit of %d; "
                "see Calendar.max_%s_length"
                % (name, len(text), limit, limitName or name)
            )

    def __init__(self, constants=None, version=VERSION_CONTEXT_STYLE):
        """
        Default constructor for the L{Calendar} class.

        @type  constants: object
        @param constants: Instance of the class L{Constants}
        @type  version:   integer
        @param version:   Default style version of current Calendar instance.
                          Valid value can be 1 (L{VERSION_FLAG_STYLE}) or
                          2 (L{VERSION_CONTEXT_STYLE}). See L{parse()}.

        @rtype:  object
        @return: L{Calendar} instance
        """
        # if a constants reference is not included, use default
        if constants is None:
            self.ptc = Constants()
        else:
            self.ptc = constants

        self.version = version
        if version == VERSION_FLAG_STYLE:
            warnings.warn(
                "Flag style will be deprecated in parsedatetime 2.0. "
                "Instead use the context style by instantiating `Calendar()` "
                "with argument `version=parsedatetime.VERSION_CONTEXT_STYLE`.",
                pdt20DeprecationWarning,
                stacklevel=2,
            )
        self._ctxStack = pdtContextStack()
        # results of the nested parse() calls made during one outer call,
        # kept per thread like the context stack
        self._nested = threading.local()

    @contextlib.contextmanager
    def _parsing(self):
        """
        Mark this thread as being inside L{parse}.
        """
        outer = getattr(self._nested, "parsing", False)
        self._nested.parsing = True
        try:
            yield
        finally:
            self._nested.parsing = outer

    @contextlib.contextmanager
    def context(self):
        ctx = pdtContext()
        self._ctxStack.push(ctx)
        try:
            yield ctx
        finally:
            # always pop, so an exception cannot leave the stack filled
            ctx = self._ctxStack.pop()
        if not self._ctxStack.isEmpty():
            self.currentContext.update(ctx)

    @property
    def currentContext(self):
        return self._ctxStack.last()

    def _convertUnitAsWords(self, unitText):
        """
        Converts text units into their number value.

        @type  unitText: string
        @param unitText: number text to convert

        @rtype:  integer
        @return: numerical value of unitText
        """
        word_list, a, b = re.split(r"[,\s-]+", unitText), 0, 0
        for word in word_list:
            x = self.ptc.small.get(word)
            if x is not None:
                a += x
            elif word == "hundred":
                a *= 100
            else:
                x = self.ptc.magnitude.get(word)
                if x is not None:
                    b += a * x
                    a = 0
                elif word in self.ptc.ignore:
                    pass
                else:
                    raise Exception("Unknown number: " + word)
        return a + b

    def _buildTime(self, source, quantity, modifier, units):
        """
        Take C{quantity}, C{modifier} and C{unit} strings and convert them
        into values. After converting, calculate the time and return the
        adjusted sourceTime.

        @type  source:   time
        @param source:   time to use as the base (or source)
        @type  quantity: string
        @param quantity: quantity string
        @type  modifier: string
        @param modifier: how quantity and units modify the source time
        @type  units:    string
        @param units:    unit of the quantity (i.e. hours, days, months, etc)

        @rtype:  struct_time
        @return: C{struct_time} of the calculated time
        """
        ctx = self.currentContext
        debug and logging.debug(f"_buildTime: [{quantity}][{modifier}][{units}]")

        if source is None:
            source = time.localtime()

        if quantity is None:
            quantity = ""
        else:
            quantity = quantity.strip()

        qty = self._quantityToReal(quantity)

        if modifier in self.ptc.Modifiers:
            qty = qty * self.ptc.Modifiers[modifier]

            if units is None or units == "":
                units = "dy"

        # plurals are handled by regex's (could be a bug tho)

        (yr, mth, dy, hr, mn, sec, _, _, _) = source

        start = datetime.datetime(yr, mth, dy, hr, mn, sec)
        target = start
        # realunit = next((key for key, values in self.ptc.units.items()
        #                  if any(imap(units.__contains__, values))), None)
        realunit = units
        for key, values in self.ptc.units.items():
            if units in values:
                realunit = key
                break

        debug and logging.debug(f"units {units} --> realunit {realunit} (qty={qty})")

        try:
            if realunit in ("years", "months"):
                target = self.inc(start, **{realunit[:-1]: qty})
            elif realunit in ("days", "hours", "minutes", "seconds", "weeks"):
                delta = datetime.timedelta(**{realunit: qty})
                target = start + delta
        except OverflowError:
            # OverflowError is raise when target.year larger than 9999
            pass
        else:
            ctx.updateAccuracy(realunit)

        return target.timetuple()

    def parseDate(self, dateString, sourceTime=None):
        """
        Parse short-form date strings::

            '05/28/2006', '04.21', '20201213' or '2020-347' (day of year)

        @type  dateString: string
        @param dateString: text to convert to a C{datetime}
        @type  sourceTime:     struct_time
        @param sourceTime:     C{struct_time} value to use as the base

        @rtype:  struct_time
        @return: calculated C{struct_time} value of dateString
        """
        if sourceTime is None:
            yr, mth, dy, hr, mn, sec, wd, yd, isdst = time.localtime()
        else:
            yr, mth, dy, hr, mn, sec, wd, yd, isdst = sourceTime

        if re.fullmatch(_ORDINAL_DATE, dateString):
            year, day = map(int, dateString.split("-"))
            date = _ordinal_date(year, day)
            with self.context() as ctx:
                return _exact_date_result(
                    date,
                    (hr, mn, sec, isdst),
                    sourceTime,
                    ctx,
                    (ctx.ACU_YEAR, ctx.ACU_MONTH, ctx.ACU_DAY),
                )

        if re.fullmatch(_BASIC_DATE, dateString):
            try:
                calendar_date = datetime.date(
                    int(dateString[:4]), int(dateString[4:6]), int(dateString[6:])
                )
            except ValueError:
                date = None
            else:
                date = (calendar_date.year, calendar_date.month, calendar_date.day)
            with self.context() as ctx:
                return _exact_date_result(
                    date,
                    (hr, mn, sec, isdst),
                    sourceTime,
                    ctx,
                    (ctx.ACU_YEAR, ctx.ACU_MONTH, ctx.ACU_DAY),
                )

        # values pulled from regex's will be stored here and later
        # assigned to mth, dy, yr based on information from the locale
        # -1 is used as the marker value because we want zero values
        # to be passed thru so they can be flagged as errors later
        v1 = -1
        v2 = -1
        v3 = -1
        accuracy = []

        s = dateString
        m = self.ptc._cre_date2.search(s)
        if m is not None:
            index = m.start()
            v1 = int(s[:index])
            s = s[index + 1 :]

        m = self.ptc._cre_date2.search(s)
        if m is not None:
            index = m.start()
            v2 = int(s[:index])
            v3 = int(s[index + 1 :])
        else:
            v2 = int(s.strip())

        v = [v1, v2, v3]
        d = {"m": mth, "d": dy, "y": yr}

        # yyyy/mm/dd format
        dp_order = self.ptc.dp_order if v1 <= 31 else ["y", "m", "d"]

        for i in range(0, 3):
            n = v[i]
            c = dp_order[i]
            if n >= 0:
                d[c] = n
                accuracy.append(
                    {
                        "m": pdtContext.ACU_MONTH,
                        "d": pdtContext.ACU_DAY,
                        "y": pdtContext.ACU_YEAR,
                    }[c]
                )

        # if the year is not specified and the date has already
        # passed, increment the year
        if v3 == -1 and ((mth > d["m"]) or (mth == d["m"] and dy > d["d"])):
            yr = d["y"] + self.ptc.YearParseStyle
        else:
            yr = d["y"]

        mth = d["m"]
        dy = d["d"]

        # birthday epoch constraint
        if yr < self.ptc.BirthdayEpoch:
            yr += 2000
        elif yr < 100:
            yr += 1900

        # A yearless February 29 only exists in leap years, which can
        # be up to eight years apart (2096 -> 2104), so keep rolling
        # forward until the date exists. An explicit year is left
        # alone so that an invalid one is still rejected below.
        if v3 == -1 and mth == 2 and dy == 29:
            while dy > self.ptc.daysInMonth(mth, yr) and yr < 9992:
                yr += 1

        daysInCurrentMonth = self.ptc.daysInMonth(mth, yr)
        debug and logging.debug(f"parseDate: {yr} {mth} {dy} {daysInCurrentMonth}")

        with self.context() as ctx:
            date = None
            if mth > 0 and mth <= 12 and dy > 0 and dy <= daysInCurrentMonth:
                date = (yr, mth, dy)
            sourceTime = _exact_date_result(
                date, (hr, mn, sec, isdst), sourceTime, ctx, accuracy
            )

        return sourceTime

    def parseDateText(self, dateString, sourceTime=None):
        """
        Parse long-form date strings::

            'May 31st, 2006'
            'Jan 1st'
            'July 2006'

        @type  dateString: string
        @param dateString: text to convert to a datetime
        @type  sourceTime:     struct_time
        @param sourceTime:     C{struct_time} value to use as the base

        @rtype:  struct_time
        @return: calculated C{struct_time} value of dateString
        @raise ValueError: if no long-form date with a recognized month name
                           is found
        """
        if sourceTime is None:
            yr, mth, dy, hr, mn, sec, wd, yd, isdst = time.localtime()
        else:
            yr, mth, dy, hr, mn, sec, wd, yd, isdst = sourceTime

        currentMth = mth
        currentDy = dy
        accuracy = []

        debug and logging.debug(f"parseDateText currentMth {mth} currentDy {dy}")

        s = dateString.lower()
        m = self.ptc._cre_date3.search(s)
        if m is None:
            raise ValueError("dateString must contain a recognized month name")
        mth = m.group("mthname")
        mth = self.ptc.MonthOffsets[mth]
        accuracy.append("month")

        if m.group("day") is not None:
            day = " ".join(m.group("day").split())
            dy = self.ptc.ordinals.get(day) or int(day)
            accuracy.append("day")
        else:
            dy = 1

        if m.group("year") is not None:
            yr = int(m.group("year"))
            accuracy.append("year")

            # birthday epoch constraint
            if yr < self.ptc.BirthdayEpoch:
                yr += 2000
            elif yr < 100:
                yr += 1900

        elif (mth < currentMth) or (mth == currentMth and dy < currentDy):
            # if that day and month have already passed in this year,
            # then increment the year by 1
            yr += self.ptc.YearParseStyle

        if m.group("year") is None and mth == 2 and dy == 29:
            # A yearless February 29 only exists in leap years, which
            # can be up to eight years apart (2096 -> 2104), so keep
            # rolling forward until the date exists. An explicit
            # year is left alone so an invalid one is still rejected.
            while dy > self.ptc.daysInMonth(mth, yr) and yr < 9992:
                yr += 1

        with self.context() as ctx:
            date = None
            if dy > 0 and dy <= self.ptc.daysInMonth(mth, yr):
                date = (yr, mth, dy)
            sourceTime = _exact_date_result(
                date, (hr, mn, sec, isdst), sourceTime, ctx, accuracy
            )

        debug and logging.debug(
            f"parseDateText returned mth {mth} dy {dy} yr {yr} sourceTime {sourceTime}"
        )

        return sourceTime

    def _rangeStartMeridian(self, startStr, endStr):
        """
        Return the meridian for a start time written without one. It is the
        one of the end time, as in "6 - 8am", unless that puts the start after
        the end, as in "10 - 2pm".
        """
        end = self.ptc._cre_timehms2.search(endStr)
        idx = 0 if end.group("meridian").lower() in self.ptc.am else 1
        start = self.ptc._cre_timehms2.search(startStr.strip() + self.ptc.meridian[idx])

        startTime, endTime = (
            (hour % 12, minute, second)
            for hour, minute, second in map(_extract_time, (start, end))
        )
        if startTime > endTime:
            idx = 1 - idx
        return self.ptc.meridian[idx]

    def _numericRangeDates(self, start, end, sourceTime):
        """Supply the missing year in a range like "12/28 - 1/5/2028"."""
        order = self.ptc.dp_order
        if order[-1] != "y" or not all(
            self.ptc._cre_date.fullmatch(date) for date in (start, end)
        ):
            return start, end

        left = self.ptc._cre_date2.split(start)
        right = self.ptc._cre_date2.split(end)
        if len(left) == 2 and len(right) == 3:
            full, short, fields = end, start, left
        elif len(left) == 3 and len(right) == 2:
            full, short, fields = start, end, right
        else:
            return start, end

        # Read the full date first so two-digit years use the usual epoch
        # and a missing year is known before we validate February 29.
        date, ctx = self.parse(full, sourceTime, VERSION_CONTEXT_STYLE)
        if not ctx.dateWritten:
            return start, end
        month = int(fields[order.index("m")])
        sep = self.ptc._cre_date2.search(short).group()
        if short == start:
            year = date[0] - (month > date[1])
            return f"{start}{sep}{year:04d}", end

        year = date[0] + (month < date[1])
        if year > datetime.MAXYEAR:
            return start, end
        return start, f"{end}{sep}{year:04d}"

    def _joinHyphens(self, text, rest):
        """
        Undo the spaces that L{evalRanges()} puts around the hyphens of a date
        such as "2027-01-02" or a weekday such as "terça-feira". C{text} is the
        text without them and C{rest} is what it leaves around the range.
        """
        names = {m.group(): m.group() for m in self.ptc._cre_weekday.finditer(text)}
        patterns = [(self.ptc._cre_date, "{}-{}-{}")]
        if self.ptc._cre_monthname.search(text):
            # "25-dec-27" is read as "25 dec, 27"
            patterns.append((self.ptc._cre_date3, "{} {}, {}"))
        for pattern, joined in patterns:
            for m in pattern.finditer(text):
                parts = m.group("date").split("-")
                # "5-6" may also be a part of a range, so a date needs its year
                if len(parts) == 3:
                    names[m.group("date")] = joined.format(*parts)
        for name, joined in names.items():
            rest = rest.replace(name.replace("-", " - "), joined)
        return rest

    @staticmethod
    def _withRangeYear(value, year):
        """Recompute the weekday and day of year while keeping the clock and DST flag."""
        date = datetime.datetime(year, *value[1:6])
        return time.struct_time(date.timetuple()[:8] + (value[8],))

    def _nextDay(self, sourceTime):
        """
        The same clock time one day later, unless that day is past the end of
        the calendar.
        """
        yr, mth, dy, hr, mn, sec, _, _, isdst = sourceTime
        if (yr, mth, dy) != (datetime.MAXYEAR, 12, 31):
            nextDay = datetime.datetime(yr, mth, dy, hr, mn, sec)
            nextDay += datetime.timedelta(days=1)
            sourceTime = time.struct_time(nextDay.timetuple()[:8] + (isdst,))
        return sourceTime

    def _unhyphenDates(self, s):
        """
        Write the two dates of "2027-01-02 - 2027-01-05" or "2-jan-2027 -
        5-jan-2027" without hyphens, so that the one between them is the only
        one left. Three or more dates in a row are not a range, and a text that
        is too long for L{parse()} is left as it is. Used by L{evalRanges()}.
        """
        numeric = r"(?:\d{4}-\d\d?-\d\d?|\d\d?-\d\d?-(?:\d{4}|\d\d))"
        named = r"\d\d?-[^\W\d_]+-\d{4}"
        # Russian "5-го января" is one day: write it as "5го января"
        suffix = self.ptc.locale.re_values["daysuffix"]
        s = re.sub(rf"(?<=\d)-(?=(?:{suffix})(?<=\w)\b)", "", s)
        dates = s
        for date, sep in ((numeric, "."), (named, " ")):
            dates = re.sub(
                rf"(?<![\w-]){date}\s+-\s+{date}(?P<more>\s+-\s+{date})*(?![\w-])",
                lambda m, sep=sep: (
                    m.group() if m.group("more") else re.sub(r"\b-\b", sep, m.group())
                ),
                dates,
            )
        # evalRanges() puts spaces around the hyphens that are left
        length = len(dates) + 2 * dates.count("-")
        if self.max_parse_length is not None and length > self.max_parse_length:
            return s
        return dates

    def evalRanges(self, datetimeString, sourceTime=None):
        """
        Evaluate the C{datetimeString} text and determine if
        it represents a date or time range.

        If no range is found, the start and the end are the C{sourceTime}, or
        the current local time if none is given, and the flag is 0.

        @type  datetimeString: string
        @param datetimeString: datetime text to evaluate
        @type  sourceTime:     struct_time
        @param sourceTime:     C{struct_time} value to use as the base

        @rtype:  tuple
        @return: tuple of: start datetime, end datetime and the invalid flag
        """
        self._check_length(datetimeString, self.max_nlp_length, "evalRanges", "nlp")
        origSource = sourceTime
        rangeFlag = retFlag = 0
        startStr = endStr = ""

        text = s = self._twelveAsMidnight(datetimeString.strip().lower())

        if self.ptc.rangeSep in s:
            s = self._unhyphenDates(s)
            s = s.replace(self.ptc.rangeSep, " %s " % self.ptc.rangeSep)
            s = s.replace("  ", " ")

        # every range pattern needs the range separator, so look for it first
        m = None
        if self.ptc._cre_rangesep.search(s):
            # "17h - 18h" in French: add the minutes to each side on its own,
            # because the hyphen of "17h30 - 18h" would be read as a minus
            sides = [
                self._clockHoursAsTimes(side) for side in s.split(self.ptc.rangeSep)
            ]
            times = self.ptc.rangeSep.join(sides)
            isTime = self.ptc._cre_rtimehms.search
            if times != s and sum(bool(isTime(side)) for side in sides) > 1:
                s = times

            for cre, rflag in [
                (self.ptc._cre_timerng1, 1),
                (self.ptc._cre_timerng2, 2),
                (self.ptc._cre_timerng4, 7),
                (self.ptc._cre_timerng3, 3),
                (self.ptc._cre_daterng1, 4),
                (self.ptc._cre_daterng2, 5),
                (self.ptc._cre_daterng4, 8),
                (self.ptc._cre_daterng3, 6),
            ]:
                m = cre.search(s)
                if m is not None:
                    rangeFlag = rflag
                    break

        debug and logging.debug(f"evalRanges: rangeFlag = {rangeFlag} [{s}]")

        if m is not None:
            if m.group() != s:
                # capture remaining string
                parseStr = m.group()
                chunk1 = s[: m.start()]
                chunk2 = s[m.end() :]
                s = self._joinHyphens(text, "%s %s" % (chunk1, chunk2))

                t, ctx = self.parse(s, sourceTime, VERSION_CONTEXT_STYLE)

                if ctx.hasDateOrTime:
                    sourceTime = t
            else:
                parseStr = s

        if rangeFlag in (1, 2):
            m = re.search(self.ptc.rangeSep, parseStr)
            startStr = parseStr[: m.start()]
            endStr = parseStr[m.start() + 1 :]
            retFlag = 2

        elif rangeFlag in (3, 7):
            m = re.search(self.ptc.rangeSep, parseStr)
            startStr = parseStr[: m.start()]
            endStr = parseStr[m.start() + 1 :]
            if self.ptc.usesMeridian:
                startStr += self._rangeStartMeridian(startStr, endStr)
            retFlag = 2

        elif rangeFlag == 4:
            m = re.search(self.ptc.rangeSep, parseStr)
            startStr, endStr = self._numericRangeDates(
                parseStr[: m.start()].strip(), parseStr[m.end() :].strip(), sourceTime
            )
            retFlag = 1

        elif rangeFlag in (5, 8):
            m = re.search(self.ptc.rangeSep, parseStr)
            startStr = parseStr[: m.start()].strip()
            endStr = parseStr[m.start() + 1 :].strip()

            endDate = self.ptc._cre_date3.search(endStr)
            endYear = endDate.group("year")

            # In "25 - 31 December", both days use the month on the right.
            if rangeFlag == 8:
                startStr = f"{endDate.group('mthname')} {startStr.rstrip('.')}"

            # Resolve a missing year before parse() validates either day.
            startDate = self.ptc._cre_date3.search(startStr)
            startYear = startDate.group("year")
            months = self.ptc.MonthOffsets
            crossesYear = (
                months[startDate.group("mthname")] > months[endDate.group("mthname")]
            )
            if endYear is not None and startYear is None:
                startStr += f", {int(endYear) - crossesYear:04d}"
            elif startYear is not None and endYear is None:
                endStr += f", {int(startYear) + crossesYear:04d}"

            retFlag = 1

        elif rangeFlag == 6:
            m = re.search(self.ptc.rangeSep, parseStr)

            startStr = parseStr[: m.start()]

            # capturing the month from the start date
            startDate = self.ptc._cre_date3.search(startStr)

            # appending the month name to the end date
            endStr = "%s %s" % (
                startDate.group("mthname"),
                parseStr[(m.start() + 1) :].strip(),
            )

            # The written year belongs to both days of a same-month range.
            startYear = startDate.group("year")
            endYear = self.ptc._cre_date3.search(endStr).group("year")
            if endYear is not None and startYear is None:
                startStr = startStr.strip() + ", " + endYear
            elif startYear is not None and endYear is None:
                endStr += ", " + startYear

            retFlag = 1

        else:
            # if range is not found, return the source time as parse() does
            startDT = endDT = self.parse("", sourceTime)[0]

        if retFlag:
            startDT, sctx = self.parse(startStr, sourceTime, VERSION_CONTEXT_STYLE)
            endDT, ectx = self.parse(endStr, sourceTime, VERSION_CONTEXT_STYLE)

            if not sctx.hasDateOrTime or not ectx.hasDateOrTime:
                startDT = endDT = self.parse("", origSource)[0]
                retFlag = 0

            # A range ending at "24:00" ends on the next day, even when
            # there was no written date or the start is also midnight.
            if retFlag == 2 and ectx.endOfDay:
                endDT = self._nextDay(endDT)

            # In a yearless range, February 29 may have rolled forward
            # several years. Keep that leap day and move the other end
            # before the usual one-year adjustment can clip it to the 28th.
            if retFlag == 1 and not (sctx.accuracy | ectx.accuracy) & sctx.ACU_YEAR:
                crossesYear = startDT[1:3] > endDT[1:3]
                if startDT[1:3] == (2, 29):
                    # The range may still be in progress even though parsing
                    # February 29 alone has advanced to the next leap year.
                    year = endDT[0] - crossesYear
                    if 0 < year < startDT[0] and calendar.isleap(year):
                        startDT = self._withRangeYear(startDT, year)
                    else:
                        endDT = self._withRangeYear(endDT, startDT[0] + crossesYear)
                elif endDT[1:3] == (2, 29):
                    startDT = self._withRangeYear(startDT, endDT[0] - crossesYear)

            if retFlag and startDT[:6] > endDT[:6]:
                if retFlag == 2:
                    # "10pm - 2am" ends the next day
                    endDT = self._nextDay(endDT)
                elif not sctx.accuracy & sctx.ACU_YEAR:
                    # "dec 20 - dec 28" on the 23rd has already started
                    start = datetime.datetime(*startDT[:6])
                    startDT = self.inc(start, year=-self.ptc.YearParseStyle).timetuple()

        return startDT, endDT, retFlag

    def _CalculateDOWDelta(self, wd, wkdy, offset, style, currentDayStyle):
        """
        Based on the C{style} and C{currentDayStyle} determine what
        day-of-week value is to be returned.

        @type  wd:              integer
        @param wd:              day-of-week value for the current day
        @type  wkdy:            integer
        @param wkdy:            day-of-week value for the parsed day
        @type  offset:          integer
        @param offset:          offset direction for any modifiers (-1, 0, 1)
        @type  style:           integer
        @param style:           normally the value
                                set in C{Constants.DOWParseStyle}
        @type  currentDayStyle: integer
        @param currentDayStyle: normally the value
                                set in C{Constants.CurrentDOWParseStyle}

        @rtype:  integer
        @return: calculated day-of-week
        """
        diffBase = wkdy - wd
        origOffset = offset

        if offset == 2:
            # no modifier is present.
            # i.e. string to be parsed is just DOW
            if wkdy * style > wd * style or currentDayStyle and wkdy == wd:
                # wkdy located in current week
                offset = 0
            elif style in (-1, 1):
                # wkdy located in last (-1) or next (1) week
                offset = style
            else:
                # invalid style, or should raise error?
                offset = 0

        # offset = -1 means last week
        # offset = 0 means current week
        # offset = 1 means next week
        diff = diffBase + 7 * offset
        if style == 1 and diff < -7:
            diff += 7
        elif style == -1 and diff > 7:
            diff -= 7

        debug and logging.debug(
            f"wd {wd}, wkdy {wkdy}, offset {origOffset}, style {style}, currentDayStyle {currentDayStyle}"
        )

        return diff

    def _quantityToReal(self, quantity):
        """
        Convert a quantity, either spelled-out or numeric, to a float

        @type    quantity: string
        @param   quantity: quantity to parse to float
        @rtype:  int
        @return: the quantity as an float, defaulting to 0.0
        """
        if not quantity:
            return 1.0

        # A thousands separator ("1,000 days", or "1.000 Tage" where the
        # decimal mark is a comma) is not part of the value.
        decimal_mark = self.ptc.locale.decimal_mark
        thousands_mark = "," if decimal_mark == "." else "."
        if re.fullmatch(
            r"-?\d{1,3}(?:%s\d{3})+(?:%s\d+)?"
            % (re.escape(thousands_mark), re.escape(decimal_mark)),
            quantity.strip(),
        ):
            quantity = quantity.replace(thousands_mark, "")

        try:
            return float(quantity.replace(",", "."))
        except ValueError:
            pass

        return float(self.ptc._numberValue(quantity) or 0)

    # the words for "ago", and what else joins the durations before them
    _ago_joiners = {
        "ago": (),
        "geleden": ("en",),
        "atrás": ("e",),
        "atras": ("e",),
        "назад": ("и",),
    }

    def _evalCompoundDuration(self, s, modifier, sourceTime):
        # Separate quantities written without a space: "1h30m" -> "1h 30m"
        s = self.ptc._cre_qty_joined.sub(
            lambda m: re.sub(r"(?<=[^\W\d_])(?=\d)", " ", m.group()), s
        )

        # Conjunctions joining quantities before the locale's word for "ago".
        joiners = self.ptc.locale.ignore + {"vor": ("und",), **self._ago_joiners}.get(
            modifier, ()
        )

        # Find the uninterrupted run of quantities and units before the modifier.
        patterns = (("units", self.ptc._cre_units), ("qunits", self.ptc._cre_qunits))
        matches = [
            (match, unit) for unit, pattern in patterns for match in pattern.finditer(s)
        ]
        end = len(s)
        duration = []
        for match, unit in sorted(
            matches, key=lambda pair: pair[0].end(), reverse=True
        ):
            if match.end() > end:
                continue
            gap = s[match.end() : end]
            if duration:
                # Quantities may be joined by "and" or a comma.
                gap = "".join(
                    token
                    for token in re.findall(r"\w+|\S", gap)
                    if token not in joiners
                )
            if gap.strip() or self._UnitsTrapped(s, match, unit):
                break

            start = match.start()
            # Leave explicitly signed offsets to the existing modifier path.
            if s[start - 1 : start] in ("-", "+") or s[start] == "-":
                return None
            duration.append((s[start : match.start(unit)], match.group(unit)))
            end = start

        if len(duration) < 2:
            return None

        for quantity, unit in reversed(duration):
            sourceTime = self._buildTime(sourceTime, quantity, modifier, unit)
        if end:
            sourceTime, _ = self.parse(s[:end], sourceTime, VERSION_CONTEXT_STYLE)
        return sourceTime

    def _endOfPeriod(self, unit, target, ctx, sourceTime):
        """
        Move C{target} to the last day of its month or year when the text
        names no day, as in "next month", "march 2028" or "last year". A week
        ends on Friday at 17:00, as in "end of this week".
        """
        yr, mth = target[:2]
        given = ctx.accuracy & ctx.ACU_DATE

        if given == ctx.ACU_WEEK and unit.lower() in self.ptc.Modifiers:
            friday = datetime.datetime(*target[:6]) + datetime.timedelta(
                days=4 - target[6]
            )
            if not ctx.hasTime:
                friday = friday.replace(hour=17, minute=0, second=0)
            return friday.timetuple()

        if given == ctx.ACU_YEAR:
            mth = 12
        elif given not in (ctx.ACU_MONTH, ctx.ACU_YEAR | ctx.ACU_MONTH):
            return target
        elif (
            given == ctx.ACU_MONTH
            and unit.lower() in self.ptc.MonthOffsets
            and mth == sourceTime[1]
        ):
            # "december" on the 23rd is next year's, but this one hasn't ended yet
            yr = sourceTime[0]

        dy = self.ptc.daysInMonth(mth, yr)
        return datetime.datetime(yr, mth, dy, *target[3:6]).timetuple()

    def _inClockTime(self, text, number):
        """
        Test if the C{number} match is part of a time such as "5pm" or "17:00".
        """
        times = [m for m in self.ptc._cre_timehms.finditer(text) if m.group("tsep")]
        if self.ptc.locale.usesMeridian:
            # not the "2 a" of "2 a day"
            for m in self.ptc._cre_timehms2.finditer(text):
                attached = text[m.start("meridian") - 1].isdigit()
                if attached or len(m.group("meridian")) > 1:
                    times.append(m)
        return any(m.start() <= number.start() < m.end() for m in times)

    def _inDate(self, text, number):
        """
        Test if the C{number} match is part of a date such as "May 5" or "5/6".
        """
        # "may 5 minutes ago" has no date
        if self.ptc._cre_units.match(text, number.start()):
            return False
        dates = [m for m in self.ptc._cre_date3.finditer(text) if m.group("mthname")]
        dates += self.ptc._cre_date.finditer(text)
        return any(m.start("date") <= number.start() < m.end("date") for m in dates)

    def _pastAsFrom(self, s):
        """
        Read "past" between a duration and a date or time as "from", as in "5
        minutes past noon". The two words are equally long, so that the
        positions in the text stay the same for L{nlp()}.
        """
        if "past" not in s or self.ptc.localeID not in ("en_US", "en_GB", "en_AU"):
            return s
        durations = (self.ptc._cre_units, self.ptc._cre_qty_joined)
        ends = {m.end() for pattern in durations for m in pattern.finditer(s)}
        return self.ptc._cre_past.sub(
            lambda m: m.group("space") + "from" if m.start() in ends else m.group(), s
        )

    _past_joiners = {"vor": "und", "há": "e", "ha": "e"}

    def _leadingDurations(self, text, joiner):
        """
        Split the durations that C{text} starts with, such as "2 hours and 30
        minutes", from the rest. Returns the (quantity, unit) pairs and the rest.
        """
        durations = []
        while duration := self.ptc._cre_units.match(text):
            quantity = text[: duration.start("units")].strip()
            durations.append((quantity, duration.group("units")))
            text = text[duration.end() :].lstrip()
            if text.startswith(joiner):
                text = text[len(joiner) :].lstrip()
        return durations, text

    def _isBefore(self, modifier, chunk1, chunk2):
        """
        Test if German "vor" means "before", as in "2 Tage vor Freitag", and not
        "ago", as in "vor 2 Tagen": it is between a duration and a date or time.
        """
        if modifier != "vor" or self.ptc._cre_units.match(chunk2.lstrip()):
            return False
        end = len(chunk1.rstrip())
        if all(m.end() != end for m in self.ptc._cre_units.finditer(chunk1)):
            return False
        text = re.sub(r"^\s*(?:de[mnr]\s+)?", "", chunk2)
        return self._startsWithDate(text) or any(
            pattern.match(text)
            for pattern in (
                self.ptc._cre_modifier,
                self.ptc._cre_day,
                self.ptc._cre_weekday,
                self.ptc._cre_time,
                self.ptc._cre_timehms,
            )
        )

    def _startsWithDate(self, text):
        """
        Test if C{text} starts with a date such as "May 1, 2026" or "5/1/2026".
        """
        text = text.strip()
        m = self.ptc._cre_date3.search(text)
        if m is not None and m.group("mthname"):
            return m.start("date") == 0
        m = self.ptc._cre_date.search(text)
        return m is not None and m.start("date") == 0

    def _dayBeforeDuration(self, text, offset, sourceTime):
        """
        Move C{sourceTime} to a day such as "tomorrow" in C{text}, as in
        "tomorrow after 5pm" and "tomorrow 2 hours before noon". Evaluated after
        the time or the duration, the day would set the time to the start of the
        day. Returns the text without the day and the moved time.
        """
        day = self.ptc._cre_day.search(text)
        if day is None:
            return text, sourceTime
        hasDuration = self.ptc._cre_units.search(text, day.end())
        date = self._evalDayStr(day.group(), sourceTime)
        target = datetime.datetime(*date[:3], *sourceTime[3:6])
        if hasDuration and offset < 0 and target.time() == datetime.time.min:
            # "tomorrow 1 hour before midnight" is late on that day, as
            # "friday 1 hour before midnight" is
            target = target + datetime.timedelta(days=1)
        return text[: day.start()] + text[day.end() :], target.timetuple()

    def _evalModifier(self, modifier, chunk1, chunk2, sourceTime):
        """
        Evaluate the C{modifier} string and following text (passed in
        as C{chunk1} and C{chunk2}) and if they match any known modifiers
        calculate the delta and apply it to C{sourceTime}.

        @type  modifier:   string
        @param modifier:   modifier text to apply to sourceTime
        @type  chunk1:     string
        @param chunk1:     text chunk that preceded modifier (if any)
        @type  chunk2:     string
        @param chunk2:     text chunk that followed modifier (if any)
        @type  sourceTime: struct_time
        @param sourceTime: C{struct_time} value to use as the base

        @rtype:  tuple
        @return: tuple of: remaining text and the modified sourceTime
        """
        ctx = self.currentContext
        # CRE_MODIFIER only matches "last day of" before a month or year
        lastDayOf = modifier.startswith("last") and modifier != "last"
        if lastDayOf:
            modifier = "end of"
            ctx.updateAccuracy(ctx.ACU_DAY)
        if modifier.startswith("end"):
            # "end of the" or "end of the month of"
            modifier = "end of"
        if modifier == "past":
            modifier = "last"
        offset = self.ptc.Modifiers[modifier]

        # German "vor 4 Stunden" and Portuguese "há 4 horas" count back from
        # the source clock time.
        if modifier in self._past_joiners and not self._isBefore(
            modifier, chunk1, chunk2
        ):
            joiner = self._past_joiners[modifier] + " "
            durations, chunk2 = self._leadingDurations(chunk2, joiner)
            for quantity, units in durations:
                sourceTime = self._buildTime(sourceTime, quantity, modifier, units)
            return "%s %s" % (chunk1, chunk2), sourceTime

        if sourceTime is not None:
            (yr, mth, dy, hr, mn, sec, wd, yd, isdst) = sourceTime
        else:
            (yr, mth, dy, hr, mn, sec, wd, yd, isdst) = time.localtime()

        if self.ptc.StartTimeFromSourceTime:
            startHour = hr
            startMinute = mn
            startSecond = sec
        else:
            startHour = self.ptc.StartHour
            startMinute = 0
            startSecond = 0

        durations = []
        # these count the durations after them back; the value joins two of them
        german_last = ("letzte", "letzten", "vergangene", "vergangenen")
        german_last += ("vorherige", "vorherigen")
        joiner = {
            **dict.fromkeys(("last", "previous", "prev", "prior"), "and "),
            **dict.fromkeys(("il y a", "y a"), "et "),
            **dict.fromkeys(("laatste", "vorige", "vorig"), "en "),
            **dict.fromkeys(german_last, "und "),
        }.get(modifier)
        if joiner:
            durations, rest = self._leadingDurations(chunk2, joiner)
            # "meetings last an hour" is not about the past, and "last 5
            # minutes before noon" is counted from noon
            if durations and (
                durations[0][0] in ("", "a", "an") or self.ptc._cre_modifier.match(rest)
            ):
                durations = []
            if len(durations) == 1:
                # "last two days" is read as "last 2 days"
                quantity, units = durations[0]
                number = self._quantityToReal(quantity)
                if number.is_integer():
                    chunk2 = f"{int(number)} {units} {rest}".rstrip()

        # capture the units after the modifier and the remaining
        # string after the unit
        m = self.ptc._cre_remaining.search(chunk2)
        if m is not None:
            index = m.start() + 1
            unit = chunk2[: m.start()]
            chunk2 = chunk2[index:]
        else:
            unit = chunk2
            chunk2 = ""

        # In "2 days before Friday, May 1, 2026" the weekday is part of the
        # date, so the quantity applies to that date and not to the weekday.
        relative = offset and modifier not in (
            "ago",
            "next",
            "last",
            "prior",
            "prev",
            "previous",
        )
        if chunk1 and relative and self.ptc._cre_weekday.match(unit):
            if self._startsWithDate(chunk2):
                unit, _, chunk2 = chunk2.lstrip().partition(" ")

        debug and logging.debug(
            f"modifier [{modifier}] chunk1 [{chunk1}] chunk2 [{chunk2}] unit [{unit}]"
        )

        if unit in self.ptc.units["months"]:
            currentDaysInMonth = self.ptc.daysInMonth(mth, yr)
            if offset == 2:
                start = datetime.datetime(
                    yr, mth, dy, startHour, startMinute, startSecond
                )
                target = self.inc(start, month=1)
                # if day is the last day of the month, calculate the last day
                # of the next month
                if dy == currentDaysInMonth:
                    dy = self.ptc.daysInMonth(target.month, target.year)
                    target = target.replace(day=dy)
                sourceTime = target.timetuple()
            else:
                # "this month" on its own is the end of the month
                start = datetime.datetime(
                    yr,
                    mth,
                    1 if offset else currentDaysInMonth,
                    startHour,
                    startMinute,
                    startSecond,
                )
                target = self.inc(start, month=offset)
                # "7th next month", "5th of this month": the day before
                # the modifier
                m = self.ptc._cre_dayofmonth.search(chunk1)
                keepDay = modifier != "end of"
                if m and keepDay and not self.ptc._cre_date3.search(chunk1):
                    ordinal = m.group("ordinal")
                    if ordinal:
                        day = self.ptc.ordinals[" ".join(ordinal.split())]
                    else:
                        day = int(m.group("day"))
                    if day <= self.ptc.daysInMonth(target.month, target.year):
                        target = target.replace(day=day)
                        chunk1 = chunk1[: m.start()]
                        ctx.updateAccuracy(ctx.ACU_DAY)
                sourceTime = target.timetuple()
            ctx.updateAccuracy(ctx.ACU_MONTH)

        elif unit in self.ptc.units["weeks"]:
            if offset == 2:
                start = datetime.datetime(
                    yr, mth, dy, startHour, startMinute, startSecond
                )
                target = start + datetime.timedelta(days=7)
                sourceTime = target.timetuple()
            else:
                start = datetime.datetime(
                    yr, mth, dy, startHour, startMinute, startSecond
                )
                target = start + offset * datetime.timedelta(weeks=1)
                # "Monday next week": the named day within the target week,
                # which starts on Monday
                m = self.ptc._cre_weekday.search(chunk1)
                if offset == 0 and modifier not in (
                    "this",
                    "diese",
                    "dieser",
                    "cette",
                    "deze",
                ):
                    # "end of week" is always the Friday
                    m = None
                elif m is not None:
                    chunk1 = (chunk1[: m.start()] + chunk1[m.end() :]).strip()
                else:
                    # "next week on Monday": only directly after the unit
                    prefix = re.match(r"\s*(?:on\s+)?", chunk2)
                    m = self.ptc._cre_weekday.match(chunk2, prefix.end())
                    if m is not None:
                        chunk2 = chunk2[m.end() :]
                if m is not None:
                    wkdy = self.ptc.WeekdayOffsets[m.group()]
                    target += datetime.timedelta(days=wkdy - wd)
                elif offset == 0:
                    start = datetime.datetime(yr, mth, dy, 17, 0, 0)
                    target = start + datetime.timedelta(days=(4 - wd))
                sourceTime = target.timetuple()
            ctx.updateAccuracy(ctx.ACU_WEEK)

        elif unit in self.ptc.units["days"]:
            if offset == 0:
                if modifier == "end of":
                    remaining, day, matched = self._partialParseEndOfDayDate(
                        f"{chunk1} {chunk2}".strip(), sourceTime
                    )
                    if matched:
                        yr, mth, dy, _, _, _, wd, yd, isdst = day
                        chunk1, chunk2 = remaining, ""
                sourceTime = (yr, mth, dy, 17, 0, 0, wd, yd, isdst)
                ctx.updateAccuracy(ctx.ACU_HALFDAY)
            elif offset == 2:
                start = datetime.datetime(yr, mth, dy, hr, mn, sec)
                target = start + datetime.timedelta(days=1)
                sourceTime = target.timetuple()
            else:
                start = datetime.datetime(
                    yr, mth, dy, startHour, startMinute, startSecond
                )
                target = start + datetime.timedelta(days=offset)
                sourceTime = target.timetuple()
            ctx.updateAccuracy(ctx.ACU_DAY)

        elif unit in self.ptc.units["hours"]:
            if offset == 0:
                sourceTime = (yr, mth, dy, hr, 0, 0, wd, yd, isdst)
            else:
                start = datetime.datetime(yr, mth, dy, hr, 0, 0)
                target = start + datetime.timedelta(hours=offset)
                sourceTime = target.timetuple()
            ctx.updateAccuracy(ctx.ACU_HOUR)

        elif unit in self.ptc.units["years"]:
            if offset == 0:
                sourceTime = datetime.datetime(yr, 12, 31, hr, mn, sec).timetuple()
            elif offset == 2:
                start = datetime.datetime(yr, mth, dy, hr, mn, sec)
                sourceTime = self.inc(start, year=1).timetuple()
            else:
                start = datetime.datetime(yr, 1, 1, startHour, startMinute, startSecond)
                sourceTime = self.inc(start, year=offset).timetuple()
            ctx.updateAccuracy(ctx.ACU_YEAR)

        elif modifier == "eom":
            dy = self.ptc.daysInMonth(mth, yr)
            sourceTime = datetime.datetime(
                yr, mth, dy, startHour, startMinute, startSecond
            ).timetuple()
            ctx.updateAccuracy(ctx.ACU_DAY)

        elif modifier == "eoy":
            sourceTime = datetime.datetime(
                yr, 12, 31, startHour, startMinute, startSecond
            ).timetuple()
            ctx.updateAccuracy(ctx.ACU_MONTH)

        elif self.ptc._cre_weekday.match(unit):
            m = self.ptc._cre_weekday.match(unit)
            debug and logging.debug("CRE_WEEKDAY matched")
            wkdy = m.group()

            if modifier == "eod":
                ctx.updateAccuracy(ctx.ACU_HOUR)
                # Calculate the upcoming weekday
                sourceTime, subctx = self.parse(wkdy, sourceTime, VERSION_CONTEXT_STYLE)
                sTime = self.ptc.getSource(modifier, sourceTime)
                if sTime is not None:
                    sourceTime = sTime
                    ctx.updateAccuracy(ctx.ACU_HALFDAY)
            else:
                # unless one of these modifiers is being applied to the
                # day-of-week, we want to start with target as the day
                # in the current week.
                dowOffset = offset
                # these pick the week, the others count from the weekday
                relativeModifier = modifier not in [
                    "this",
                    "next",
                    "last",
                    "prior",
                    "prev",
                    "previous",
                    # de_DE
                    "dieser",
                    "diese",
                    "diesen",
                    "dieses",
                    "nächster",
                    "nächste",
                    "nächsten",
                    "nächstes",
                    "letzter",
                    "letzte",
                    "letzten",
                    "letztes",
                    "vorheriger",
                    "vorherige",
                    "vorherigen",
                    "vorheriges",
                    "vergangener",
                    "vergangene",
                    "vergangenen",
                    "vergangenes",
                    # nl_NL
                    "deze",
                    "volgende",
                    "volgend",
                    "vorige",
                    "vorig",
                    "laatste",
                    # fr_FR
                    "ce",
                    "cette",
                    "prochain",
                    "prochaine",
                    "suivant",
                    "suivante",
                    "dernier",
                    "dernière",
                    "derniere",
                    "précédent",
                    "précedent",
                    "precédent",
                    "precedent",
                    # ru_RU
                    "последний",
                    "предыдущий",
                ]
                if relativeModifier:
                    dowOffset = 0

                wkdy = self.ptc.WeekdayOffsets[wkdy]
                diff = self._CalculateDOWDelta(
                    wd,
                    wkdy,
                    dowOffset,
                    self.ptc.DOWParseStyle,
                    self.ptc.CurrentDOWParseStyle,
                )
                start = datetime.datetime(
                    yr, mth, dy, startHour, startMinute, startSecond
                )
                target = start + datetime.timedelta(days=diff)

                if chunk1 != "" and relativeModifier:
                    # consider "one day before thursday": we need to parse chunk1 ("one day")
                    # and apply according to the offset ("before"), rather than allowing the
                    # remaining parse step to apply "one day" without the offset direction.
                    t, subctx = self.parse(chunk1, sourceTime, VERSION_CONTEXT_STYLE)
                    if subctx.hasDateOrTime:
                        # subtract wall-clock times: elapsed seconds (mktime) are
                        # an hour off across a daylight-saving change
                        then = datetime.datetime(*t[:6])
                        delta = then - datetime.datetime(*sourceTime[:6])
                        if not self.ptc._cre_modifier.search(chunk2):
                            # the time in "2 hours before friday 5pm" belongs to
                            # the weekday, so it has to be set before the delta
                            t, subctx = self.parse(
                                chunk2, target.timetuple(), VERSION_CONTEXT_STYLE
                            )
                            if subctx.hasTime and not subctx.hasDate:
                                target = datetime.datetime(*t[:6])
                                chunk2 = ""
                        target = target + delta * offset
                        chunk1 = ""

                sourceTime = target.timetuple()
            ctx.updateAccuracy(ctx.ACU_DAY)

        elif chunk1 == "" and chunk2 == "" and self.ptc._cre_time.match(unit):
            m = self.ptc._cre_time.match(unit)
            debug and logging.debug("CRE_TIME matched")
            (yr, mth, dy, hr, mn, sec, wd, yd, isdst), subctx = self.parse(
                unit, sourceTime, VERSION_CONTEXT_STYLE
            )

            # "last night" and "next morning" are on another day, "before noon"
            # and "after lunch" are on the day of the source time
            if modifier in (
                "before",
                "after",
                "from",
                # nl_NL
                "vanaf",
                "voor",
                "na",
                # fr_FR
                "depuis",
                "à partir",
                "a partir",
                "avant",
                "après",
                "apres",
                # ru_RU
                "после",
            ):
                offset = 0

            start = datetime.datetime(yr, mth, dy, hr, mn, sec)
            target = start + datetime.timedelta(days=offset)
            sourceTime = target.timetuple()
        elif unit.isdigit() and chunk2 in self.ptc.units["days"]:
            offsetByUnit = int(unit)
            if offset == 0 and offsetByUnit == 0:
                sourceTime = (yr, mth, dy, 17, 0, 0, wd, yd, isdst)
                ctx.updateAccuracy(ctx.ACU_HALFDAY)
            elif offset == 2:
                start = datetime.datetime(yr, mth, dy, hr, mn, sec)
                target = start + datetime.timedelta(days=offsetByUnit)
                sourceTime = target.timetuple()
            else:
                start = datetime.datetime(
                    yr, mth, dy, startHour, startMinute, startSecond
                )
                target = start + datetime.timedelta(days=offset * offsetByUnit)
                sourceTime = target.timetuple()
            ctx.updateAccuracy(ctx.ACU_DAY)

        elif unit.isdigit() and chunk2 in self.ptc.units["weeks"]:
            offsetByUnit = int(unit)
            if offset == 0:
                start = datetime.datetime(yr, mth, dy, 17, 0, 0)
                target = start + datetime.timedelta(days=(4 - wd))
                sourceTime = target.timetuple()
            elif offset == 2:
                start = datetime.datetime(
                    yr, mth, dy, startHour, startMinute, startSecond
                )
                target = start + datetime.timedelta(weeks=offsetByUnit)
                sourceTime = target.timetuple()
            else:
                start = datetime.datetime(
                    yr, mth, dy, startHour, startMinute, startSecond
                )
                target = start + offset * datetime.timedelta(weeks=offsetByUnit)
                sourceTime = target.timetuple()
            ctx.updateAccuracy(ctx.ACU_WEEK)

        elif unit.isdigit() and chunk2 in self.ptc.units["months"]:
            offsetByUnit = int(unit)
            currentDaysInMonth = self.ptc.daysInMonth(mth, yr)
            if offset == 0:
                dy = currentDaysInMonth
                sourceTime = datetime.datetime(
                    yr, mth, dy, startHour, startMinute, startSecond
                ).timetuple()
            elif offset == 2:
                start = datetime.datetime(
                    yr, mth, dy, startHour, startMinute, startSecond
                )
                target = self.inc(start, month=offsetByUnit)
                # if day is the last day of the month, calculate the last day
                # of the target month
                if dy == currentDaysInMonth:
                    dy = self.ptc.daysInMonth(target.month, target.year)
                    target = target.replace(day=dy)
                sourceTime = target.timetuple()
            else:
                start = datetime.datetime(
                    yr, mth, 1, startHour, startMinute, startSecond
                )
                target = self.inc(start, month=offset * offsetByUnit)
                sourceTime = target.timetuple()
            ctx.updateAccuracy(ctx.ACU_MONTH)

        elif unit.isdigit() and chunk2 in self.ptc.units["years"]:
            offsetByUnit = int(unit)
            if offset == 0:
                sourceTime = datetime.datetime(yr, 12, 31, hr, mn, sec).timetuple()
            elif offset == 2:
                start = datetime.datetime(yr, mth, dy, hr, mn, sec)
                sourceTime = self.inc(start, year=offsetByUnit).timetuple()
            else:
                start = datetime.datetime(
                    yr, mth, dy, startHour, startMinute, startSecond
                )
                sourceTime = self.inc(start, year=offset * offsetByUnit).timetuple()
            ctx.updateAccuracy(ctx.ACU_YEAR)

        elif durations:
            # "last 5 hours", "last 1.5 days", "last 2 weeks at 5pm"
            for quantity, units in durations:
                sourceTime = self._buildTime(sourceTime, quantity, modifier, units)
            chunk2 = rest

        else:
            # check if the remaining text is parsable and if so,
            # use it as the base time for the modifier source time

            debug and logging.debug(
                f"check for modifications to source time [{chunk1}] [{unit}]"
            )

            unit = unit.strip()
            if unit:
                s = "%s %s" % (unit, chunk2)
                t, subctx = self.parse(s, sourceTime, VERSION_CONTEXT_STYLE)

                if modifier == "end of":
                    t = self._endOfPeriod(unit, t, subctx, sourceTime)
                elif subctx.hasDate:  # working with dates
                    u = unit.lower()
                    if u in self.ptc.MonthOffsets:
                        # "before", "after", "from" and "prior" are relative to
                        # the date already set, so they must not move the year.
                        if modifier not in ("before", "after", "from", "prior", "vor"):
                            yr, mth, dy, hr, mn, sec, wd, yd, isdst = t
                            # Only skip the year bump when parsing a yearless
                            # date already rolled it past sourceTime's year;
                            # keep explicit years and past ("last") modifiers unchanged.
                            if not (
                                offset > 0
                                and yr > sourceTime[0]
                                and not (subctx.accuracy & subctx.ACU_YEAR)
                            ):
                                start = datetime.datetime(yr, mth, dy, hr, mn, sec)
                                t = self.inc(start, year=offset).timetuple()
                    elif u in self.ptc.Weekdays:
                        t = t + datetime.timedelta(weeks=offset)
                elif (
                    modifier in ("last", "next")
                    and subctx.hasTime
                    and self.ptc._cre_time.match(unit)
                ):
                    # Keep the day offset of "last night" or "next morning" when other text surrounds it.
                    start = datetime.datetime(yr, mth, dy, *t[3:6])
                    t = (start + datetime.timedelta(days=offset)).timetuple()

                if subctx.hasDateOrTime:
                    sourceTime = t
                    chunk2 = ""
                elif self.ptc._cre_modifier.match(unit):
                    # parse() above already walked unit and chunk2 when unit is a modifier.
                    chunk2 = ""
                if subctx.hasTime and not subctx.hasDate:
                    chunk1, sourceTime = self._dayBeforeDuration(
                        chunk1, offset, sourceTime
                    )

            chunk1 = chunk1.strip()
            compoundTime = None
            if modifier in (
                "ago",
                "before",
                "vor",
                "geleden",
                "atrás",
                "atras",
                "назад",
            ):
                compoundTime = self._evalCompoundDuration(chunk1, modifier, sourceTime)
            if compoundTime is not None:
                chunk1 = ""
                sourceTime = compoundTime
            elif chunk1:
                # Apply the modifier to the final quantity. In "5pm end of next
                # month" and "May 5 last call" the 5 is not a quantity.
                numbers = list(self.ptc._cre_number.finditer(chunk1))
                if numbers and (
                    lastDayOf
                    or self._inClockTime(chunk1, numbers[-1])
                    or self._inDate(chunk1, numbers[-1])
                ):
                    numbers = []
                if numbers:
                    m = numbers[-1]
                    debug and logging.debug("CRE_NUMBER matched")
                    qty = self._quantityToReal(m.group()) * offset
                    # written back as the locale reads it, or "-3.0" is lost
                    # where the decimal mark is a comma
                    qty = str(qty).replace(".", self.ptc.locale.decimal_mark)
                    chunk1 = "%s%s%s" % (chunk1[: m.start()], qty, chunk1[m.end() :])
                t, subctx = self.parse(chunk1, sourceTime, VERSION_CONTEXT_STYLE)

                if numbers and subctx.accuracy & ctx.ACU_DATE == ctx.ACU_WEEK:
                    # "monday 3 weeks ago": the named day within that week, as
                    # in "monday last week", if it is directly before the quantity
                    day = self.ptc._cre_weekday.search(chunk1)
                    if day and not chunk1[day.end() : m.start()].strip(" ,"):
                        days = self.ptc.WeekdayOffsets[day.group()] - t[6]
                        target = datetime.datetime(*t[:6])
                        t = (target + datetime.timedelta(days=days)).timetuple()
                        ctx.updateAccuracy(ctx.ACU_DAY)

                chunk1 = ""

                if subctx.hasDateOrTime:
                    sourceTime = t

            debug and logging.debug(f"looking for modifier {modifier}")
            sTime = self.ptc.getSource(modifier, sourceTime)
            if sTime is not None:
                debug and logging.debug("modifier found in sources")
                sourceTime = sTime
                ctx.updateAccuracy(ctx.ACU_HALFDAY)

        debug and logging.debug(
            f'returning chunk = "{chunk1} {chunk2}" and sourceTime = {sourceTime}'
        )

        return "%s %s" % (chunk1, chunk2), sourceTime

    def _evalDT(self, datetimeString, sourceTime):
        """
        Calculate the datetime from known format like RFC822 or W3CDTF

        Examples handled::
            RFC822, W3CDTF formatted dates
            HH:MM[:SS][ am/pm]
            MM/DD/YYYY
            DD MMMM YYYY

        @type  datetimeString: string
        @param datetimeString: text to try and parse as more "traditional"
                               date/time text
        @type  sourceTime:     struct_time
        @param sourceTime:     C{struct_time} value to use as the base

        @rtype:  datetime
        @return: calculated C{struct_time} value or current C{struct_time}
                 if not parsed
        """
        ctx = self.currentContext
        s = datetimeString.strip()

        # Given string date is a RFC822 date
        if sourceTime is None:
            sourceTime = _parse_date_rfc822(s)
            debug and logging.debug("attempt to parse as rfc822 - %s", str(sourceTime))

            if sourceTime is not None:
                (yr, mth, dy, hr, mn, sec, wd, yd, isdst, _) = sourceTime
                ctx.updateAccuracy(ctx.ACU_YEAR, ctx.ACU_MONTH, ctx.ACU_DAY)

                if hr != 0 and mn != 0 and sec != 0:
                    ctx.updateAccuracy(ctx.ACU_HOUR, ctx.ACU_MIN, ctx.ACU_SEC)

                sourceTime = (yr, mth, dy, hr, mn, sec, wd, yd, isdst)

        # Given string date is a W3CDTF date
        if sourceTime is None:
            sourceTime = _parse_date_w3dtf(s)

            if sourceTime is not None:
                ctx.updateAccuracy(
                    ctx.ACU_YEAR,
                    ctx.ACU_MONTH,
                    ctx.ACU_DAY,
                    ctx.ACU_HOUR,
                    ctx.ACU_MIN,
                    ctx.ACU_SEC,
                )

        if sourceTime is None:
            sourceTime = time.localtime()

        return sourceTime

    def _evalUnits(self, datetimeString, sourceTime):
        """
        Evaluate text passed by L{_partialParseUnits()}
        """
        s = datetimeString.strip()
        sourceTime = self._evalDT(datetimeString, sourceTime)

        # Given string is a time string with units like "5 hrs 30 min"
        modifier = ""  # TODO

        m = self.ptc._cre_units.search(s)
        if m is not None:
            units = m.group("units")
            quantity = s[: m.start("units")]

        sourceTime = self._buildTime(sourceTime, quantity, modifier, units)
        return sourceTime

    def _evalQUnits(self, datetimeString, sourceTime):
        """
        Evaluate text passed by L{_partialParseQUnits()}
        """
        s = datetimeString.strip()
        sourceTime = self._evalDT(datetimeString, sourceTime)

        # Given string is a time string with single char units like "5 h 30 m"
        modifier = ""  # TODO

        m = self.ptc._cre_qunits.search(s)
        if m is not None:
            units = m.group("qunits")
            quantity = s[: m.start("qunits")]

        sourceTime = self._buildTime(sourceTime, quantity, modifier, units)
        return sourceTime

    def _evalDateStr(self, datetimeString, sourceTime):
        """
        Evaluate text passed by L{_partialParseDateStr()}
        """
        s = datetimeString.strip()
        sourceTime = self._evalDT(datetimeString, sourceTime)

        # Given string is in the format  "May 23rd, 2005"
        debug and logging.debug("checking for MMM DD YYYY")
        return self.parseDateText(s, sourceTime)

    def _evalDateStd(self, datetimeString, sourceTime):
        """
        Evaluate text passed by L{_partialParseDateStd()}
        """
        s = datetimeString.strip()
        sourceTime = self._evalDT(datetimeString, sourceTime)

        # Given string is in the format 07/21/2006
        return self.parseDate(s, sourceTime)

    def _evalDayStr(self, datetimeString, sourceTime):
        """
        Evaluate text passed by L{_partialParseDaystr()}
        """
        s = datetimeString.strip()
        sourceTime = self._evalDT(datetimeString, sourceTime)

        # Given string is a natural language date string like today, tomorrow..
        (yr, mth, dy, hr, mn, sec, wd, yd, isdst) = sourceTime

        try:
            offset = self.ptc.dayOffsets[" ".join(s.split())]
        except KeyError:
            offset = 0

        if self.ptc.StartTimeFromSourceTime:
            startHour = hr
            startMinute = mn
            startSecond = sec
        else:
            startHour = self.ptc.StartHour
            startMinute = 0
            startSecond = 0

        start = datetime.datetime(yr, mth, dy, startHour, startMinute, startSecond)
        try:
            target = start + datetime.timedelta(days=offset)
        except OverflowError:
            # past the end of the calendar: leave the time as it is
            return sourceTime
        self.currentContext.updateAccuracy(pdtContext.ACU_DAY)
        return target.timetuple()

    def _evalWeekday(self, datetimeString, sourceTime):
        """
        Evaluate text passed by L{_partialParseWeekday()}
        """
        s = datetimeString.strip()
        sourceTime = self._evalDT(datetimeString, sourceTime)

        # Given string is a weekday
        yr, mth, dy, hr, mn, sec, wd, yd, isdst = sourceTime

        start = datetime.datetime(yr, mth, dy, hr, mn, sec)
        wkdy = self.ptc.WeekdayOffsets[s]

        if wkdy > wd:
            qty = self._CalculateDOWDelta(
                wd, wkdy, 2, self.ptc.DOWParseStyle, self.ptc.CurrentDOWParseStyle
            )
        else:
            qty = self._CalculateDOWDelta(
                wd, wkdy, 2, self.ptc.DOWParseStyle, self.ptc.CurrentDOWParseStyle
            )

        try:
            target = start + datetime.timedelta(days=qty)
        except OverflowError:
            # past the end of the calendar: leave the time as it is
            return sourceTime
        self.currentContext.updateAccuracy(pdtContext.ACU_DAY)
        return target.timetuple()

    def _evalTimeStr(self, datetimeString, sourceTime):
        """
        Evaluate text passed by L{_partialParseTimeStr()}
        """
        s = datetimeString.strip()
        sourceTime = self._evalDT(datetimeString, sourceTime)

        if s in self.ptc.re_values["now"]:
            self.currentContext.updateAccuracy(pdtContext.ACU_NOW)
        else:
            # Given string is a natural language time string like
            # lunch, midnight, etc
            sTime = self.ptc.getSource(s, sourceTime)
            if sTime:
                sourceTime = sTime
            self.currentContext.updateAccuracy(pdtContext.ACU_HALFDAY)

        return sourceTime

    def _evalMeridian(self, datetimeString, sourceTime):
        """
        Evaluate text passed by L{_partialParseMeridian()}
        """
        s = datetimeString.strip()
        sourceTime = self._evalDT(datetimeString, sourceTime)

        # Given string is in the format HH:MM(:SS)(am/pm)
        yr, mth, dy, hr, mn, sec, wd, yd, isdst = sourceTime

        m = self.ptc._cre_timehms2.search(s)
        if m is not None:
            dt = s[: m.start("meridian")].strip()
            if len(dt) <= 2:
                hr = int(dt)
                mn = 0
                sec = 0
            else:
                hr, mn, sec = _extract_time(m)

            if (hr, mn, sec) == (24, 0, 0):
                hr = 0

            meridian = m.group("meridian").lower()

            # if 'am' found and hour is 12 - force hour to 0 (midnight)
            if (meridian in self.ptc.am) and hr == 12:
                hr = 0

            # if 'pm' found and hour < 12, add 12 to shift to evening
            if (meridian in self.ptc.pm) and hr < 12:
                hr += 12

        # time validation
        if hr < 24 and mn < 60 and sec < 60:
            sourceTime = (yr, mth, dy, hr, mn, sec, wd, yd, isdst)
            _pop_time_accuracy(m, self.currentContext)

        return sourceTime

    def _evalTimeStd(self, datetimeString, sourceTime):
        """
        Evaluate text passed by L{_partialParseTimeStd()}
        """
        s = datetimeString.strip()
        sourceTime = self._evalDT(datetimeString, sourceTime)

        # Given string is in the format HH:MM(:SS)
        yr, mth, dy, hr, mn, sec, wd, yd, isdst = sourceTime

        m = self.ptc._cre_timehms.search(s)
        if m is not None:
            hr, mn, sec = _extract_time(m)
        # parse() moves "24:00" to the next day if a date is written
        self.currentContext.endOfDay = (hr, mn, sec) == (24, 0, 0)
        if self.currentContext.endOfDay:
            hr = 0

        # time validation
        if hr < 24 and mn < 60 and sec < 60:
            sourceTime = (yr, mth, dy, hr, mn, sec, wd, yd, isdst)
            _pop_time_accuracy(m, self.currentContext)

        return sourceTime

    def _hourAfterAt(self, s):
        """
        Find an English hour alone after "at" that ends the text, as in
        "yesterday at 5". After a word such as "tonight" or "afternoon" the
        hour is ignored, or "tonight at 8" would be 8 in the morning.
        """
        if "at" not in s or self.ptc.localeID not in ("en_US", "en_GB", "en_AU"):
            return None
        m = _AT_HOUR_RX.search(s)
        if m is None:
            return None
        sources = self.ptc.re_sources.items()
        words = [word for word, source in sources if source["hr"] >= 12]
        if any(re.search(rf"\b{re.escape(w)}\b", s[: m.start()]) for w in words):
            return None
        return m

    def _clockHoursAsTimes(self, s):
        """
        Add minutes to a time given as an hour alone ("10h", "um 10", "om
        vijf uur") for locales that define C{clockHour}. Lengths of time are
        left as they are.
        """
        at_hour = self._hourAfterAt(s)
        if at_hour:
            s = f"{s[: at_hour.start()]}{at_hour[1]}:00{s[at_hour.end() :]}"

        pattern = getattr(self.ptc.locale, "clockHour", None)
        if not pattern:
            return s

        def asTime(m):
            before = getattr(self.ptc.locale, "hourDurationBefore", None)
            after = getattr(self.ptc.locale, "hourDurationAfter", None)
            if (before and re.search(before, s[: m.start()])) or (
                after and re.match(after, s[m.end() :])
            ):
                return m.group()
            hour = m.group("hour")
            if not hour.isdecimal():
                # "om vijf uur", but not "om het uur"
                hour = self.ptc.numbers.get(hour, 24)
                if hour > 23:
                    return m.group()
            return self.ptc.locale.clockHourFormat % hour

        return re.sub(pattern, asTime, s)

    def _cardinalDayAsNumber(self, s):
        """
        Read "October thirteen 2015" or "thirteen October 2015" as a date.
        Require the entire input to be a date with a four-digit year, so a
        number in the surrounding text cannot become the day.
        """
        text = s.rstrip()
        if not text[-4:].isdecimal():
            return s
        if self.ptc.localeID not in ("en_US", "en_GB", "en_AU"):
            return s
        words = text.lower().split()
        if len(words) not in (3, 4) or len(words[-1]) != 4:
            return s
        year = words.pop()
        # Keep leading-zero clocks such as "0830" as times.
        if int(year) < 1000:
            return s
        if words[0] in self.ptc.MonthOffsets:
            month = words.pop(0)
        elif words[-1] in self.ptc.MonthOffsets:
            month = words.pop()
        else:
            return s
        word = " ".join(words)
        day = self.ptc.numbers.get(word, 0)
        if word in ("a", "an") or not 1 <= day <= 31:
            return s
        # Keep the year in place so nlp() returns the original span.
        return f"{day} {month}".ljust(len(text) - 4) + year

    def _shortYearsAfterComma(self, s):
        """
        Write the year of "Dec 25 '27" and "December '27" as in "Dec 25, 27",
        or it is read as the day. The length of the text stays the same.
        """
        return re.sub(
            rf"""(\b(?:{self.ptc.RE_MONTHNAME})
                  (?:\s{{1,2}}\d\d?(?:{self.ptc.locale.re_values["daysuffix"]})?)?)
                 (\s{{1,2}})'(\d\d)(?![\w'"]|[:.]\d)""",
            r"\1,\2\3",
            s,
            flags=re.IGNORECASE | re.VERBOSE,
        )

    def _twelveAsMidnight(self, s):
        """
        Write "12:00 midnight" as "00:00 midnight", or it is read as noon.
        """
        if "12" not in s:
            return s
        sources = self.ptc.re_sources.items()
        words = [word for word, source in sources if source["hr"] == 0]
        if not words:
            return s
        clock = r"\b12(?=(?::\d\d){1,2}\s+(?:%s)\b)"
        return re.sub(clock % "|".join(map(re.escape, words)), "00", s)

    def _halvesAsDecimals(self, s):
        """
        Write a duration such as "an hour and a half" as "1.5 hour", and "two
        and a half hours" as "2.5 hours".
        """
        # CRE_HALFDURATION needs the "and a half" text, so look for that first
        if not self.ptc.RE_ANDAHALF or not self.ptc._cre_andahalf.search(s):
            return s

        def asDecimal(m):
            quantity = str(self._quantityToReal(m.group("qty")) + 0.5)
            return quantity.replace(".", self.ptc.locale.decimal_mark) + m.group(
                "units"
            )

        return self.ptc._cre_halfduration.sub(asDecimal, s)

    def _UnitsTrapped(self, s, m, key):
        # "twenty second of March" names a day, not a duration of 20 seconds.
        qty = m.group("qty")
        if " ".join(qty.lower().split()) in self.ptc.ordinals:
            date = self.ptc._cre_date3.match(s[m.start("qty") :])
            if date and date.end("day") == len(qty):
                return True

        # check if a day suffix got trapped by a unit match
        # for example Dec 31st would match for 31s (aka 31 seconds)
        # Dec 31st
        #     ^ ^
        #     | +-- m.start('units')
        #     |     and also m2.start('suffix')
        #     +---- m.start('qty')
        #           and also m2.start('day')
        # The suffix can be empty in German and Dutch, which traps nothing
        m2 = self.ptc._cre_day2.search(s)
        if m2 is not None and m2.group("suffix"):
            t = "%s%s" % (m2.group("day"), m.group(key))
            if (
                m.start(key) == m2.start("suffix")
                and m.start("qty") == m2.start("day")
                and m.group("qty") == t
            ):
                return True
            else:
                return False
        else:
            return False

    def _partialParseModifier(self, s, sourceTime):
        """
        test if giving C{s} matched CRE_MODIFIER, used by L{parse()}

        @type  s:          string
        @param s:          date/time text to evaluate
        @type  sourceTime: struct_time
        @param sourceTime: C{struct_time} value to use as the base

        @rtype:  tuple
        @return: tuple of remained date/time text, datetime object and
                 an boolean value to describe if matched or not

        """
        parseStr = None
        chunk1 = chunk2 = ""

        # "the day after tomorrow" is "the 1 day after tomorrow". Only the
        # "no number" case of CRE_UNITS changes anything, and it needs the
        # words "before", "after" or "from", so skip the search without them
        lowered = s.lower()
        if "before" in lowered or "after" in lowered or "from" in lowered:
            s = self.ptc._cre_units.sub(
                lambda m: (
                    "1 " + m.group()
                    if m.group("qty") == m.group("units")
                    else m.group()
                ),
                s,
            )

        # Modifier like next/prev/from/after/prior..
        m = self.ptc._cre_modifier.search(s)
        if m is not None:
            if m.group() != s:
                # capture remaining string
                parseStr = m.group()
                chunk1 = s[: m.start()].strip()
                chunk2 = s[m.end() :].strip()
            else:
                parseStr = s

        if parseStr:
            debug and logging.debug(
                f"found (modifier) [{parseStr}][{chunk1}][{chunk2}]"
            )
            try:
                s, sourceTime = self._evalModifier(parseStr, chunk1, chunk2, sourceTime)
            except OverflowError:
                # "last 5000 years" is before year 1: leave the time as it is,
                # as _buildTime() does, and go on with the text around it
                s = "%s %s" % (chunk1, self.ptc._cre_units.sub("", chunk2, count=1))

        return s, sourceTime, bool(parseStr)

    def _partialParseUnits(self, s, sourceTime):
        """
        test if giving C{s} matched CRE_UNITS, used by L{parse()}

        @type  s:          string
        @param s:          date/time text to evaluate
        @type  sourceTime: struct_time
        @param sourceTime: C{struct_time} value to use as the base

        @rtype:  tuple
        @return: tuple of remained date/time text, datetime object and
                 an boolean value to describe if matched or not

        """
        if not self.ptc._cre_unit_token.search(s):
            return s, sourceTime, False

        parseStr = None
        chunk1 = chunk2 = ""

        # Quantity + Units
        m = self.ptc._cre_units.search(s)
        if m is not None:
            debug and logging.debug("CRE_UNITS matched")
            if self._UnitsTrapped(s, m, "units"):
                debug and logging.debug("day suffix trapped by unit match")
            else:
                if m.group("qty") != s:
                    # capture remaining string
                    parseStr = m.group("qty")
                    chunk1 = s[: m.start("qty")].strip()
                    chunk2 = s[m.end("qty") :].strip()

                    if chunk1[-1:] == "-":
                        parseStr = "-%s" % parseStr
                        chunk1 = chunk1[:-1]

                    s = "%s %s" % (chunk1, chunk2)
                else:
                    parseStr = s
                    s = ""

        if parseStr:
            debug and logging.debug(f"found (units) [{parseStr}][{chunk1}][{chunk2}]")
            sourceTime = self._evalUnits(parseStr, sourceTime)

        return s, sourceTime, bool(parseStr)

    def _partialParseQUnits(self, s, sourceTime):
        """
        test if giving C{s} matched CRE_QUNITS, used by L{parse()}

        @type  s:          string
        @param s:          date/time text to evaluate
        @type  sourceTime: struct_time
        @param sourceTime: C{struct_time} value to use as the base

        @rtype:  tuple
        @return: tuple of remained date/time text, datetime object and
                 an boolean value to describe if matched or not

        """
        if not self.ptc._cre_unit_token.search(s):
            return s, sourceTime, False

        parseStr = None
        chunk1 = chunk2 = ""

        # Quantity + Units
        m = self.ptc._cre_qunits.search(s)
        if m is not None:
            debug and logging.debug("CRE_QUNITS matched")
            if self._UnitsTrapped(s, m, "qunits"):
                debug and logging.debug("day suffix trapped by qunit match")
            else:
                if m.group("qty") != s:
                    # capture remaining string
                    parseStr = m.group("qty")
                    chunk1 = s[: m.start("qty")].strip()
                    chunk2 = s[m.end("qty") :].strip()

                    if chunk1[-1:] == "-":
                        parseStr = "-%s" % parseStr
                        chunk1 = chunk1[:-1]

                    s = "%s %s" % (chunk1, chunk2)
                else:
                    parseStr = s
                    s = ""

        if parseStr:
            debug and logging.debug(f"found (qunits) [{parseStr}][{chunk1}][{chunk2}]")
            sourceTime = self._evalQUnits(parseStr, sourceTime)

        return s, sourceTime, bool(parseStr)

    def _partialParseDateStr(self, s, sourceTime):
        """
        test if giving C{s} matched CRE_DATE3, used by L{parse()}

        @type  s:          string
        @param s:          date/time text to evaluate
        @type  sourceTime: struct_time
        @param sourceTime: C{struct_time} value to use as the base

        @rtype:  tuple
        @return: tuple of remained date/time text, datetime object and
                 an boolean value to describe if matched or not

        """
        parseStr = None
        chunk1 = chunk2 = ""

        # CRE_DATE3 only matches around a month name, so skip it (and its
        # slow whitespace handling) when there is none
        m = self.ptc._cre_date3.search(s) if self.ptc._cre_monthname.search(s) else None
        # NO LONGER NEEDED, THE REGEXP HANDLED MTHNAME NOW
        # for match in self.ptc._cre_date3.finditer(s):
        # to prevent "HH:MM(:SS) time strings" expressions from
        # triggering this regex, we checks if the month field
        # exists in the searched expression, if it doesn't exist,
        # the date field is not valid
        #     if match.group('mthname'):
        #         m = self.ptc._cre_date3.search(s, match.start())
        #         valid_date = True
        #         break

        # String date format
        if m is not None:
            if m.group("date") != s:
                # capture remaining string
                mStart = m.start("date")
                mEnd = m.end("date")

                # we need to check that anything following the parsed
                # date is a time expression because it is often picked
                # up as a valid year if the hour is 2 digits. A time before
                # the date does not matter here.
                fTime = False
                # Without a meridian marker the pattern can match the day
                # itself, cutting a date like "jeudi 17 février 2011" short.
                mm = (
                    self.ptc._cre_timehms2.search(s, mStart)
                    if self.ptc.locale.usesMeridian
                    else None
                )
                # "February 24th 1PM" doesn't get caught
                # "February 24th 12PM" does
                mYear = m.group("year")
                if mm is not None and mYear is not None:
                    # "2027 a" in "Dec 25 2027 a party" is not a time, and
                    # neither is "12 a" in "25-Dec-12 a party"
                    article = mm.group("meridian") in ("a", "p") and not s.startswith(
                        ".m", mm.end()
                    )
                    fTime = not article or (
                        int(mm.group("hours")) <= 12 and s[mm.start("hours") - 1] != "-"
                    )
                else:
                    # "February 24th 12:00"
                    mm = self.ptc._cre_timehms.search(s, mStart)
                    if mm is not None and mYear is None:
                        fTime = True
                if fTime:
                    hoursStart = mm.start("hours")

                    if hoursStart < m.end("year"):
                        mEnd = hoursStart

                parseStr = s[mStart:mEnd]
                chunk1 = s[:mStart]
                chunk2 = s[mEnd:]

                s = "%s %s" % (chunk1, chunk2)
            else:
                parseStr = s
                s = ""

        if parseStr:
            debug and logging.debug(
                "found (date3) [%s][%s][%s]", parseStr, chunk1, chunk2
            )
            sourceTime = self._evalDateStr(parseStr, sourceTime)

        return s, sourceTime, bool(parseStr)

    def _partialParseDateStd(self, s, sourceTime):
        """
        test if giving C{s} matched CRE_DATE, used by L{parse()}

        @type  s:          string
        @param s:          date/time text to evaluate
        @type  sourceTime: struct_time
        @param sourceTime: C{struct_time} value to use as the base

        @rtype:  tuple
        @return: tuple of remained date/time text, datetime object and
                 an boolean value to describe if matched or not

        """
        parseStr = None
        chunk1 = chunk2 = ""

        # Standard date format
        m = self.ptc._cre_date.search(s)
        if m is not None:
            if m.group("date") != s:
                # capture remaining string
                parseStr = m.group("date")
                chunk1 = s[: m.start("date")]
                chunk2 = s[m.end("date") :]
                s = "%s %s" % (chunk1, chunk2)
            else:
                parseStr = s
                s = ""

        if parseStr:
            debug and logging.debug(
                "found (date) [%s][%s][%s]", parseStr, chunk1, chunk2
            )
            sourceTime = self._evalDateStd(parseStr, sourceTime)

        return s, sourceTime, bool(parseStr)

    def _partialParseEndOfDayDate(self, text, sourceTime):
        """Resolve the date before setting the clock to 17:00."""
        remaining, day, matched = self._partialParseDayStr(text, sourceTime)
        if matched:
            return remaining, day, True

        modifier = self.ptc._cre_modifier.search(text)
        if modifier is None:
            return self._partialParseWeekday(text, sourceTime)

        # Consume "next Friday" or "last week" as a unit, leaving time
        # modifiers such as "next hour" for the normal parsing loop.
        target = self.ptc._cre_remaining.split(text[modifier.end() :].lstrip(), 1)[0]
        if target in self.ptc.units["weeks"] or self.ptc._cre_weekday.match(target):
            return self._partialParseModifier(text, sourceTime)
        return text, sourceTime, False

    def _partialParseDayStr(self, s, sourceTime):
        """
        test if giving C{s} matched CRE_DAY, used by L{parse()}

        @type  s:          string
        @param s:          date/time text to evaluate
        @type  sourceTime: struct_time
        @param sourceTime: C{struct_time} value to use as the base

        @rtype:  tuple
        @return: tuple of remained date/time text, datetime object and
                 an boolean value to describe if matched or not

        """
        parseStr = None
        chunk1 = chunk2 = ""

        # Natural language day strings
        m = self.ptc._cre_day.search(s)
        if m is not None:
            if m.group() != s:
                # capture remaining string
                parseStr = m.group()
                chunk1 = s[: m.start()]
                chunk2 = s[m.end() :]
                s = "%s %s" % (chunk1, chunk2)
            else:
                parseStr = s
                s = ""

        if parseStr:
            debug and logging.debug(
                "found (day) [%s][%s][%s]", parseStr, chunk1, chunk2
            )
            sourceTime = self._evalDayStr(parseStr, sourceTime)

        return s, sourceTime, bool(parseStr)

    def _partialParseWeekday(self, s, sourceTime):
        """
        test if giving C{s} matched CRE_WEEKDAY, used by L{parse()}

        @type  s:          string
        @param s:          date/time text to evaluate
        @type  sourceTime: struct_time
        @param sourceTime: C{struct_time} value to use as the base

        @rtype:  tuple
        @return: tuple of remained date/time text, datetime object and
                 an boolean value to describe if matched or not

        """
        parseStr = None
        chunk1 = chunk2 = ""

        ctx = self.currentContext
        logging.debug(f"eval {s} with context - {ctx.hasDate}, {ctx.hasTime}")

        # Weekday
        m = self.ptc._cre_weekday.search(s)
        if m is not None:
            gv = m.group()
            if s not in self.ptc.dayOffsets:
                if gv != s:
                    # capture remaining string
                    parseStr = gv
                    chunk1 = s[: m.start()]
                    chunk2 = s[m.end() :]
                    s = "%s %s" % (chunk1, chunk2)
                else:
                    parseStr = s
                    s = ""

        if parseStr and not ctx.hasDate:
            debug and logging.debug(
                "found (weekday) [%s][%s][%s]", parseStr, chunk1, chunk2
            )
            sourceTime = self._evalWeekday(parseStr, sourceTime)

        return s, sourceTime, bool(parseStr)

    def _partialParseTimeStr(self, s, sourceTime):
        """
        test if giving C{s} matched CRE_TIME, used by L{parse()}

        @type  s:          string
        @param s:          date/time text to evaluate
        @type  sourceTime: struct_time
        @param sourceTime: C{struct_time} value to use as the base

        @rtype:  tuple
        @return: tuple of remained date/time text, datetime object and
                 an boolean value to describe if matched or not

        """
        parseStr = None
        chunk1 = chunk2 = ""

        tonight = False  # whether "tonight" goes with another named time

        # Natural language time strings
        m = self.ptc._cre_time.search(s)
        if m is not None or s in self.ptc.re_values["now"]:
            if m and m.group() != s:
                # capture remaining string
                parseStr = m.group()
                chunk1 = s[: m.start()]
                chunk2 = s[m.end() :]
                # "midnight tonight" and "tonight at midnight": the other word
                # gives the time, not "tonight"
                if parseStr == "tonight":
                    named = re.match(r"\s+(?:at\s+)?", chunk2)
                    named = named and self.ptc._cre_time.match(chunk2, named.end())
                    if named:
                        tonight = True
                        parseStr = named.group()
                        chunk2 = chunk2[named.end() :]
                else:
                    named = re.match(r"\s+tonight\b", chunk2)
                    if named:
                        tonight = True
                        chunk2 = chunk2[named.end() :]
                s = "%s %s" % (chunk1, chunk2)
            else:
                parseStr = s
                s = ""

        if parseStr:
            debug and logging.debug(
                "found (time) [%s][%s][%s]", parseStr, chunk1, chunk2
            )
            sourceTime = self._evalTimeStr(parseStr, sourceTime)
            if tonight and parseStr == "midnight":
                # the midnight that ends the day, not the one that began it
                sourceTime = self._nextDay(sourceTime)

        return s, sourceTime, bool(parseStr)

    def _partialParseMeridian(self, s, sourceTime):
        """
        test if giving C{s} matched CRE_TIMEHMS2, used by L{parse()}

        @type  s:          string
        @param s:          date/time text to evaluate
        @type  sourceTime: struct_time
        @param sourceTime: C{struct_time} value to use as the base

        @rtype:  tuple
        @return: tuple of remained date/time text, datetime object and
                 an boolean value to describe if matched or not

        """
        parseStr = None
        chunk1 = chunk2 = ""

        # HH:MM(:SS) am/pm time strings
        if self.ptc.locale.usesMeridian:
            m = self.ptc._cre_timehms2.search(s)
            if m is not None:
                if m.group("minutes") is not None:
                    if m.group("seconds") is not None:
                        parseStr = "%s:%s:%s" % (
                            m.group("hours"),
                            m.group("minutes"),
                            m.group("seconds"),
                        )
                    else:
                        parseStr = "%s:%s" % (m.group("hours"), m.group("minutes"))
                else:
                    parseStr = m.group("hours")
                parseStr += " " + m.group("meridian")

                chunk1 = s[: m.start()]
                chunk2 = s[m.end() :]

                s = "%s %s" % (chunk1, chunk2)

            if parseStr:
                debug and logging.debug(
                    f"found (meridian) [{parseStr}][{chunk1}][{chunk2}]"
                )
                sourceTime = self._evalMeridian(parseStr, sourceTime)

        return s, sourceTime, bool(parseStr)

    def _partialParseTimeStd(self, s, sourceTime):
        """
        test if giving C{s} matched CRE_TIMEHMS, used by L{parse()}

        @type  s:          string
        @param s:          date/time text to evaluate
        @type  sourceTime: struct_time
        @param sourceTime: C{struct_time} value to use as the base

        @rtype:  tuple
        @return: tuple of remained date/time text, datetime object and
                 an boolean value to describe if matched or not

        """
        parseStr = None
        chunk1 = chunk2 = ""

        # HH:MM(:SS) time strings
        m = self.ptc._cre_timehms.search(s)
        if m is not None:
            if m.group("seconds") is not None:
                parseStr = "%s:%s:%s" % (
                    m.group("hours"),
                    m.group("minutes"),
                    m.group("seconds"),
                )
                chunk1 = s[: m.start("hours")]
                chunk2 = s[m.end("seconds") :]
            else:
                parseStr = "%s:%s" % (m.group("hours"), m.group("minutes"))
                chunk1 = s[: m.start("hours")]
                chunk2 = s[m.end("minutes") :]

            s = "%s %s" % (chunk1, chunk2)

        if parseStr:
            debug and logging.debug(
                "found (hms) [%s][%s][%s]", parseStr, chunk1, chunk2
            )
            sourceTime = self._evalTimeStd(parseStr, sourceTime)

        return s, sourceTime, bool(parseStr)

    def _utcClockText(self, text):
        """Remove the zone after a clock, keeping any following date words."""
        suffixes = re.finditer(
            r"(?:\s(?:utc|gmt)|(?<=[\d\s])z)(?=$|[\s,.;!?)\]])", text, re.IGNORECASE
        )
        start = 0
        for suffix in suffixes:
            # A word like "Z" in "room Z" need not follow a clock. Check
            # each stretch of text just once, but keep earlier date words.
            clock = text[start : suffix.start()].rstrip()
            iso = _w3dtf_match(clock) if not start else None
            if iso:
                # Only rewrite a whole ISO timestamp, never a prefix of prose.
                if suffix.end() != len(text) or iso.group("tzd"):
                    return None
                clock = _w3dtf_as_text(clock)
            if self._endsWithClock(clock):
                return text[:start] + clock + text[suffix.end() :]
            start = suffix.end()
        return None

    def _endsWithClock(self, clock):
        """Does the text before a zone name end in a valid clock time?"""
        patterns = [self.ptc._cre_timehms]
        if self.ptc.locale.usesMeridian:
            patterns.append(self.ptc._cre_timehms2)
        for pattern in patterns:
            for match in pattern.finditer(clock.lower()):
                if match.end() != len(clock) or match.group().startswith("-"):
                    continue
                meridian = match.groupdict().get("meridian")
                if not meridian and not match.group("tsep"):
                    continue
                hour, minute, second = _extract_time(match)
                if meridian and not 1 <= hour <= 12:
                    continue
                if (hour < 24 and minute < 60 and second < 60) or (
                    hour,
                    minute,
                    second,
                ) == (24, 0, 0):
                    return True
        return False

    def parseDT(self, datetimeString, sourceTime=None, tzinfo=None, version=None):
        """
        C{datetimeString} is as C{.parse}, C{sourceTime} has the same semantic
        meaning as C{.parse}, but now also accepts datetime objects.  C{tzinfo}
        accepts a tzinfo object. A clock time such as 18:00 followed by UTC,
        GMT or Z is converted from UTC to C{tzinfo} if supplied. Otherwise
        the result is a timezone-aware datetime in UTC.


        @type  datetimeString: string
        @param datetimeString: date/time text to evaluate
        @type  sourceTime:     struct_time, datetime, date, time
        @param sourceTime:     time value to use as the base, default is the
                               current time in C{tzinfo}, or the local time if
                               no C{tzinfo} is given. A time without a date
                               uses today's date in the same zone.
        @type  tzinfo:         tzinfo
        @param tzinfo:         Timezone to apply to generated datetime objs.
        @type  version:        integer
        @param version:        style version, default will use L{Calendar}
                               parameter version value

        @rtype:  tuple
        @return: tuple of: modified C{sourceTime} and the result flag/context

        see .parse for return code details.
        """
        # parse() falls back to the local time of the machine, which is wrong
        # once the result is labelled with tzinfo.
        text = datetimeString.strip()
        offset = _w3dtf_offset(_w3dtf_match(text))
        if offset is None:
            clock = self._utcClockText(text)
            if clock is not None:
                datetimeString = clock
                offset = 0
        sourceZone = datetime.timezone.utc if offset == 0 else tzinfo
        if isinstance(sourceTime, datetime.time):
            today = datetime.datetime.now(sourceZone).date()
            sourceTime = datetime.datetime.combine(today, sourceTime)
        sourceTime = getattr(sourceTime, "timetuple", (lambda: sourceTime))()
        if not sourceTime and sourceZone is not None:
            sourceTime = datetime.datetime.now(sourceZone).timetuple()
        # You REALLY SHOULD be using pytz.  Using localize if available,
        # hacking if not.  Note, None is a valid tzinfo object in the case of
        # the ugly hack.
        localize = getattr(
            tzinfo,
            "localize",
            (lambda dt: dt.replace(tzinfo=tzinfo)),  # ugly hack is ugly :(
        )

        # Punt
        time_struct, ret_code = self.parse(
            datetimeString, sourceTime=sourceTime, version=version
        )

        # Comments from GHI indicate that it is desired to have the same return
        # signature on this method as that one it punts to, with the exception
        # of using datetime objects instead of time_structs.
        dt = datetime.datetime(*time_struct[:6])
        if offset is None:
            dt = localize(dt)
        else:
            dt = dt.replace(
                tzinfo=datetime.timezone(datetime.timedelta(seconds=offset))
            )
            if tzinfo is not None:
                dt = dt.astimezone(tzinfo)
        return dt, ret_code

    def parse(self, datetimeString, sourceTime=None, version=None):
        """
        Splits the given C{datetimeString} into tokens, finds the regex
        patterns that match and then calculates a C{struct_time} value from
        the chunks.

        If C{sourceTime} is given then the C{struct_time} value will be
        calculated from that value, otherwise from the current date/time.

        If the C{datetimeString} is parsed and date/time value found, then::

            If C{version} equals to L{VERSION_FLAG_STYLE}, the second item of
            the returned tuple will be a flag to let you know what kind of
            C{struct_time} value is being returned::

                0 = not parsed at all
                1 = parsed as a C{date}
                2 = parsed as a C{time}
                3 = parsed as a C{datetime}

            If C{version} equals to L{VERSION_CONTEXT_STYLE}, the second value
            will be an instance of L{pdtContext}

        @type  datetimeString: string
        @param datetimeString: date/time text to evaluate
        @type  sourceTime:     struct_time
        @param sourceTime:     C{struct_time} value to use as the base
        @type  version:        integer
        @param version:        style version, default will use L{Calendar}
                               parameter version value

        @rtype:  tuple
        @return: tuple of: modified C{sourceTime} and the result flag/context
        """
        debug and logging.debug("parse()")

        self._check_length(datetimeString, self.max_parse_length, "parse")
        nested = getattr(self._nested, "parsing", False)
        if not nested:
            datetimeString = self._cardinalDayAsNumber(datetimeString)

        # each of these needs a period or a quote, so skip them without one
        if "." in datetimeString:
            # not the last period of "p.m.", or "p.m" no longer reads as one marker
            datetimeString = re.sub(
                r"(\w)(?<!\b[apAP]\.[mM])\.(\s)", r"\1\2", datetimeString
            )
        if "'" in datetimeString or '"' in datetimeString:
            datetimeString = self._shortYearsAfterComma(datetimeString)
            datetimeString = re.sub(r'(\w)[\'"](\s|$)', r"\1 \2", datetimeString)
            datetimeString = re.sub(r'(\s|^)[\'"](\w)', r"\1 \2", datetimeString)

        if sourceTime:
            if isinstance(sourceTime, datetime.datetime):
                debug and logging.debug("coercing datetime to timetuple")
                sourceTime = sourceTime.timetuple()
            else:
                if not isinstance(sourceTime, time.struct_time) and not isinstance(
                    sourceTime, tuple
                ):
                    raise ValueError("sourceTime is not a struct_time")
        else:
            sourceTime = time.localtime()

        # _evalModifier() parses the text after a modifier with a nested
        # call and, if that finds no date, discards the result so that the
        # loop below parses the same text again. Without reusing the nested
        # results the work doubles for every modifier in the text. The result
        # depends only on the text and the source time, so it is kept for the
        # duration of one outer call.
        # A call made by parse() itself also gets a piece of text that is
        # already prepared and may have lost the words that came before it.
        if not nested:
            self._nested.results = {}
        key = (datetimeString, tuple(sourceTime))
        cached = self._nested.results.get(key) if nested else None
        if cached is not None:
            sourceTime, ctx = cached
            ctx = pdtContext(ctx.accuracy)
            self.currentContext.update(ctx)
            return self._parseResult(sourceTime, ctx, version)

        with self.context() as ctx, self._parsing():
            s = _ctime_as_text(_w3dtf_as_text(datetimeString.lower().strip()))
            morning = self.ptc.locale.re_values.get("morning")
            if morning:
                s = re.sub(morning, "morning", s)
            if not nested:
                s = self._pastAsFrom(s)
                s = self._halvesAsDecimals(self._clockHoursAsTimes(s))
                s = self._twelveAsMidnight(s)
            debug and logging.debug(f"remainedString (before parsing): [{s}]")

            while s:
                for parseMeth in (
                    self._partialParseModifier,
                    self._partialParseUnits,
                    self._partialParseQUnits,
                    self._partialParseDateStr,
                    self._partialParseDateStd,
                    self._partialParseDayStr,
                    self._partialParseWeekday,
                    self._partialParseTimeStr,
                    self._partialParseMeridian,
                    self._partialParseTimeStd,
                ):
                    retS, retTime, matched = parseMeth(s, sourceTime)
                    if matched:
                        s, sourceTime = retS.strip(), retTime
                        break
                else:
                    # nothing matched
                    s = ""

                debug and logging.debug(
                    f"hasDate: [{ctx.hasDate}], hasTime: [{ctx.hasTime}]"
                )
                debug and logging.debug(f"remainedString: [{s}]")

            # String is not parsed at all
            if sourceTime is None:
                debug and logging.debug(f"not parsed [{sourceTime}]")
                sourceTime = time.localtime()

            # "24:00" on a written date is the end of that day. This is done
            # before the context is merged into the one that called us, so
            # that the caller does not move the same time to the next day again
            if ctx.dateWritten and ctx.endOfDay:
                sourceTime = self._nextDay(sourceTime)
                ctx.endOfDay = False

        if not isinstance(sourceTime, time.struct_time):
            sourceTime = time.struct_time(sourceTime)

        if nested:
            self._nested.results[key] = (sourceTime, pdtContext(ctx.accuracy))

        return self._parseResult(sourceTime, ctx, version)

    def _parseResult(self, sourceTime, ctx, version):
        version = self.version if version is None else version
        if version == VERSION_CONTEXT_STYLE:
            return sourceTime, ctx
        else:
            return sourceTime, ctx.dateTimeFlag

    def inc(self, source=None, month=None, year=None):
        """
        Takes the given C{source} date, or current date if none is
        passed, and increments it according to the values passed in
        by month and/or year.

        This routine is needed because Python's C{timedelta()} function
        does not allow for month or year increments.

        @type  source: datetime or struct_time
        @param source: Value to increment, defaulting to local time
        @type  month:  float or integer
        @param month:  optional number of months to increment
        @type  year:   float or integer
        @param year:   optional number of years to increment

        @rtype:  datetime
        @return: C{source} incremented by the number of months and/or years
        """
        if source is None:
            source = time.localtime()
        if isinstance(source, time.struct_time):
            source = datetime.datetime(*source[:6])

        yr = source.year
        mth = source.month
        dy = source.day

        try:
            month = float(month)
        except (TypeError, ValueError):
            month = 0

        try:
            year = float(year)
        except (TypeError, ValueError):
            year = 0
        finally:
            month += year * 12
            year = 0

        subMi = 0.0
        maxDay = 0
        if month:
            mi = int(month)
            subMi = month - mi

            y = int(mi / 12.0)
            m = mi - y * 12

            mth = mth + m
            if mth < 1:  # cross start-of-year?
                y -= 1  # yes - decrement year
                mth += 12  # and fix month
            elif mth > 12:  # cross end-of-year?
                y += 1  # yes - increment year
                mth -= 12  # and fix month

            yr += y

            # if the day ends up past the last day of
            # the new month, set it to the last day
            maxDay = self.ptc.daysInMonth(mth, yr)
            if dy > maxDay:
                dy = maxDay
        else:
            # Even adding a zero timedelta resets fold during a repeated hour.
            return source

        if yr > datetime.MAXYEAR or yr < datetime.MINYEAR:
            raise OverflowError("year is out of range")

        d = source.replace(year=yr, month=mth, day=dy)
        if subMi:
            d += datetime.timedelta(days=subMi * maxDay)
        return source + (d - source)

    def _includeDayOfMonth(self, text, matches, unit):
        """
        Move the start of the modifier that ends C{matches} back to a day of
        the month in front of it, as in "25th of last month". Used by L{nlp()}
        so that L{parse()} is given the day too.

        @type  text:    string
        @param text:    the text given to L{nlp()}, with its punctuation, so that
                        the day in "until the 5th. Next month" is left alone
        @type  matches: list
        @param matches: the matches before C{unit}
        @type  unit:    list
        @param unit:    the match of the unit after the modifier
        """
        modifier = matches[-1]
        # "past" is read as "last"
        word = "last" if modifier[2] == "past" else modifier[2]
        if (
            unit[2] not in self.ptc.units["months"]
            or word not in self.ptc.Modifiers
            or word == "end of"
        ):
            return
        # "3 of last month's orders" is a quantity
        if re.match(r"['\u2019]s\b", text[unit[1] :], re.IGNORECASE):
            return
        start = matches[-2][1] if len(matches) > 1 else 0
        m = self.ptc._cre_dayofmonth.search(text[start : modifier[0]].rstrip())
        if m is not None:
            modifier[0] = start + m.start()

    def _datedTimeRanges(self, text, matches, groups, sourceTime):
        # Look for a written date and clock followed by a clock on its own.
        # A modifier or a second date gives the group its own meaning.
        positions = {group[2:4]: i for i, group in enumerate(groups)}
        for i in range(2, len(matches)):
            date, first, last = matches[i - 2 : i + 1]
            if (
                date[4] not in ("dateStr", "dateStd")
                or first[4] != "timeStd"
                or last[4] != "timeStd"
            ):
                continue
            left = positions.get((date[0], first[1]))
            right = positions.get((last[0], last[1]))
            if left is None or right is None:
                continue

            gap = text[first[1] : last[0]]
            if gap.strip() != self.ptc.rangeSep:
                continue
            # "23 May 2017 14:00-16:00" is a range. Leave a possible
            # UTC offset such as "2020-12-31 23:00-05:00" alone.
            if not gap[-1].isspace() and (date[4] == "dateStd" or gap[0].isspace()):
                continue
            if (
                self.max_parse_length is not None
                and last[1] - date[0] > self.max_parse_length
            ):
                continue

            # Read the day separately. A range starting at 24:00 starts on
            # the written day, unlike a standalone date ending in 24:00.
            day, ctx = self.parse(date[2], sourceTime, VERSION_CONTEXT_STYLE)
            if not ctx.dateWritten:
                continue
            # Resolve the clocks at the epoch. Advancing the written date
            # with gmtime() can fail on Windows, e.g. for an overnight
            # range in 1901. Apply the resulting day change in Python.
            clocks = text[first[0] : last[1]]
            start, end, flag = self.evalRanges(clocks, time.gmtime(0))
            if flag == 2:
                first_dt = datetime.datetime(*day[:3], *start[3:6])
                last_dt = datetime.datetime(*day[:3], *end[3:6])
                if start[:3] != end[:3] and last_dt.date() < datetime.date.max:
                    last_dt += datetime.timedelta(days=1)
                groups[left] = (first_dt, *groups[left][1:])
                groups[right] = (last_dt, *groups[right][1:])

    def _durationSize(self, match):
        """
        Return the position of the unit of a duration found by L{nlp()} in the
        units of the locale, which are ordered from seconds to years.
        """
        words = re.split(r"[\W\d_]+", re.sub(self.ptc.RE_ANDAHALF, "", match[2]))
        for size, names in enumerate(self.ptc.units.values()):
            if words[-1] in names:
                return size
        return None

    def _findAgo(self, text, matches, first, index):
        """
        Return the index of the "ago" that ends the duration which goes on at
        C{index}, as in "1 day, 2 hours and 30 minutes ago", or None. The
        arguments are those of L{_continuesDuration()}.
        """
        joined = []
        size = self._durationSize(matches[index - 1])
        while index < len(matches) and matches[index][4] in ("units", "qunits"):
            # "1 hour, 2 hours ago" is a list, not a duration
            smaller = self._durationSize(matches[index])
            if size is None or smaller is None or size <= smaller:
                return None
            size = smaller
            joined += text[matches[index - 1][1] : matches[index][0]].split()
            index += 1
        if (
            index == len(matches)
            or text[matches[index - 1][1] : matches[index][0]].strip()
        ):
            return None
        ago = matches[index][2]
        if ago not in self._ago_joiners or any(
            match[4] not in ("units", "qunits") or re.match(r"in\s|-", match[2])
            for match in matches[first:index]
        ):
            return None
        joiners = self.ptc.locale.ignore + self._ago_joiners[ago]
        tokens = re.findall(r"\w+|\S", " ".join(joined).lower())
        return index if all(token in joiners for token in tokens) else None

    def _continuesAfterIn(self, text, matches, first, index):
        """
        Test if the match at C{index} belongs to the duration after "in". The
        arguments are those of L{_continuesDuration()}.
        """
        gap = re.findall(
            r"\w+|\S", text[matches[index - 1][1] : matches[index][0]].lower()
        )
        # "vor 1 Stunde und 30 Minuten" and "há 1 hora e 30 minutos"
        # use the same conjunctions as _leadingDurations().
        joiner = self._past_joiners.get(matches[first][2])
        if joiner:
            if gap != [joiner]:
                return False
        elif any(token not in self.ptc.locale.ignore for token in gap):
            return False
        if matches[index][4] not in ("units", "qunits") or re.match(
            r"in\s", matches[index][2]
        ):
            return False
        for match in reversed(matches[first:index]):
            if joiner and match is matches[first]:
                break
            if match[4] not in ("units", "qunits"):
                return False
            if re.match(r"in\s+[^\s-]", match[2]):
                break
        else:
            return False

        # "in 1 hour, 2 hours and 3 hours" is a list, not a duration
        size, smaller = map(self._durationSize, matches[index - 1 : index + 1])
        if size is None or smaller is None or size <= smaller:
            return False

        # "30 minutes before noon" has its own meaning
        while (
            index + 1 < len(matches)
            and not text[matches[index][1] : matches[index + 1][0]].strip()
        ):
            index += 1
            if matches[index][4] == "modifier":
                return False
        return True

    def _continuesDuration(self, text, matches, first, index):
        """
        Test if the match at C{index} belongs to the duration before it, as in
        "in 2 hours and 30 minutes". Used by L{nlp()}, which gives its text, its
        matches and the index of the first match of the current group.
        """
        # the last match that would be parsed together with this one
        last = self._findAgo(text, matches, first, index)
        if last is None and not self._continuesAfterIn(text, matches, first, index):
            return False
        last = last or index
        while (
            last + 1 < len(matches)
            and not text[matches[last][1] : matches[last + 1][0]].strip()
        ):
            last += 1
        return (
            self.max_parse_length is None
            or matches[last][1] - matches[first][0] <= self.max_parse_length
        )

    def nlp(self, inputString, sourceTime=None, version=None):
        """Utilizes parse() after making judgements about what datetime
        information belongs together.

        It makes logical groupings based on proximity and returns a parsed
        datetime for each matched grouping of datetime text, along with
        location info within the given inputString.

        @type  inputString: string
        @param inputString: natural language text to evaluate
        @type  sourceTime:  struct_time
        @param sourceTime:  C{struct_time} value to use as the base
        @type  version:     integer
        @param version:     style version, default will use L{Calendar}
                            parameter version value

        @rtype:  tuple or None
        @return: tuple of tuples in the format (parsed_datetime as
                 datetime.datetime, flags as int, start_pos as int,
                 end_pos as int, matched_text as string) or None if there
                 were no matches
        """

        self._check_length(inputString, self.max_nlp_length, "nlp")

        orig_inputstring = inputString
        # Do not join matches into a date too long for parse().
        if self.max_parse_length is None or len(inputString) <= self.max_parse_length:
            inputString = self._cardinalDayAsNumber(inputString)

        # replace periods at the end of sentences w/ spaces
        # opposed to removing them altogether in order to
        # retain relative positions (identified by alpha, period, space).
        # this is required for some of the regex patterns to match
        # (each of these substitutions needs a period or a quote, so skip them
        # without one)
        if "." in inputString:
            inputString = re.sub(r"(\w)(\.)(\s)", r"\1 \3", inputString)
        # "İ".lower() is two characters long, which moves everything after it
        inputString = inputString.replace("İ", "I").lower()
        if "'" in inputString or '"' in inputString:
            inputString = self._shortYearsAfterComma(inputString)
            inputString = re.sub(r'(\w)(\'|")(\s|$)', r"\1 \3", inputString)
            inputString = re.sub(r'(\s|^)(\'|")(\w)', r"\1 \3", inputString)
        inputString = self._pastAsFrom(inputString)

        startpos = 0  # the start position in the inputString during the loop
        hasMonth = True  # false once no month name is left in the text

        # list of lists in format:
        # [startpos, endpos, matchedstring, flags, type]
        matches = []
        # Scan for ISO timestamps once rather than searching the remaining
        # prose for them again after each ordinary date or time match.
        if "t" in inputString:
            iso_matches = _W3DTF_TOKEN_RX.finditer(inputString)
        else:
            iso_matches = iter(())
        iso_match = next(iso_matches, None)

        # Match localized phrases before parse() expands them, keeping NLP offsets.
        time_pattern = self.ptc._cre_time
        extra_times = self.ptc.locale.re_values.get("nlptime")
        if self._hourAfterAt(inputString):
            extra_times = f"{extra_times}|{_AT_HOUR_RX.pattern}"
        if extra_times:
            time_pattern = re.compile(
                f"{time_pattern.pattern}|{extra_times}", time_pattern.flags
            )

        while startpos < len(inputString):
            # empty match
            leftmost_match = [0, 0, None, 0, None]

            # Modifier like next\prev..
            m = self.ptc._cre_modifier.search(inputString[startpos:])
            if m is not None:
                if leftmost_match[1] == 0 or leftmost_match[0] > m.start() + startpos:
                    leftmost_match[0] = m.start() + startpos
                    leftmost_match[1] = m.end() + startpos
                    leftmost_match[2] = m.group()
                    leftmost_match[3] = 0
                    leftmost_match[4] = "modifier"
                    # "send it by eod" needs no other date or time. German has
                    # the word without a meaning (0)
                    word = m.group()
                    if word in ("eod", "eom", "eoy") and self.ptc.Modifiers[word]:
                        leftmost_match[3] = 2

            # Quantity + Units
            m = self.ptc._cre_units.search(inputString[startpos:])
            if m is not None:
                debug and logging.debug("CRE_UNITS matched")
                if self._UnitsTrapped(inputString[startpos:], m, "units"):
                    debug and logging.debug("day suffix trapped by unit match")
                else:
                    if (
                        leftmost_match[1] == 0
                        or leftmost_match[0] > m.start("qty") + startpos
                    ):
                        leftmost_match[0] = m.start("qty") + startpos
                        leftmost_match[1] = m.end("qty") + startpos
                        leftmost_match[2] = m.group("qty")
                        leftmost_match[3] = 3
                        leftmost_match[4] = "units"

                        if (
                            m.start("qty") > 0
                            and inputString[startpos + m.start("qty") - 1] == "-"
                        ):
                            leftmost_match[0] = leftmost_match[0] - 1
                            leftmost_match[2] = "-" + leftmost_match[2]

            # Quantity + Units
            m = self.ptc._cre_qunits.search(inputString[startpos:])
            if m is not None:
                debug and logging.debug("CRE_QUNITS matched")
                if self._UnitsTrapped(inputString[startpos:], m, "qunits"):
                    debug and logging.debug("day suffix trapped by qunit match")
                else:
                    if (
                        leftmost_match[1] == 0
                        or leftmost_match[0] > m.start("qty") + startpos
                    ):
                        leftmost_match[0] = m.start("qty") + startpos
                        leftmost_match[1] = m.end("qty") + startpos
                        leftmost_match[2] = m.group("qty")
                        leftmost_match[3] = 3
                        leftmost_match[4] = "qunits"

                        if (
                            m.start("qty") > 0
                            and inputString[startpos + m.start("qty") - 1] == "-"
                        ):
                            leftmost_match[0] = leftmost_match[0] - 1
                            leftmost_match[2] = "-" + leftmost_match[2]

            # CRE_DATE3 only matches around a month name: once the rest of the
            # text has none, it cannot match again
            hasMonth = hasMonth and self.ptc._cre_monthname.search(
                inputString, startpos
            )
            m = self.ptc._cre_date3.search(inputString[startpos:]) if hasMonth else None
            # NO LONGER NEEDED, THE REGEXP HANDLED MTHNAME NOW
            # for match in self.ptc._cre_date3.finditer(inputString[startpos:]):
            # to prevent "HH:MM(:SS) time strings" expressions from
            # triggering this regex, we checks if the month field exists
            # in the searched expression, if it doesn't exist, the date
            # field is not valid
            #     if match.group('mthname'):
            #         m = self.ptc._cre_date3.search(inputString[startpos:],
            #                                       match.start())
            #         break

            # String date format
            if m is not None:
                if (
                    leftmost_match[1] == 0
                    or leftmost_match[0] > m.start("date") + startpos
                ):
                    leftmost_match[0] = m.start("date") + startpos
                    leftmost_match[1] = m.end("date") + startpos
                    leftmost_match[2] = m.group("date")
                    leftmost_match[3] = 1
                    leftmost_match[4] = "dateStr"

            # Standard date format
            m = self.ptc._cre_date.search(inputString[startpos:])
            if m is not None:
                if (
                    leftmost_match[1] == 0
                    or leftmost_match[0] > m.start("date") + startpos
                ):
                    leftmost_match[0] = m.start("date") + startpos
                    leftmost_match[1] = m.end("date") + startpos
                    leftmost_match[2] = m.group("date")
                    leftmost_match[3] = 1
                    leftmost_match[4] = "dateStd"

            # Natural language day strings
            m = self.ptc._cre_day.search(inputString[startpos:])
            if m is not None:
                if leftmost_match[1] == 0 or leftmost_match[0] > m.start() + startpos:
                    leftmost_match[0] = m.start() + startpos
                    leftmost_match[1] = m.end() + startpos
                    leftmost_match[2] = m.group()
                    leftmost_match[3] = 1
                    leftmost_match[4] = "dayStr"

            # Weekday
            m = self.ptc._cre_weekday.search(inputString[startpos:])
            if m is not None:
                if inputString[startpos:] not in self.ptc.dayOffsets:
                    if (
                        leftmost_match[1] == 0
                        or leftmost_match[0] > m.start() + startpos
                    ):
                        leftmost_match[0] = m.start() + startpos
                        leftmost_match[1] = m.end() + startpos
                        leftmost_match[2] = m.group()
                        leftmost_match[3] = 1
                        leftmost_match[4] = "weekdy"

            # Natural language time strings
            m = time_pattern.search(inputString[startpos:])
            if m is not None:
                if leftmost_match[1] == 0 or leftmost_match[0] > m.start() + startpos:
                    leftmost_match[0] = m.start() + startpos
                    leftmost_match[1] = m.end() + startpos
                    leftmost_match[2] = m.group()
                    leftmost_match[3] = 2
                    leftmost_match[4] = "timeStr"

            # HH:MM(:SS) am/pm time strings
            if self.ptc.locale.usesMeridian:
                m = self.ptc._cre_timehms2.search(inputString[startpos:])
                if m is not None:
                    if (
                        leftmost_match[1] == 0
                        or leftmost_match[0] > m.start("hours") + startpos
                    ):
                        leftmost_match[0] = m.start("hours") + startpos
                        leftmost_match[1] = m.end("meridian") + startpos
                        # Without the final dot, "p.m" only matches up to "p".
                        dotted = re.match(
                            r"\.m\b\.?",
                            orig_inputstring[leftmost_match[1] :],
                            re.IGNORECASE,
                        )
                        if dotted is not None:
                            leftmost_match[1] += dotted.end()
                        leftmost_match[2] = inputString[
                            leftmost_match[0] : leftmost_match[1]
                        ]
                        leftmost_match[3] = 2
                        leftmost_match[4] = "meridian"

            # HH:MM(:SS) time strings
            m = self.ptc._cre_timehms.search(inputString[startpos:])
            if m is not None:
                if (
                    leftmost_match[1] == 0
                    or leftmost_match[0] > m.start("hours") + startpos
                ):
                    leftmost_match[0] = m.start("hours") + startpos
                    if m.group("seconds") is not None:
                        leftmost_match[1] = m.end("seconds") + startpos
                    else:
                        leftmost_match[1] = m.end("minutes") + startpos
                    leftmost_match[2] = inputString[
                        leftmost_match[0] : leftmost_match[1]
                    ]
                    leftmost_match[3] = 2
                    leftmost_match[4] = "timeStd"

            # Units only; must be preceded by a modifier
            if len(matches) > 0 and matches[-1][3] == 0:
                m = self.ptc._cre_units_only.search(inputString[startpos:])
                # Ensure that any match is immediately preceded by the
                # modifier. "Next is the word 'month'" should not parse as a
                # date while "next month" should
                if (
                    m is not None
                    and inputString[startpos : startpos + m.start()].strip() == ""
                ):
                    debug and logging.debug(f"CRE_UNITS_ONLY matched [{m.group()}]")
                    if (
                        leftmost_match[1] == 0
                        or leftmost_match[0] > m.start() + startpos
                    ):
                        leftmost_match[0] = m.start() + startpos
                        leftmost_match[1] = m.end() + startpos
                        leftmost_match[2] = m.group()
                        leftmost_match[3] = 3
                        leftmost_match[4] = "unitsOnly"

            # An ISO timestamp already denotes a whole date and time; do
            # not mistake its year for a four-digit clock.
            while iso_match is not None and iso_match.start() < startpos:
                iso_match = next(iso_matches, None)
            if iso_match is not None and (
                leftmost_match[1] == 0 or iso_match.start() <= leftmost_match[0]
            ):
                leftmost_match = [
                    iso_match.start(),
                    iso_match.end(),
                    iso_match.group(),
                    1,
                    "iso",
                ]

            # Only extend a duration's modifier. A standalone "now" in prose
            # (including "from now on") is not an NLP match.
            if (
                leftmost_match[4] == "modifier"
                and leftmost_match[2] in ("from", "before", "after")
                and matches
                and matches[-1][4] in ("units", "qunits")
                and not inputString[matches[-1][1] : leftmost_match[0]].strip()
            ):
                now = _re_join(tuple(self.ptc.re_values["now"]))
                suffix = re.match(rf"\s+(?:{now})\b", inputString[leftmost_match[1] :])
                if suffix:
                    leftmost_match[1] += suffix.end()
                    leftmost_match[2] += suffix.group()
                    leftmost_match[3] = 2
                    leftmost_match[4] = "timeStr"

            # set the start position to the end pos of the leftmost match
            startpos = leftmost_match[1]

            # nothing was detected
            # so break out of the loop
            if startpos == 0:
                startpos = len(inputString)
            else:
                if leftmost_match[3] > 0 and leftmost_match[4] != "iso":
                    m = self.ptc._cre_nlp_prefix.search(
                        inputString[: leftmost_match[0]] + " " + str(leftmost_match[3])
                    )
                    if m is not None:
                        leftmost_match[0] = m.start("nlp_prefix")
                        leftmost_match[2] = inputString[
                            leftmost_match[0] : leftmost_match[1]
                        ]
                if leftmost_match[4] == "unitsOnly":
                    self._includeDayOfMonth(orig_inputstring, matches, leftmost_match)
                matches.append(leftmost_match)

        # Current-period modifiers such as "this" and "end of" need a
        # following time expression; they cannot modify a preceding duration.
        for i in range(len(matches) - 1, -1, -1):
            match = matches[i]
            if match[3] == 0 and self.ptc.Modifiers.get(match[2], 0) == 0:
                if (
                    i + 1 == len(matches)
                    or inputString[match[1] : matches[i + 1][0]].strip()
                ):
                    del matches[i]

        # find matches in proximity with one another and
        # return all the parsed values
        proximity_matches = []
        if len(matches) > 1:
            combined = ""
            from_match_index = 0
            date = matches[0][3] == 1
            time = matches[0][3] == 2
            units = matches[0][3] == 3
            for i in range(1, len(matches)):
                # test proximity (are there characters between matches?)
                endofprevious = matches[i - 1][1]
                begofcurrent = matches[i][0]
                # A weekday can qualify a date, as in "Monday August 5th".
                adjacent_dates = matches[i - 1][3] == matches[i][3] == 1
                weekday = matches[i - 1][4] == "weekdy"
                weekday_date = weekday and matches[i][4] in ("dateStr", "dateStd")
                gap = orig_inputstring[endofprevious:begofcurrent]
                # "5pm on the last day of next month" is one time on that day.
                # A time that already has a date stays on its own.
                before_end_of = (
                    time
                    and not (date or units)
                    and matches[i][2].startswith(("end of", "last day of"))
                    and gap.lower().split() in (["on"], ["the"], ["on", "the"])
                )
                # "a las" joins a day and a clock without extending a standalone clock.
                day_and_time = (
                    matches[i - 1][4] == "dayStr"
                    and matches[i][3] == 2
                    and gap.lower().split()
                    == self.ptc.locale.re_values.get("timeconnector")
                )
                separate = (
                    gap.strip()
                    and not day_and_time
                    and not before_end_of
                    and not self._continuesDuration(
                        orig_inputstring, matches, from_match_index, i
                    )
                )
                # parse() recognizes an ISO timestamp as a whole string,
                # so do not concatenate it with a neighbouring group.
                iso_boundary = matches[i - 1][4] == "iso" or matches[i][4] == "iso"
                if separate or iso_boundary or (adjacent_dates and not weekday_date):
                    if date or time or units:
                        combined = orig_inputstring[
                            matches[from_match_index][0] : matches[i - 1][1]
                        ]
                        parsed_datetime, flags = self.parse(
                            combined, sourceTime, version
                        )
                        proximity_matches.append(
                            (
                                datetime.datetime(*parsed_datetime[:6]),
                                flags,
                                matches[from_match_index][0],
                                matches[i - 1][1],
                                combined,
                            )
                        )
                    # Start a new group at the current match.
                    from_match_index = i
                    date = matches[i][3] == 1
                    time = matches[i][3] == 2
                    units = matches[i][3] == 3
                    continue
                else:
                    if matches[i][3] == 1:
                        date = True
                    if matches[i][3] == 2:
                        time = True
                    if matches[i][3] == 3:
                        units = True

            # check last
            # we have enough to make a datetime
            if date or time or units:
                combined = orig_inputstring[
                    matches[from_match_index][0] : matches[len(matches) - 1][1]
                ]
                parsed_datetime, flags = self.parse(combined, sourceTime, version)
                proximity_matches.append(
                    (
                        datetime.datetime(*parsed_datetime[:6]),
                        flags,
                        matches[from_match_index][0],
                        matches[len(matches) - 1][1],
                        combined,
                    )
                )

        elif len(matches) == 0:
            return None
        else:
            if matches[0][3] == 0:  # not enough info to parse
                return None
            else:
                combined = orig_inputstring[matches[0][0] : matches[0][1]]
                parsed_datetime, flags = self.parse(matches[0][2], sourceTime, version)
                proximity_matches.append(
                    (
                        datetime.datetime(*parsed_datetime[:6]),
                        flags,
                        matches[0][0],
                        matches[0][1],
                        combined,
                    )
                )

        if len(proximity_matches) > 1 and self.ptc.rangeSep in orig_inputstring:
            self._datedTimeRanges(
                orig_inputstring, matches, proximity_matches, sourceTime
            )
        return tuple(proximity_matches)


def _initSymbols(ptc):
    """
    Initialize symbols and single character constants.
    """
    # build am and pm lists to contain
    # original case, lowercase, first-char and dotted
    # versions of the meridian text
    ptc.am = ["", ""]
    ptc.pm = ["", ""]
    for idx, xm in enumerate(ptc.locale.meridian[:2]):
        # 0: am
        # 1: pm
        target = ["am", "pm"][idx]
        setattr(ptc, target, [xm])
        target = getattr(ptc, target)
        if xm:
            lxm = xm.lower()
            target.extend(
                (xm[0], "{}.{}.".format(*xm), lxm, lxm[0], "{}.{}.".format(*lxm))
            )


class Constants:
    """
    Default set of constants for parsedatetime.

    A locale bundled with parsedatetime (see C{pdtLocales}) always uses its
    own data.  If PyICU is present and C{localeID} is not a bundled locale,
    then the class will try to get PyICU to return it.  If C{localeID} is
    None or if the locale does not exist within PyICU, then each of the
    locales defined in C{fallbackLocales} is tried in order.

    If PyICU is not present or none of the specified locales can be used,
    then the class will initialize itself to the en_US locale.

    if PyICU is not present or not requested, only the locales defined by
    C{pdtLocales} will be searched.

    A C{UserWarning} is given if a C{localeID} was requested and one of the
    other locales had to be used in its place.

    The compiled patterns (C{CRE_DATE3} and the other C{CRE_*} attributes),
    C{cre_source}, C{cre_keys} and C{re_option} are deprecated: reading or
    assigning one gives a C{DeprecationWarning}, and they will be removed in
    parsedatetime 3.0.
    """

    def __init__(self, localeID=None, usePyICU=True, fallbackLocales=("en_US",)):
        self.localeID = localeID
        self.fallbackLocales = list(fallbackLocales)

        if "en_US" not in self.fallbackLocales:
            self.fallbackLocales.append("en_US")

        # define non-locale specific constants
        self.locale = None
        self.usePyICU = usePyICU

        # starting cache of leap years
        # daysInMonth will add to this if during
        # runtime it gets a request for a year not found
        self._leapYears = list(range(1904, 2097, 4))

        self.Second = 1
        self.Minute = 60  # 60 * self.Second
        self.Hour = 3600  # 60 * self.Minute
        self.Day = 86400  # 24 * self.Hour
        self.Week = 604800  # 7   * self.Day
        self.Month = 2592000  # 30  * self.Day
        self.Year = 31536000  # 365 * self.Day

        self._DaysInMonthList = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
        self.rangeSep = "-"
        self.BirthdayEpoch = 50

        # When True the starting time for all relative calculations will come
        # from the given SourceTime, otherwise it will be self.StartHour

        self.StartTimeFromSourceTime = False

        # The hour of the day that will be used as the starting time for all
        # relative calculations when self.StartTimeFromSourceTime is False

        self.StartHour = 9

        # YearParseStyle controls how we parse "Jun 12", i.e. dates that do
        # not have a year present.  The default is to compare the date given
        # to the current date, and if prior, then assume the next year.
        # Setting this to 0 will prevent that.

        self.YearParseStyle = 1

        # DOWParseStyle controls how we parse "Tuesday"
        # If the current day was Thursday and the text to parse is "Tuesday"
        # then the following table shows how each style would be returned
        # -1, 0, +1
        #
        # Current day marked as ***
        #
        #          Sun Mon Tue Wed Thu Fri Sat
        # week -1
        # current         -1,0     ***
        # week +1          +1
        #
        # If the current day was Monday and the text to parse is "Tuesday"
        # then the following table shows how each style would be returned
        # -1, 0, +1
        #
        #          Sun Mon Tue Wed Thu Fri Sat
        # week -1           -1
        # current      *** 0,+1
        # week +1

        self.DOWParseStyle = 1

        # CurrentDOWParseStyle controls how we parse "Friday"
        # If the current day was Friday and the text to parse is "Friday"
        # then the following table shows how each style would be returned
        # True/False. This also depends on DOWParseStyle.
        #
        # Current day marked as ***
        #
        # DOWParseStyle = 0
        #          Sun Mon Tue Wed Thu Fri Sat
        # week -1
        # current                      T,F
        # week +1
        #
        # DOWParseStyle = -1
        #          Sun Mon Tue Wed Thu Fri Sat
        # week -1                       F
        # current                       T
        # week +1
        #
        # DOWParseStyle = +1
        #
        #          Sun Mon Tue Wed Thu Fri Sat
        # week -1
        # current                       T
        # week +1                       F

        self.CurrentDOWParseStyle = False

        # ICU only fills in locales that are not bundled: get_icu() builds on
        # the English word lists, so it would replace the words of a bundled
        # locale with English ones (#515)
        if (
            self.usePyICU
            and self.localeID is not None
            and self.localeID not in pdtLocales
        ):
            self.locale = get_icu(self.localeID)

            if self.locale.icu is None:
                self.usePyICU = False
                self.locale = None

        if self.locale is None:
            if self.localeID not in pdtLocales:
                for localeId in range(0, len(self.fallbackLocales)):
                    self.localeID = self.fallbackLocales[localeId]
                    if self.localeID in pdtLocales:
                        break

                # localeID is still the caller's value; None means no request
                if localeID is not None:
                    warnings.warn(
                        "locale %r is not available, using %r instead"
                        % (localeID, self.localeID),
                        stacklevel=2,
                    )

            self.locale = pdtLocales[self.localeID]

        if self.locale is not None:

            def _getLocaleDataAdjusted(localeData):
                return _locale_words(tuple(localeData))

            def re_join(g):
                return _re_join(tuple(g))

            mths = _getLocaleDataAdjusted(self.locale.Months)
            smths = _getLocaleDataAdjusted(self.locale.shortMonths)
            swds = _getLocaleDataAdjusted(self.locale.shortWeekdays)
            wds = _getLocaleDataAdjusted(self.locale.Weekdays)

            # escape any regex special characters that may be found
            self.locale.re_values["months"] = re_join(mths)
            self.locale.re_values["shortmonths"] = re_join(smths)
            self.locale.re_values["days"] = re_join(wds)
            self.locale.re_values["shortdays"] = re_join(swds)
            # Match the whole phrase even with extra spaces, e.g. "pasado  mañana".
            self.locale.re_values["dayoffsets"] = re_join(
                self.locale.dayOffsets
            ).replace(r"\ ", r"\s+")
            self.locale.re_values["numbers"] = _number_words_pattern(self.locale)
            self._number_parts = ""
            self.locale.re_values["ordinals"] = re_join(self.locale.ordinals).replace(
                r"\ ", r"\s+"
            )
            self.locale.re_values["decimal_mark"] = re.escape(self.locale.decimal_mark)
            self.locale.re_values["thousands_mark"] = re.escape(
                "," if self.locale.decimal_mark == "." else "."
            )

            units = [
                unit for units in self.locale.units.values() for unit in units
            ]  # flatten
            units.sort(key=len, reverse=True)  # longest first
            self.locale.re_values["units"] = re_join(units)
            # "{units}|{qunits}" repeated, as in "1h30m", matches the same text
            # in several ways when the two lists share a word, such as "m", and
            # a failed match tries them all: time doubled with every quantity.
            # Each word is listed once.
            qunits = [
                w for w in self.locale.re_values.get("qunits", "").split("|") if w
            ]
            all_units = sorted(dict.fromkeys(units + qunits), key=len, reverse=True)
            self.locale.re_values["all_units"] = re_join(all_units)
            # Portuguese "dez" is the number 10 and also short for "dezembro": it
            # is not the month in "em dez dias"
            self.locale.re_values["notnumber"] = ""
            if any(name in self.locale.numbers for name in smths):
                self.locale.re_values["notnumber"] = (
                    r"(?!(?:{numbers})\s+(?:{units})\b)".format(**self.locale.re_values)
                )
            self.locale.re_values["modifiers"] = re_join(self.locale.Modifiers)
            self.locale.re_values["sources"] = re_join(self.locale.re_sources)

            # For distinguishing numeric dates from times, look for timeSep
            # and meridian, if specified in the locale
            self.locale.re_values["timecomponents"] = re_join(
                self.locale.timeSep + self.locale.meridian
            )
            # a separator followed by a space and a digit ("May 27: 3pm") ends
            # a date and does not start a time
            self.locale.re_values["notdatesep"] = r"(?!(?:%s)\s+\d)" % re_join(
                self.locale.timeSep
            )

            # build weekday offsets - yes, it assumes the Weekday and
            # shortWeekday lists are in the same order and Mon..Sun
            # (Python style)
            def _buildOffsets(offsetDict, localeData, indexStart):
                offsetDict.update(_locale_offsets(tuple(localeData), indexStart))

            _buildOffsets(self.locale.WeekdayOffsets, self.locale.Weekdays, 0)
            _buildOffsets(self.locale.WeekdayOffsets, self.locale.shortWeekdays, 0)

            # build month offsets - yes, it assumes the Months and shortMonths
            # lists are in the same order and Jan..Dec
            _buildOffsets(self.locale.MonthOffsets, self.locale.Months, 1)
            _buildOffsets(self.locale.MonthOffsets, self.locale.shortMonths, 1)

        _initSymbols(self)

        # TODO: add code to parse the date formats and build the regexes up
        # from sub-parts, find all hard-coded uses of date/time separators

        # not being used in code, but kept in case others are manually
        # utilizing this regex for their own purposes
        self.RE_DATE4 = r"""(?P<date>
                                (
                                    (
                                        (?P<day>\d\d?)
                                        (?P<suffix>{daysuffix})?
                                        (,)?
                                        (\s)*
                                    )
                                    (?P<mthname>
                                        \b({months}|{shortmonths})\b
                                    )\s*
                                    (?P<year>\d\d
                                        (\d\d)?
                                    )?
                                )
                            )""".format(**self.locale.re_values)

        # still not completely sure of the behavior of the regex and
        # whether it would be best to consume all possible irrelevant
        # characters before the option groups (but within the {1,3} repetition
        # group or inside of each option group, as it currently does
        # however, right now, all tests are passing that were,
        # including fixing the bug of matching a 4-digit year as ddyy
        # when the day is absent from the string
        # "5 of May" and, where a locale sets these, "5 de mayo de 2027"
        self.locale.re_values.setdefault("dayofmonth", "of")
        self.locale.re_values.setdefault("yearprefix", "")

        # the month name CRE_DATE3 needs, used to skip it when there is none
        self.RE_MONTHNAME = r"(?:{months}|{shortmonths})\b".format(
            **self.locale.re_values
        )

        # The (?<!\s) in front of each \s+ below lets a match start only at the first
        # space of a run of whitespace. Starting in the middle of the run can only
        # match what the first space already covers, and trying every space made
        # a long run of spaces take time that grows with the square of its length.
        self.RE_DATE3 = r"""(?P<date>
                                # "Room 12 25-Dec-2026": the 12 is not the day, the 25 is, and
                                # in "at 1730 25-Dec-2026" the 1730 is not the year
                                (?!(?<!\s)(?:(?:{days}|{shortdays})\.?,)?\s*
                                    (?:\d\d?(?:{daysuffix}|)|\d{{4}})
                                    \s+\d\d?-(?:{months}|{shortmonths})-\d\d)
                                (?:
                                    (?:^|(?<!\s)\s+|(?<=[(\[])|\b(?:{days}|{shortdays})\.?,\s*)
                                    (?P<day>
                                        [1-9]|[012]\d|3[01]
                                        |(?:{ordinals})(?=\s+of\s+(?:{months}|{shortmonths})\b)
                                    )
                                    (?P<suffix>{daysuffix}|)\b
                                    (?!\s*{notdatesep}(?:{timecomponents}))
                                    (?:\s+(?:{dayofmonth})(?=\s+(?:{months}|{shortmonths})\b))?
                                    |
                                    # Hyphens are only read in "25-Dec-2026" and "25-Dec-26": both of them
                                    # need the day to have matched already, which (?(day)...|$-^) checks. The
                                    # "$-^" branch can never match, so without a day the hyphen is not accepted.
                                    # The first hyphen must follow a digit and be followed by a month name, a
                                    # hyphen and a year, so "dec 25-jan 5" and "3-may be late" are unchanged;
                                    # the second must follow a letter.
                                    (?:^|(?<!\s)\s+|(?<=[(\[])|(?(day)(?<=\d)-(?=(?:{months}|{shortmonths})
                                            -\d\d(?:\d\d|)\b(?!\s*{notdatesep}(?:{timecomponents})))|$-^))
                                    {notnumber}
                                    (?P<mthname>
                                        {months}|{shortmonths}
                                    )\b
                                    (?:\.(?=,?\s+{yearprefix}\d|,\d{{4}}\b))?
                                    # "July the 4th", but not "in July the 2nd week"
                                    (?:\s+the(?=\s+(?:[1-9]|[12]\d|3[01])(?:{daysuffix})\b
                                                (?!\s+(?:{units})\b)))?
                                    |
                                    # A comma only comes before the year if the month does too, so that
                                    # the 12 in "Closed, 12 Feb 2051" is the day.
                                    # As in rangeYear, a four-digit year can touch the comma.
                                    (?:(?(mthname),?|)(?<!\s)\s+{yearprefix}
                                     |(?(mthname),(?=\d{{4}}\b)|$-^)
                                     |(?(day)(?<=[^\W\d])-|$-^))
                                    (?P<year>\d\d(?:\d\d|))\b
                                    (?!\s*{notdatesep}(?:{timecomponents}))
                                ){{1,3}}
                                (?(mthname)|$-^)
                            )""".format(**self.locale.re_values)

        # not being used in code, but kept in case others are manually
        # utilizing this regex for their own purposes
        self.RE_MONTH = r"""(\s+|^)
                            (?P<month>
                                (
                                    (?P<mthname>
                                        \b({months}|{shortmonths})\b
                                    )
                                    (\s*
                                        (?P<year>(\d{{4}}))
                                    )?
                                )
                            )
                            (?=\s+|$|[^\w])""".format(**self.locale.re_values)

        self.RE_WEEKDAY = r"""\b
                              (?:
                                  {days}|{shortdays}
                              )
                              \b""".format(**self.locale.re_values)

        self.RE_NUMBER = r"(\b(?:{numbers})\b|\d{{1,3}}(?:{thousands_mark}\d{{3}})+(?:{decimal_mark}\d+)?|\d+(?:{decimal_mark}\d+|)|(?<!\w){decimal_mark}\d+)".format(
            **self.locale.re_values
        )

        self.RE_SPECIAL = r"(?P<special>^[{specials}]+)\s+".format(
            **self.locale.re_values
        )

        self.RE_UNITS_ONLY = r"""\b({units})\b""".format(**self.locale.re_values)

        # A quantity may be followed by the next one without a space, as in "1h30m"
        qty_end = r"""(?:\b|(?=(?:(?:\d{{1,3}}(?:{thousands_mark}\d{{3}})+(?:{decimal_mark}\d+)?|\d+(?:{decimal_mark}\d+|))(?:{all_units}))+\b))"""

        # ".5 hours" has no word boundary in front of it
        qty_start = r"""(?:\b|(?<!\w)(?={decimal_mark}\d))"""

        # "an hour and a half". Not in "1 day and a half hour", where the half
        # belongs to the unit after it.
        self.RE_ANDAHALF = ""
        # "two and a half hours". The unit must be plural: "a half hour" is a
        # duration of its own, as in "Jan 5 and a half hour later".
        numberHalf = ""
        durationEnd = ""
        if self.locale.re_values.get("andahalf"):
            self.RE_ANDAHALF = (
                r"\s+{andahalf}(?![\w-])(?!\s+(?:an?\s+)?(?:{units})\b)".format(
                    **self.locale.re_values
                )
            )
            numberHalf = r"(?P<half>\s+{andahalf}(?=\s+(?:{units})\b(?<=s)))?".format(
                **self.locale.re_values
            )
            # only one half: after the number, or else after the unit
            durationEnd = rf"(?(half)|{self.RE_ANDAHALF})"
        self.RE_HALFDURATION = (
            r"""(?<![\w.,:])
                (?P<qty>\d{{1,3}}(?:{thousands_mark}\d{{3}})+(?:{decimal_mark}\d+)?|\d*{decimal_mark}\d+|\d+|(?:{numbers})\b){numberhalf}
                (?P<units>\s*(?:{units}))\b""".format(
                numberhalf=numberHalf, **self.locale.re_values
            )
            + durationEnd
        )

        self.RE_UNITS = (
            qty_start
            + r"""(?P<qty>
                                -?
                                (?:
                                    (?:\d{{1,3}}(?:{thousands_mark}\d{{3}})+(?:{decimal_mark}\d+)?|\d*{decimal_mark}\d+|\d+|(?:{numbers})\b){numberhalf}\s*
                                    # no number: "the day after tomorrow"
                                    # "week from tuesday", but not "last week from tuesday" or
                                    # "week from monday to friday"
                                    |(?<!last\s)(?<!past\s)(?<!this\s)(?<!next\s)
                                     (?<!the\s)(?<!all\s)(?<!each\s)(?<!every\s)
                                     (?=(?:day|week|month|year)\s+from
                                        \s+(?:{dayoffsets}|{days}|{shortdays})\b
                                        (?!\s*(?:-|to\b|until\b|till\b|through\b)))
                                    |(?=(?:second|minute|hour|day|week|month|year)
                                        \s+(?:before|after)
                                        \s+(?:(?:this|next|last)\s+)?
                                        (?:\d|(?:{dayoffsets}|{days}|{shortdays}
                                               |{months}|{shortmonths}|{sources})\b))
                                )
                                (?P<units>{units})
                                (?:{half})?
                            )"""
            + qty_end
        ).format(half=self.RE_ANDAHALF, numberhalf=numberHalf, **self.locale.re_values)

        # One \s after a number word, not \s+, because the \s* that follows takes
        # the rest of the run: with both, a long run of spaces could be split
        # between them in every possible way, and trying them all took time that
        # grew with the square of the run's length.
        self.RE_QUNITS = (
            qty_start
            + r"""(?P<qty>
                                 -?
                                 (?:\d{{1,3}}(?:{thousands_mark}\d{{3}})+(?:{decimal_mark}\d+)?|\d*{decimal_mark}\d+|\d+|(?:{numbers})\s)\s*
                                 (?P<qunits>{qunits})
                             )"""
            + qty_end
        ).format(**self.locale.re_values)

        self.RE_QTY_JOINED = r"""\b(?:(?:\d{{1,3}}(?:{thousands_mark}\d{{3}})+(?:{decimal_mark}\d+)?|\d+(?:{decimal_mark}\d+|))(?:{all_units}))+\b""".format(
            **self.locale.re_values
        )

        # "last day of next month" is the end of that month. It is only read
        # that way when a month or year follows, so "last day" on its own
        # still means the day before.
        lastDayOf = ""
        if "end of" in self.locale.Modifiers:
            lastDayOf = (
                r"last\s+day\s+of(?:\s+the)?"
                r"(?=\s+(?:(?:this|next|last|previous|prev)\s+)?"
                r"(?:month|year|{months}|{shortmonths})\b)|"
                # "end of the month of March"
                r"end\s+of\s+(?:the\s+)?month\s+of"
                r"(?=\s+(?:(?:this|next|last|previous|prev)\s+)?"
                r"(?:{months}|{shortmonths})\b)|"
                # "end of the month", but not "end of the road" or
                # "end of the month before last"
                r"end\s+of\s+the"
                r"(?=\s+(?:(?:this|next|last|previous|prev)\s+)?"
                r"(?:day|week|month|year)\b"
                r"(?!\s+(?:of|(?:after|before)\s+(?:next|last))\b))|"
            ).format(**self.locale.re_values)

        # Only treat "past" as "last" before a duration. In "past noon"
        # or "an hour past due" it must not become a modifier in parse or nlp.
        past = ""
        if "last" in self.locale.Modifiers:
            past = r"past(?=\s+(?:{number}{numberhalf}\s*)?(?:{units})\b)|".format(
                number=self.RE_NUMBER,
                numberhalf=numberHalf,
                **self.locale.re_values,
            )

        # Portuguese "há" also means "there is", so it is only read as "ago"
        # before a duration.
        ago = ""
        modifiers = self.locale.re_values["modifiers"]
        if "há" in self.locale.Modifiers:
            ago = r"h[áa](?=\s+{number}\s*(?:{units})\b)|".format(
                number=self.RE_NUMBER, **self.locale.re_values
            )
            modifiers = "|".join(
                re.escape(m) for m in self.locale.Modifiers if m not in ("há", "ha")
            )

        self.RE_MODIFIER = r"""\b(?:
                                   {lastdayof}{past}{ago}{modifiers}
                               )\b""".format(
            lastdayof=lastDayOf,
            past=past,
            ago=ago,
            **dict(self.locale.re_values, modifiers=modifiers),
        )

        # "past" in front of a date or time, which is read as "from" when a
        # duration comes before it: "5 minutes past noon", "2 days past friday".
        self.RE_PAST = r"""(?<!\s)(?P<space>\s+)past
                           (?=\s+(?:(?:this|next|last)\s+)?(?:
                               {sources}|{dayoffsets}|{days}|{shortdays}
                               |{months}|{shortmonths}
                               |\d\d?{timeseparator}\d\d|\d\d?/\d\d?
                               |\d\d?\s*(?:{meridian})
                           )\b)""".format(
            **{"meridian": "(?!)", **self.locale.re_values}
        )

        self.RE_TIMEHMS = r"""([\s(\["'-]|^)
                              (?P<hours>\d\d?)
                              (?P<tsep>{timeseparator}|)
                              (?P<minutes>\d\d)
                              (?:(?P=tsep)
                                  (?P<seconds>\d\d
                                      (?:[\.,]\d+)?
                                  )
                              )?\b""".format(**self.locale.re_values)

        self.RE_TIMEHMS2 = r"""([\s(\["'-]|^)
                               (?P<hours>\d\d?)
                               (?:
                                   (?P<tsep>{timeseparator}|)
                                   (?P<minutes>\d\d?)
                                   (?:(?P=tsep)
                                       (?P<seconds>\d\d?
                                           (?:[\.,]\d+)?
                                       )
                                   )?
                               )?""".format(**self.locale.re_values)

        # 1, 2, and 3 here refer to the type of match date, time, or units
        self.RE_NLP_PREFIX = r"""\b(?P<nlp_prefix>
                                  (on)
                                  (\s)+1
                                  |
                                  (at|in)
                                  (\s)+2
                                  |
                                  (in)
                                  (\s)+3
                                 )$"""

        if "meridian" in self.locale.re_values:
            self.RE_TIMEHMS2 += r"\s*(?P<meridian>{meridian})(?!\w)".format(
                **self.locale.re_values
            )
        else:
            self.RE_TIMEHMS2 += r"\b"

        # Always support common . and - separators
        dateSeps = "".join(re.escape(s) for s in self.locale.dateSep + ["-", "."])

        self.RE_DATE = r"""([\s(\["'-]|^)
                           (?P<date>
                                \d\d?[{0}]\d\d?(?:[{0}]\d\d(?:\d\d)?)?
                                |
                                \d{{4}}[{0}]\d\d?[{0}]\d\d?
                                |
                                (?<!-){ordinal}(?![+-]|[.,:]\d)
                                |
                                (?<![+-]){basic}(?![\w:+-]|[.,]\d)
                            )
                           \b""".format(
            dateSeps, ordinal=_ORDINAL_DATE, basic=_BASIC_DATE
        )

        self.RE_DATE2 = r"[{}]".format(dateSeps)

        assert "dayoffsets" in self.locale.re_values

        self.RE_DAY = r"""\b
                          (?:
                              {dayoffsets}
                          )
                          \b""".format(**self.locale.re_values)

        self.RE_DAY2 = r"""(?P<day>\d\d?)
                           (?P<suffix>{daysuffix})?
                       """.format(**self.locale.re_values)

        # Explicit days before a relative month, e.g. "7th", "7 of" or "first day of".
        self.RE_DAYOFMONTH = r"""\b(?:
                                     (?P<day>0?[1-9]|[12]\d|3[01])
                                     (?:(?=\w)(?:{daysuffix})(?:\s+of)?|\s+of)
                                    |(?P<ordinal>{ordinals})\s+day\s+of
                                 )$""".format(**self.locale.re_values)

        self.RE_TIME = r"""\b
                           (?:
                               {sources}
                           )
                           \b""".format(**self.locale.re_values)

        self.RE_REMAINING = r"\s+"

        # Regex for date/time ranges
        # (?<!\s) lets a match start only at the first space of a whitespace run;
        # starting in the middle can match nothing the first space does not cover.
        rtime_body = r"""(\d\d?){timeseparator}
                         (\d\d)
                         ({timeseparator}(\d\d))?""".format(**self.locale.re_values)
        self.RE_RTIMEHMS = r"((?<!\s)\s*)" + rtime_body + r"(\s*|$)"

        rtime2_body = r"""(\d\d?)
                          ({timeseparator}(\d\d?))?
                          ({timeseparator}(\d\d?))?""".format(**self.locale.re_values)

        # French has no am or pm. An empty pattern would match after any number,
        # so that "1/2 - 5/2" was a range of times, and (?!) never matches.
        meridian = self.locale.re_values.get("meridian") or r"(?!)"
        rtime2_body += rf"\s*({meridian})(?!\w)"
        self.RE_RTIMEHMS2 = r"((?<!\s)\s*)" + rtime2_body
        # Keep the empty group so numbered groups match RE_RTIMEHMS2 while the
        # \s* after rangeseparator owns all whitespace between the two sides.
        rtime2_rhs = r"()" + rtime2_body

        self.RE_RDATE = r"(\d+([%s]\d+)+)" % dateSeps
        rangeMonth = r"\b(?:{months}|{shortmonths})\b\.?".format(
            **self.locale.re_values
        )
        rangeDay = r"\b(?:0?[1-9]|[12]\d|3[01])(?:{daysuffix})?\b".format(
            **self.locale.re_values
        )
        rangeYear = r"(?:,\s*|\s+)\d{4}\b"
        if self.locale.re_values["yearprefix"]:
            # "5 de enero de 2027"
            rangeYear = r"(?:,\s*|\s+(?:del?\s+)?)\d{4}\b"
        # "5th of January", Spanish "5 de enero" and German "5. Januar"
        rangeDayFirst = (
            rf"{rangeDay}(?:\.|\s+(?:{self.locale.re_values['dayofmonth']})\b)?"
            rf"\s+{rangeMonth}"
        )
        self.RE_RDATE3 = (
            rf"(?:{rangeDayFirst}|{rangeMonth}(?:\s+{rangeDay})?)"
            rf"(?:{rangeYear})?"
        )

        # "06/07/06 - 08/09/06"
        self.DATERNG1 = r"{0}\s*{rangeseparator}\s*{0}".format(
            self.RE_RDATE, **self.locale.re_values
        )

        # "march 31 - june 1st, 2006"
        self.DATERNG2 = r"{0}\s*{rangeseparator}\s*{0}".format(
            self.RE_RDATE3, **self.locale.re_values
        )

        # "march 1rd -13th", but not "25-dec-27", which evalRanges() reads as
        # "25 - dec - 27", and not the "dec-20" of "dec-2027". The number in
        # "dec 28 - 17:00", "28 dec - 5pm" or "28 dec - 17h" is not a day.
        self.DATERNG3 = (
            r"(?!(?<=\d\s-\s){2}\s-\s){0}\s*{rangeseparator}\s*(\d\d?)(?!\d)"
            r"(?!{timeseparator}\d|\s*(?:{meridian}|{hours})\b)"
            r"(?:\s*(rd|st|nd|th))?(?:{1})?"
        ).format(
            self.RE_RDATE3,
            rangeYear,
            rangeMonth,
            hours=_re_alternation(self.locale.units["hours"]),
            **dict(self.locale.re_values, meridian=meridian),
        )

        # "25 - 31 December"; the only named month belongs to both days.
        self.DATERNG4 = r"{0}\.?\s*{rangeseparator}\s*{1}(?:{2})?".format(
            rangeDay, rangeDayFirst, rangeYear, **self.locale.re_values
        )

        # "4:00:55 pm - 5:90:44 am", '4p-5p'
        # The right side drops (?<!\s) and its \s* (and left sides of TIMERNG2/4
        # drop the extra \s* before rangeseparator) so whitespace around the
        # separator is never split across adjacent \s* quantifiers.
        self.TIMERNG1 = r"{0}\s*{rangeseparator}\s*{1}".format(
            self.RE_RTIMEHMS2, rtime2_rhs, **self.locale.re_values
        )

        # "5:15 - 5:45pm" is for TIMERNG4. Check meridian before (\s*|$) so a
        # long run of spaces ending in am/pm is rejected in one scan instead of
        # backtracking across every split.
        rtime_rhs_end = (
            r"()"
            + rtime_body
            + r"(?!\s*(?:{meridian})\b)(\s*|$)(?!{timeseparator})".format(
                **dict(self.locale.re_values, meridian=meridian)
            )
        )
        self.TIMERNG2 = r"{0}{rangeseparator}\s*{1}".format(
            self.RE_RTIMEHMS, rtime_rhs_end, **self.locale.re_values
        )

        # "4-5pm "
        self.TIMERNG3 = r"\d\d?\s*{rangeseparator}\s*{0}".format(
            rtime2_rhs, **self.locale.re_values
        )

        # "4:30-5pm "
        self.TIMERNG4 = r"{0}{rangeseparator}\s*{1}".format(
            self.RE_RTIMEHMS, rtime2_rhs, **self.locale.re_values
        )

        self._re_option = re.IGNORECASE + re.VERBOSE
        self._cre_source = {
            "CRE_SPECIAL": self.RE_SPECIAL,
            "CRE_NUMBER": self.RE_NUMBER,
            "CRE_UNITS": self.RE_UNITS,
            "CRE_UNITS_ONLY": self.RE_UNITS_ONLY,
            "CRE_HALFDURATION": self.RE_HALFDURATION,
            "CRE_ANDAHALF": self.locale.re_values.get("andahalf") or "",
            "CRE_QUNITS": self.RE_QUNITS,
            "CRE_QTY_JOINED": self.RE_QTY_JOINED,
            "CRE_MODIFIER": self.RE_MODIFIER,
            "CRE_PAST": self.RE_PAST,
            "CRE_TIMEHMS": self.RE_TIMEHMS,
            "CRE_TIMEHMS2": self.RE_TIMEHMS2,
            "CRE_DATE": self.RE_DATE,
            "CRE_DATE2": self.RE_DATE2,
            "CRE_DATE3": self.RE_DATE3,
            "CRE_MONTHNAME": self.RE_MONTHNAME,
            "CRE_DAYOFMONTH": self.RE_DAYOFMONTH,
            "CRE_DATE4": self.RE_DATE4,
            "CRE_MONTH": self.RE_MONTH,
            "CRE_WEEKDAY": self.RE_WEEKDAY,
            "CRE_DAY": self.RE_DAY,
            "CRE_DAY2": self.RE_DAY2,
            "CRE_TIME": self.RE_TIME,
            "CRE_REMAINING": self.RE_REMAINING,
            "CRE_RTIMEHMS": self.RE_RTIMEHMS,
            "CRE_RTIMEHMS2": self.RE_RTIMEHMS2,
            "CRE_RDATE": self.RE_RDATE,
            "CRE_RDATE3": self.RE_RDATE3,
            "CRE_TIMERNG1": self.TIMERNG1,
            "CRE_TIMERNG2": self.TIMERNG2,
            "CRE_TIMERNG3": self.TIMERNG3,
            "CRE_RANGESEP": self.locale.re_values["rangeseparator"],
            "CRE_TIMERNG4": self.TIMERNG4,
            "CRE_DATERNG1": self.DATERNG1,
            "CRE_DATERNG2": self.DATERNG2,
            "CRE_DATERNG3": self.DATERNG3,
            "CRE_DATERNG4": self.DATERNG4,
            "CRE_NLP_PREFIX": self.RE_NLP_PREFIX,
        }
        self._cre_keys = set(self._cre_source.keys())

        # Minimal pattern matching any unit token substring so
        # _partialParseUnits/_partialParseQUnits can skip heavy regexes cheaply.
        units_all = sorted(
            {u.lower() for vals in self.units.values() for u in vals}, key=len
        )
        minimal = []
        for u in units_all:
            if not any(m in u for m in minimal):
                minimal.append(u)
        singles = [u for u in minimal if len(u) == 1]
        parts = []
        if singles:
            parts.append("[" + "".join(re.escape(c) for c in singles) + "]")
        parts.extend(re.escape(u) for u in minimal if len(u) > 1)
        self._cre_unit_token = re.compile("|".join(parts), re.IGNORECASE)

    def _numberValue(self, words):
        """
        Return the value of a number written in words, or None if C{words} is
        not a number in this locale.

        A compound is the sum of the words it is made of, except that a word
        before a hundred multiplies it: "deux cent quatre-vingt-dix-sept" is
        2 * 100 + 80 + 10 + 7.
        """
        numbers = self.locale.numbers
        if words in numbers:
            return numbers[words]
        if not self.locale.number_compounds or not re.fullmatch(
            self.locale.re_values["numbers"], words
        ):
            return None
        if not self._number_parts:
            self._number_parts = _re_alternation(numbers)
        value = 0
        # any kind of space may separate the words
        for part in re.findall(self._number_parts, " ".join(words.split())):
            number = numbers[part]
            value = value * number if value and number == 100 else value + number
        return value

    # The compiled patterns, the dict they are built from and the flags are kept
    # under private names. The public CRE_* names, cre_source, cre_keys and
    # re_option still work and refer to the same things, but they are
    # deprecated and will be removed in 3.0 (#467).
    @property
    def re_option(self):
        _deprecated("re_option")
        return self._re_option

    @re_option.setter
    def re_option(self, value):
        _deprecated("re_option")
        self._re_option = value

    @property
    def cre_source(self):
        _deprecated("cre_source")
        return self._cre_source

    @cre_source.setter
    def cre_source(self, value):
        _deprecated("cre_source")
        self._cre_source = value

    @property
    def cre_keys(self):
        _deprecated("cre_keys")
        return self._cre_keys

    @cre_keys.setter
    def cre_keys(self, value):
        _deprecated("cre_keys")
        self._cre_keys = value

    def __getattr__(self, name):
        # Only called when normal lookup fails. It reads __dict__ directly so
        # that a half-built object (copy, pickle) cannot send this into a loop.
        # The locale names come first: they are not stored on the instance, so
        # parse() gets here for each of them on every call.
        locale = self.__dict__.get("locale")
        if locale is not None and name in locale.locale_keys:
            return getattr(locale, name)
        keys = self.__dict__.get("_cre_keys", ())
        if name.startswith("_cre_") and "CRE_" + name[5:].upper() in keys:
            value = re.compile(
                self._cre_source["CRE_" + name[5:].upper()], self._re_option
            )
            setattr(self, name, value)
            return value
        raise AttributeError(name)

    def daysInMonth(self, month, year):
        """
        Take the given month (1-12) and a given year (4 digit) return
        the number of days in the month adjusting for leap year as needed
        """
        result = None
        debug and logging.debug(f"daysInMonth({month}, {year})")
        if month > 0 and month <= 12:
            result = self._DaysInMonthList[month - 1]

            if month == 2:
                if year in self._leapYears:
                    result += 1
                else:
                    if calendar.isleap(year):
                        self._leapYears.append(year)
                        result += 1

        return result

    def getSource(self, sourceKey, sourceTime=None):
        """
        GetReturn a date/time tuple based on the giving source key
        and the corresponding key found in self.re_sources.

        The current time is used as the default and any specified
        item found in self.re_sources is inserted into the value
        and the generated dictionary is returned.
        """
        if sourceKey not in self.re_sources:
            return None

        if sourceTime is None:
            (yr, mth, dy, hr, mn, sec, wd, yd, isdst) = time.localtime()
        else:
            (yr, mth, dy, hr, mn, sec, wd, yd, isdst) = sourceTime

        defaults = {"yr": yr, "mth": mth, "dy": dy, "hr": hr, "mn": mn, "sec": sec}

        source = self.re_sources[sourceKey]

        values = {}

        for key, default in defaults.items():
            values[key] = source.get(key, default)

        return (
            values["yr"],
            values["mth"],
            values["dy"],
            values["hr"],
            values["mn"],
            values["sec"],
            wd,
            yd,
            isdst,
        )


def _deprecated(name):
    # stacklevel 3: this function, the property, then the caller's own line
    warnings.warn(
        "Constants.%s is deprecated and will be removed in parsedatetime 3.0" % name,
        DeprecationWarning,
        stacklevel=3,
    )


def _cre_property(name):
    private = "_cre_" + name[4:].lower()

    def get(self):
        _deprecated(name)
        return getattr(self, private)

    def set(self, value):
        _deprecated(name)
        setattr(self, private, value)

    return property(get, set, doc="the compiled %s pattern (deprecated)" % name)


# The public CRE_* names refer to the private patterns, and assigning to one
# replaces the pattern in use, but both are deprecated (#467). They are
# properties so that reading or assigning any other attribute of a Constants
# costs nothing extra.
_CRE_NAMES = (
    "CRE_SPECIAL",
    "CRE_NUMBER",
    "CRE_UNITS",
    "CRE_UNITS_ONLY",
    "CRE_HALFDURATION",
    "CRE_ANDAHALF",
    "CRE_QUNITS",
    "CRE_QTY_JOINED",
    "CRE_MODIFIER",
    "CRE_PAST",
    "CRE_TIMEHMS",
    "CRE_TIMEHMS2",
    "CRE_DATE",
    "CRE_DATE2",
    "CRE_DATE3",
    "CRE_MONTHNAME",
    "CRE_DAYOFMONTH",
    "CRE_DATE4",
    "CRE_MONTH",
    "CRE_WEEKDAY",
    "CRE_DAY",
    "CRE_DAY2",
    "CRE_TIME",
    "CRE_REMAINING",
    "CRE_RTIMEHMS",
    "CRE_RTIMEHMS2",
    "CRE_RDATE",
    "CRE_RDATE3",
    "CRE_TIMERNG1",
    "CRE_TIMERNG2",
    "CRE_TIMERNG3",
    "CRE_RANGESEP",
    "CRE_TIMERNG4",
    "CRE_DATERNG1",
    "CRE_DATERNG2",
    "CRE_DATERNG3",
    "CRE_DATERNG4",
    "CRE_NLP_PREFIX",
)
for _name in _CRE_NAMES:
    setattr(Constants, _name, _cre_property(_name))
del _name
