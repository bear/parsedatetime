import parsedatetime as p


class _CountingPattern:
    def __init__(self, pattern):
        self._pattern = pattern
        self.calls = 0

    def search(self, *args, **kwargs):
        self.calls += 1
        return self._pattern.search(*args, **kwargs)


def test_parse_without_unit_tokens_skips_unit_regexes():
    cal = p.Calendar()
    source = (2026, 12, 25, 12, 0, 0, 4, 359, 0)

    units_spy = _CountingPattern(cal.ptc._cre_units)
    qunits_spy = _CountingPattern(cal.ptc._cre_qunits)
    cal.ptc._cre_units = units_spy
    cal.ptc._cre_qunits = qunits_spy

    for text in ("1-2 " * 250, "1-2 a " * 160):
        cal.parse(text, source)
    assert units_spy.calls == 0
    assert qunits_spy.calls == 0

    # Inputs with unit words continue to parse as before.
    r1, ctx1 = cal.parse("in 3 days", source)
    assert ctx1.hasDate and r1[:3] == (2026, 12, 28)
    r2, ctx2 = cal.parse("2h30m", source)
    assert ctx2.hasTime and r2[3:5] == (14, 30)
    assert units_spy.calls > 0
