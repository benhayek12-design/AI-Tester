from solution import from_roman, to_roman


def _raises(fn, arg):
    try:
        fn(arg)
    except ValueError:
        return True
    except Exception:
        return False
    return False


def test_basic_values():
    assert [to_roman(n) for n in (1, 4, 9, 14, 40, 90, 400, 900)] == ["I", "IV", "IX", "XIV", "XL", "XC", "CD", "CM"]


def test_known_years():
    assert to_roman(1994) == "MCMXCIV"
    assert to_roman(2026) == "MMXXVI"
    assert to_roman(3999) == "MMMCMXCIX"


def test_parse_known():
    assert from_roman("MCMXCIV") == 1994
    assert from_roman("XLII") == 42
    assert from_roman("MMMCMXCIX") == 3999


def test_round_trip_all():
    for n in range(1, 4000):
        assert from_roman(to_roman(n)) == n, n


def test_to_roman_range_errors():
    assert _raises(to_roman, 0)
    assert _raises(to_roman, 4000)
    assert _raises(to_roman, -5)


def test_to_roman_type_errors():
    assert _raises(to_roman, 3.0)
    assert _raises(to_roman, "12")
    assert _raises(to_roman, True)


def test_from_roman_rejects_non_standard():
    for bad in ("IIII", "IC", "VX", "MMMM", "IIV", "XM", "VV", "DD"):
        assert _raises(from_roman, bad), bad


def test_from_roman_rejects_junk():
    for bad in ("", "iv", "ABC", "X I", "12"):
        assert _raises(from_roman, bad), bad
