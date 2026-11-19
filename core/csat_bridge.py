"""Opt-in CSAT calculation context."""
import re
from core.csat_math import calculate, number, ratio

NUM = r"([+-]?(?:\d+(?:\.\d+)?|\d+/\d+))"

def verified_csat_context(message):
    if not isinstance(message, str):
        return None
    if not message.strip().upper().startswith('CSAT CALC:'):
        return None

    expression = message.split(':', 1)[1].strip()

    try:
        match = re.fullmatch(
            rf'{NUM}\s*(?:percent|%)\s+of\s+{NUM}',
            expression, re.I
        )
        if match:
            result = (
                number(match.group(1))
                * number(match.group(2)) / 100
            )
        else:
            match = re.fullmatch(
                rf'ratio\s+{NUM}\s*(?:to|:)\s*{NUM}',
                expression, re.I
            )
            if match:
                a, b = ratio(
                    match.group(1), match.group(2)
                )
                result = f'{a}:{b}'
            else:
                match = re.fullmatch(
                    rf'{NUM}\s*([+*/-])\s*{NUM}',
                    expression
                )
                if not match:
                    return None
                result = calculate(
                    match.group(1),
                    match.group(2),
                    match.group(3)
                )
    except (
        ValueError,
        ZeroDivisionError,
        OverflowError
    ):
        return None

    return (
        'Verified by Python exact arithmetic: '
        + expression + ' = ' + str(result)
    )
