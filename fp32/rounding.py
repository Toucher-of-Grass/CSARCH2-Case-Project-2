'''Part 2: rounding demo
n is the number of digits (decimal) or bits (binary) kept AFTER the radix
Everything is exact (Fraction).
'''
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from fractions import Fraction

from fp32.processor import short_fraction

MAX_DIGITS = 200

_PATTERNS = {
    10: re.compile(r'([+-]?)(\d*)(?:\.(\d*))?'),
    2: re.compile(r'([+-]?)([01]*)(?:\.([01]*))?'),
}


@dataclass
class RoundingRow:
    method: str
    result: str
    rule: str


@dataclass
class RoundingResult:
    base: int
    n: int
    shown_input: str          # input with a bar between kept and discarded digits
    kept_text: str
    discarded_text: str
    remainder: str
    rows: list[RoundingRow] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)


# Format the integer k as k / base^n with exactly n digits after the point
def format_scaled(k: int, n: int, base: int) -> str:
    digits = str(abs(k)) if base == 10 else format(abs(k), 'b')
    if n > 0:
        digits = digits.zfill(n + 1)
        text = f'{digits[:-n]}.{digits[-n:]}'
    else:
        text = digits
    return ('-' if k < 0 else '') + text


# Round a positional number to n digits after the point using four method
def round_number(text: str, base: int, n: int) -> RoundingResult:
    if base not in (2, 10):
        raise ValueError('Base must be 10 (decimal) or 2 (binary).')
    if not isinstance(n, int) or not 0 <= n <= MAX_DIGITS:
        raise ValueError(f'The number of digits kept must be an integer from 0 to {MAX_DIGITS}.')
    name = 'bit' if base == 2 else 'digit'
    raw = text.strip().replace(' ', '')
    match = _PATTERNS[base].fullmatch(raw)
    if not raw or not match:
        allowed = '0 and 1' if base == 2 else '0–9'
        raise ValueError(f'"{text.strip()}" is not a valid {"binary" if base == 2 else "decimal"} number '
                         f'(use only {allowed}, an optional sign and one point).')
    sign_text, int_digits, frac_digits = match.group(1), match.group(2), match.group(3) or ''
    if not int_digits and not frac_digits:
        raise ValueError('The number needs at least one digit.')
    if len(int_digits) + len(frac_digits) > 2000:
        raise ValueError('Input is too long.')

    negative = sign_text == '-'
    numerator = int((int_digits or '0') + frac_digits, base)
    value = Fraction(numerator, base ** len(frac_digits))
    if negative:
        value = -value

    scaled = value * base ** n
    floor_k = math.floor(scaled)
    ceil_k = math.ceil(scaled)
    trunc_k = math.trunc(scaled)
    rem = scaled - floor_k
    half = Fraction(1, 2)
    if rem > half:
        nearest_k, why = floor_k + 1, f'remainder {short_fraction(rem)} > 1/2 -> move to the larger neighbour'
    elif rem < half:
        nearest_k, why = floor_k, f'remainder {short_fraction(rem)} < 1/2 -> move to the smaller neighbour'
    else:
        nearest_k = floor_k if floor_k % 2 == 0 else floor_k + 1
        why = 'exact tie (remainder = 1/2) -> choose the neighbour whose last digit is even'
    if rem == 0:
        nearest_k, why = floor_k, 'remainder is 0 -> exactly representable'

    kept_frac = (frac_digits + '0' * n)[:n]
    dropped = frac_digits[n:]
    prefix = '-' if negative else ''
    kept_text = prefix + (int_digits or '0') + ('.' + kept_frac if n else '')
    shown = kept_text + (' | ' + dropped if dropped else '')

    f = lambda k: format_scaled(k, n, base)  # noqa: E731
    exact = rem == 0
    rows = [
        RoundingRow('Chop (toward zero)', f(trunc_k), 'drop the discarded part'),
        RoundingRow('Round up (toward positive infinity)', f(ceil_k), 'ceiling of the scaled value'),
        RoundingRow('Round down (toward negative infinity)', f(floor_k), 'floor of the scaled value'),
        RoundingRow('Round to nearest, ties to even', f(nearest_k), why),
    ]

    steps = [
        f'Input {raw} is read exactly as the rational number {short_fraction(value)}.',
        f'Keep n = {n} {name}(s) after the point: scale by {base}^{n} -> {short_fraction(scaled)}.',
        f'floor = {floor_k}, ceiling = {ceil_k}, truncation = {trunc_k}, remainder = {short_fraction(rem)}.',
    ]
    if exact:
        steps.append('The remainder is 0, so all four methods give the same, exact result.')
    else:
        steps.append(f'Discarded part: {dropped or "0"} (the {name}s after position {n}).')
        steps.append('Negative numbers swap the roles: up = ceiling, down = floor, chop = toward zero.'
                     if negative else
                     'Positive number: chop and round-down agree; round-up goes to the ceiling.')
        steps.append(f'Nearest: {why}.')
    steps.append(f'Divide each integer by {base}^{n} to place the point back.')

    return RoundingResult(base, n, shown, kept_text, dropped, short_fraction(rem), rows, steps)
