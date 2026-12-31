from datetime import date, datetime

import pytest

import parsedatetime as pdt


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("anteayer", date(2024, 2, 28)),
        ("antes de ayer", date(2024, 2, 28)),
        ("antes  de ayer", date(2024, 2, 28)),
        ("antier", date(2024, 2, 28)),
        ("ayer", date(2024, 2, 29)),
        ("hoy", date(2024, 3, 1)),
        ("mañana", date(2024, 3, 2)),
        ("pasado mañana", date(2024, 3, 3)),
        ("pasado  mañana", date(2024, 3, 3)),
    ],
)
def test_spanish_relative_day_words(text, expected):
    cal = pdt.Calendar(pdt.Constants("es", usePyICU=False))
    source = datetime(2024, 3, 1, 12)
    result, status = cal.parseDT(text, source)
    assert status.hasDate
    assert result.date() == expected
    matches = cal.nlp(text, source)
    assert [(m[0].date(), m[4]) for m in matches] == [(expected, text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("miércoles", datetime(2024, 3, 6, 12)),
        ("miercoles", datetime(2024, 3, 6, 12)),
        ("sábado", datetime(2024, 3, 2, 12)),
        ("sabado", datetime(2024, 3, 2, 12)),
    ],
)
def test_spanish_weekdays_without_accents(text, expected):
    cal = pdt.Calendar(pdt.Constants("es", usePyICU=False))
    source = datetime(2024, 3, 1, 12)
    result, status = cal.parseDT(text, source)
    assert result == expected
    assert status.hasDate and not status.hasTime
    matches = cal.nlp(text, source)
    assert [(m[0], m[4]) for m in matches or ()] == [(expected, text)]


@pytest.mark.parametrize(
    ("text", "day", "hour"),
    [
        ("esta mañana", 1, 6),
        ("la mañana", 1, 6),
        ("por mañana", 1, 6),
        ("de mañana", 1, 6),
        ("mañana por la mañana", 2, 6),
        ("mañana a las 5pm", 2, 17),
        ("mañana a las 3", 2, 3),
        ("mañana a las 5 pm", 2, 17),
        ("pasado mañana a las 15", 3, 15),
    ],
)
def test_spanish_morning_and_clock_times(text, day, hour):
    cal = pdt.Calendar(pdt.Constants("es", usePyICU=False))
    source = datetime(2024, 3, 1, 12)
    expected = datetime(2024, 3, day, hour)
    result, status = cal.parseDT(text, source)
    assert result == expected
    assert status.hasTime
    assert status.hasDate == (day != 1)
    matches = cal.nlp(text, source)
    assert [(m[0], m[4]) for m in matches] == [(expected, text)]
