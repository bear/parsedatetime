import time

import parsedatetime as p


def test_repeated_modifier_does_not_recurse_quadratically():
    cal = p.Calendar()
    source = (2026, 12, 25, 12, 0, 0, 4, 359, 0)
    # Warm up regex compilation before timing.
    cal.parse("tomorrow", source)

    start = time.perf_counter()
    result, ctx = cal.parse("before " * 142, source)
    elapsed = time.perf_counter() - start
    assert not ctx.hasDateOrTime
    assert result[:6] == source[:6]
    assert elapsed < 0.15, f"expected linear parse, took {elapsed:.3f}s"

    # Modifiers followed by an unknown word and a date still find the date.
    for phrase in (
        "before meeting tomorrow",
        "next foo tomorrow",
        "before last meeting tomorrow",
    ):
        found, found_ctx = cal.parse(phrase, source)
        assert found_ctx.hasDate, phrase
        assert found[:3] == (2026, 12, 26), phrase
