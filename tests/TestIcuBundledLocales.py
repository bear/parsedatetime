# Copyright 2004-2026 Mike Taylor
# SPDX-License-Identifier: Apache-2.0

"""
A bundled locale keeps its own data when PyICU is installed (#515)
"""

import datetime

import pytest

import parsedatetime as pdt

NOW = datetime.datetime(2026, 6, 1, 12, 0, 0).timetuple()


@pytest.fixture
def icu_calls(monkeypatch):
    calls = []

    def fake(locale):
        calls.append(locale)
        raise AssertionError("get_icu() should not run")

    monkeypatch.setattr(pdt, "get_icu", fake)
    return calls


@pytest.mark.parametrize("name", pdt.pdt_locales.locales)
def test_bundled_locale_does_not_ask_icu(icu_calls, name):
    ptc = pdt.Constants(name, usePyICU=True)
    assert ptc.localeID == name
    assert ptc.locale is pdt.pdtLocales[name]
    assert icu_calls == []


def test_no_locale_is_the_bundled_en_US(icu_calls):
    ptc = pdt.Constants(usePyICU=True)
    assert ptc.localeID == "en_US"
    assert icu_calls == []


def test_unbundled_locale_asks_icu(monkeypatch):
    calls = []

    class NoIcu:
        icu = None

    monkeypatch.setattr(pdt, "get_icu", lambda locale: calls.append(locale) or NoIcu())
    with pytest.warns(UserWarning):
        ptc = pdt.Constants("it_IT", usePyICU=True)
    assert calls == ["it_IT"]
    assert ptc.localeID == "en_US"


@pytest.mark.parametrize(
    "name, text",
    [
        ("fr_FR", "demain"),
        ("fr_FR", "dans 3 jours"),
        ("de_DE", "morgen"),
        ("de_DE", "in 3 tagen"),
        ("es", "15 enero 2027"),
        ("nl_NL", "morgen"),
    ],
)
def test_bundled_words_parse_with_icu_installed(name, text):
    pytest.importorskip("icu")
    cal = pdt.Calendar(pdt.Constants(name, usePyICU=True))
    plain = pdt.Calendar(pdt.Constants(name, usePyICU=False))
    result = cal.parse(text, NOW)
    assert result[1].accuracy
    assert result == plain.parse(text, NOW)


def test_unbundled_locale_gets_icu_names():
    pytest.importorskip("icu")
    ptc = pdt.Constants("it_IT", usePyICU=True)
    assert ptc.locale.icu is not None
    result = pdt.Calendar(ptc).parse("10 gennaio 2027", NOW)
    assert result[0][:3] == (2027, 1, 10)
