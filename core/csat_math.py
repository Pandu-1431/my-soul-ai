"""Exact arithmetic utilities for UPSC CSAT."""
from fractions import Fraction
from math import gcd, lcm

def number(value):
    if isinstance(value, bool):
        raise ValueError('Boolean is not a number')
    return Fraction(str(value))

def calculate(a, operation, b):
    x, y = number(a), number(b)
    if operation == '+': return x + y
    if operation == '-': return x - y
    if operation == '*': return x * y
    if operation == '/': return x / y
    raise ValueError('Unsupported operation')

def percentage(part, whole):
    return number(part) * 100 / number(whole)

def ratio(a, b):
    x, y = number(a), number(b)
    if x == 0 and y == 0:
        raise ValueError('Undefined ratio')
    if x < 0 or y < 0:
        raise ValueError('Use nonnegative ratio terms')
    scale = lcm(x.denominator, y.denominator)
    left = x.numerator * (scale // x.denominator)
    right = y.numerator * (scale // y.denominator)
    common = gcd(left, right)
    return left // common, right // common
