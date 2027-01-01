import time

import parsedatetime as p


def test_parse_without_unit_tokens_skips_unit_regexes():
    cal = p.Calendar()
    source = (2026, 12, 25, 12, 0, 0, 4, 359, 0)
    cal.parse("tomorrow", source)

    for label, text in (("1-2 x250", "1-2 " * 250), ("1-2 a x160", "1-2 a " * 160)):
        start = time.perf_counter()
        cal.parse(text, source)
        elapsed = time.perf_counter() - start
        assert elapsed < 0.12, f"{label} took {elapsed:.3f}s"

    # Inputs with unit words continue to parse as before.
    r1, ctx1 = cal.parse("in 3 days", source)
    assert ctx1.hasDate and r1[:3] == (2026, 12, 28)
    r2, ctx2 = cal.parse("2h30m", source)
    assert ctx2.hasTime and r2[3:5] == (14, 30)
