import inspect
import time

import solution
from solution import evaluate


def _raises(exc, text):
    try:
        evaluate(text)
    except exc:
        return True
    except Exception:
        return False
    return False


def test_precedence():
    assert evaluate("1 + 2 * 3") == 7
    assert evaluate("(1 + 2) * 3") == 9


def test_left_associative():
    assert evaluate("10 - 4 - 3") == 3
    assert evaluate("100 / 10 / 5") == 2


def test_power_right_associative():
    assert evaluate("2^3^2") == 512


def test_unary_minus():
    assert evaluate("-2^2") == -4
    assert evaluate("(-2)^2") == 4
    assert evaluate("2*-3") == -6
    assert evaluate("--3") == 3
    assert evaluate("2^-1") == 0.5


def test_decimals_and_spaces():
    assert abs(evaluate("  0.5*4 +  12.75 ") - 14.75) < 1e-9


def test_returns_float():
    assert isinstance(evaluate("2+2"), float)


def test_division_by_zero():
    assert _raises(ZeroDivisionError, "1/(3-3)")


def test_malformed():
    for bad in ["", "2+", "(1+2", "1+2)", "1 2", "3 $ 4", "1.2.3", "*3", "()"]:
        assert _raises(ValueError, bad), bad


def test_deep_nesting():
    assert evaluate("(" * 60 + "7" + ")" * 60) == 7


def test_long_expression_is_fast():
    t0 = time.perf_counter()
    assert evaluate("+".join(["1"] * 20000)) == 20000
    assert time.perf_counter() - t0 < 2.0


def test_no_eval():
    src = inspect.getsource(solution)
    for banned in ("eval(", "exec(", "compile(", "import ast", "from ast"):
        assert banned not in src, banned
