from datetime import datetime, timedelta, timezone

import pytest

from parsedatetime import Calendar, Constants

REFERENCE = datetime(2026, 12, 23, 12)
WRITTEN = datetime(2020, 12, 13, 15, 45, 25)


def calendar(locale='en_US'):
    return Calendar(Constants(locale, usePyICU=False))


def offset(hours, minutes=0):
    return timezone(timedelta(hours=hours, minutes=minutes))


@pytest.mark.parametrize('text', [
    '2020-12-13T15:45:25',
    '2020-12-13T15:45:25Z',
    '2020-12-13T15:45:25+01:00',
    '2020-12-13T15:45:25-0500',
    '2020-12-13T15:45:25+01',
    '2020-12-13T15:45:25.123Z',
    '2020-12-13T15:45:25,5',
    '2020-12-13t15:45:25z',
    '  2020-12-13T15:45:25Z  ',
])
def test_parse_keeps_the_date_and_time_as_written(text):
    time_struct, _ = calendar().parse(text, sourceTime=REFERENCE)
    assert datetime(*time_struct[:6]) == WRITTEN


def test_parse_without_seconds():
    time_struct, _ = calendar().parse('2020-12-13T15:45Z', sourceTime=REFERENCE)
    assert datetime(*time_struct[:6]) == datetime(2020, 12, 13, 15, 45)


@pytest.mark.parametrize('text, spaced', [
    ('2020-12-13T15:45:25Z', '2020-12-13 15:45:25'),
    ('2020-12-13T15:45', '2020-12-13 15:45'),
])
def test_context_is_the_same_as_for_the_spaced_form(text, spaced):
    assert calendar().parseDT(text, REFERENCE)[1] == \
        calendar().parseDT(spaced, REFERENCE)[1]


def test_flag_style_result_is_a_date_and_time():
    _, flag = calendar().parseDT('2020-12-13T15:45:25Z', REFERENCE, version=1)
    assert flag == 3


@pytest.mark.parametrize('text, expected_offset', [
    ('2020-12-13T15:45:25Z', timezone.utc),
    ('2020-12-13t15:45:25z', timezone.utc),
    ('2020-12-13T15:45:25+01:00', offset(1)),
    ('2020-12-13T15:45:25-0500', offset(-5)),
    ('2020-12-13T15:45:25+05:30', offset(5, 30)),
    ('2020-12-13T15:45:25+01', offset(1)),
    ('2020-12-13T15:45:25.123Z', timezone.utc),
])
def test_parseDT_uses_the_offset_in_the_string(text, expected_offset):
    result, _ = calendar().parseDT(text, REFERENCE)
    assert result == WRITTEN.replace(tzinfo=expected_offset)
    assert result.utcoffset() == expected_offset.utcoffset(None)


def test_parseDT_converts_to_the_given_tzinfo():
    result, _ = calendar().parseDT('2020-12-13T15:45:25Z', REFERENCE,
                                   tzinfo=offset(-5))
    assert result == datetime(2020, 12, 13, 10, 45, 25, tzinfo=offset(-5))
    assert result.utcoffset() == timedelta(hours=-5)

    result, _ = calendar().parseDT('2020-12-13T15:45:25+01:00', REFERENCE,
                                   tzinfo=offset(9))
    assert result == datetime(2020, 12, 13, 23, 45, 25, tzinfo=offset(9))


def test_parseDT_without_a_zone_in_the_string_labels_the_given_tzinfo():
    result, _ = calendar().parseDT('2020-12-13T15:45:25', REFERENCE,
                                   tzinfo=offset(-5))
    assert result == WRITTEN.replace(tzinfo=offset(-5))

    result, _ = calendar().parseDT('2020-12-13T15:45:25', REFERENCE)
    assert result == WRITTEN
    assert result.tzinfo is None


def test_other_text_does_not_get_an_offset():
    result, _ = calendar().parseDT('2020-12-13 15:45:25', REFERENCE)
    assert result == WRITTEN
    assert result.tzinfo is None


def test_in_another_locale():
    result, _ = calendar('de_DE').parseDT('2020-12-13T15:45:25Z', REFERENCE)
    assert result == WRITTEN.replace(tzinfo=timezone.utc)


@pytest.mark.parametrize('text', [
    'meet 2020-12-13T15:45Z',
    '2020-12-13T',
    '2020-12-13T15',
    '2020-12-13T15:45:25Z and more',
    '20201213T154525Z',
])
def test_text_that_is_not_a_whole_iso_8601_string_is_left_alone(text):
    # These are not rewritten, so they keep the result they had before and
    # get no offset.
    result, _ = calendar().parseDT(text, REFERENCE)
    assert result.replace(tzinfo=None) != WRITTEN
    assert result.tzinfo is None
