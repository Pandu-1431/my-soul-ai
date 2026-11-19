"""Exact CSAT arithmetic, ported from legacy/core/csat_math.py and csat_bridge.py.

A message starting with "CSAT CALC:" is computed with exact fractions and the
verified result is handed to the AI so it cannot get the arithmetic wrong.
"""

import re
from fractions import Fraction
from math import gcd, lcm

NUM = r"([+-]?(?:\d+(?:\.\d+)?|\d+/\d+))"
PREFIX = "CSAT CALC:"


def number(value: str | int | float | Fraction) -> Fraction:
    if isinstance(value, bool):
        raise ValueError("Boolean is not a number")
    return Fraction(str(value))


def calculate(a: str, operation: str, b: str) -> Fraction:
    x, y = number(a), number(b)
    if operation == "+":
        return x + y
    if operation == "-":
        return x - y
    if operation == "*":
        return x * y
    if operation == "/":
        return x / y
    raise ValueError("Unsupported operation")


def ratio(a: str, b: str) -> tuple[int, int]:
    x, y = number(a), number(b)
    if x == 0 and y == 0:
        raise ValueError("Undefined ratio")
    if x < 0 or y < 0:
        raise ValueError("Use nonnegative ratio terms")
    scale = lcm(x.denominator, y.denominator)
    left = x.numerator * (scale // x.denominator)
    right = y.numerator * (scale // y.denominator)
    common = gcd(left, right)
    return left // common, right // common


def verified_csat_context(message: str) -> str | None:
    if not message.strip().upper().startswith(PREFIX):
        return None
    expression = message.split(":", 1)[1].strip()
    result: Fraction | str
    try:
        if match := re.fullmatch(rf"{NUM}\s*(?:percent|%)\s+of\s+{NUM}", expression, re.I):
            result = number(match.group(1)) * number(match.group(2)) / 100
        elif match := re.fullmatch(rf"ratio\s+{NUM}\s*(?:to|:)\s*{NUM}", expression, re.I):
            a, b = ratio(match.group(1), match.group(2))
            result = f"{a}:{b}"
        elif match := re.fullmatch(rf"{NUM}\s*([+*/-])\s*{NUM}", expression):
            result = calculate(match.group(1), match.group(2), match.group(3))
        else:
            return None
    except (ValueError, ZeroDivisionError, OverflowError):
        return None
    return "Verified by Python exact arithmetic: " + expression + " = " + str(result)
