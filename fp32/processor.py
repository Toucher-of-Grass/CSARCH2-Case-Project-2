'''Part 1: binary32 encode / decode / classify / format.

Only int, Fraction and Decimal are used here, never Python float, so no
hidden rounding can creep in. Every operation returns its result together
with a list of human-readable step strings.
'''
from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction

# IEEE 754 binary32 layout: 1 sign bit | 8 exponent bits (bias 127) | 23 fraction bits.
BIAS = 127
SIGN_MASK = 0x80000000
EXP_MASK = 0x7F800000
FRAC_MASK = 0x007FFFFF
QUIET_BIT = 0x00400000  # Bit 22 distinguishes quiet NaN (1) from signaling NaN (0).

# Canonical special bit patterns and finite magnitude ceiling.
INF_BITS = 0x7F800000
QNAN_BITS = 0x7FC00000
SNAN_BITS = 0x7F800001
MAX_FINITE_BITS = 0x7F7FFFFF

# Supported IEEE 754 rounding modes and UI display labels.
MODES = ('nearest', 'chop', 'up', 'down')
MODE_LABELS = {
    'nearest': 'Round to nearest (ties to even)',
    'chop': 'Chop (toward zero)',
    'up': 'Round up (toward positive infinity)',
    'down': 'Round down (toward negative infinity)',
}


# ----------------------------------------------------------------- helpers
def pow2(k: int) -> Fraction:
    '''Exact 2**k for any integer k.'''
    return Fraction(1 << k) if k >= 0 else Fraction(1, 1 << -k)


def short_fraction(value: Fraction, limit: int = 60) -> str:
    '''Format a Fraction as text, truncating overly long values with an ellipsis.'''
    text = str(value.numerator) if value.denominator == 1 else f'{value.numerator}/{value.denominator}'
    return text if len(text) <= limit else text[:limit - 1] + '…'


def check_bits(bits: int) -> int:
    '''Validate that bits is an unsigned 32-bit integer (explicitly rejecting bool).'''
    if (
        isinstance(bits, bool)
        or not isinstance(bits, int)
        or not 0 <= bits <= 0xFFFFFFFF
    ):
        raise ValueError('Bit pattern must be an integer in 0 … 0xFFFFFFFF.')
    return bits


def unpack(bits: int) -> tuple[int, int, int]:
    '''Return (sign, biased exponent field, fraction field).'''
    check_bits(bits)
    return (bits >> 31) & 1, (bits >> 23) & 0xFF, bits & FRAC_MASK


def pack(sign: int, exponent: int, fraction: int) -> int:
    '''Assemble sign, 8-bit biased exponent, and 23-bit fraction into a 32-bit pattern.'''
    return (sign << 31) | (exponent << 23) | fraction


def classify(bits: int) -> str:
    '''Classify a 32-bit pattern as zero, subnormal, normal, infinity, qNaN, or sNaN.'''
    sign, exponent, fraction = unpack(bits)
    if exponent == 255:
        if fraction == 0:
            return 'infinity'
        return 'qNaN' if fraction & QUIET_BIT else 'sNaN'
    if exponent == 0:
        return 'zero' if fraction == 0 else 'subnormal'
    return 'normal'


def finite_parts(bits: int) -> tuple[int, int, int]:
    '''For a finite pattern return (sign, significand, q) with
    value = (-1)^sign * significand * 2^q (significand is an exact int).'''
    sign, exponent, fraction = unpack(bits)
    if exponent == 255:
        raise ValueError('Not a finite value.')
    if exponent == 0:
        return sign, fraction, -149
    return sign, (1 << 23) | fraction, exponent - 150


def to_fraction(bits: int) -> Fraction | None:
    '''Exact value of a finite pattern (None for ∞ and NaN). Sign of zero is lost.'''
    if unpack(bits)[1] == 255:
        return None
    sign, significand, q = finite_parts(bits)
    value = Fraction(significand) * pow2(q)
    return -value if sign else value


def exact_decimal(value: Fraction) -> str:
    '''Exact decimal expansion of a dyadic rational (every binary32 value is one).'''
    with localcontext() as ctx:
        ctx.prec = 400
        number = Decimal(value.numerator) / Decimal(value.denominator)
    text = format(number, 'f')
    if '.' in text:
        text = text.rstrip('0').rstrip('.')
    return text


def format_binary(bits: int) -> str:
    '''Format a 32-bit pattern as spaced binary: "S EEEEEEEE FFFFFFFFFFFFFFFFFFFFFFF".'''
    sign, exponent, fraction = unpack(bits)
    return f'{sign:b} {exponent:08b} {fraction:023b}'


def format_hex(bits: int) -> str:
    '''Format a 32-bit pattern as an uppercase 8-digit 0x-prefixed hexadecimal string.'''
    return f'0x{check_bits(bits):08X}'


# ------------------------------------------------------------ result type
@dataclass
class Binary32:
    '''Decoded binary32 value with fields, class, formatted outputs, and step trace.'''
    bits: int
    sign: int
    exponent: int
    fraction: int
    klass: str
    binary: str
    hex: str
    decimal: str
    steps: list[str] = field(default_factory=list)


def describe(bits: int, steps: list[str] | None = None) -> Binary32:
    '''Build a Binary32 summary record from a 32-bit integer and optional step trace.'''
    sign, exponent, fraction = unpack(bits)
    klass = classify(bits)
    if klass == 'infinity':
        decimal = 'negative infinity' if sign else 'positive infinity'
    elif klass in ('qNaN', 'sNaN'):
        decimal = f'NaN ({"quiet" if klass == "qNaN" else "signaling"})'
    elif klass == 'zero':
        decimal = '-0' if sign else '+0'
    else:
        decimal = exact_decimal(to_fraction(bits))
    return Binary32(bits, sign, exponent, fraction, klass, format_binary(bits),
                    format_hex(bits), decimal, list(steps or []))


def explain(bits: int) -> list[str]:
    '''Explain the fields of a bit pattern and which class it belongs to.'''
    sign, exponent, fraction = unpack(bits)
    klass = classify(bits)
    lines = [
        f'Sign bit = {sign} -> {"negative" if sign else "positive"}.',
        f'Exponent field = {exponent:08b} = {exponent} (biased).',
        f'Fraction field = {fraction:023b}.',
    ]
    if klass == 'normal':
        lines += [
            'Class: normal. The exponent field is neither 0 nor 255, so the hidden leading bit is 1.',
            f'Unbiased exponent = {exponent} − 127 = {exponent - BIAS}.',
            f'Significand = 1.{fraction:023b} (implicit 1 + fraction).',
            f'Value = (−1)^{sign} × 1.f × 2^{exponent - BIAS}.',
        ]
    elif klass == 'subnormal':
        lines += [
            'Class: subnormal. The exponent field is 0 and the fraction is nonzero, so the hidden bit is 0.',
            'The exponent is fixed at 1 − 127 = −126.',
            f'Significand = 0.{fraction:023b}.',
            f'Value = (−1)^{sign} × 0.f × 2^−126.',
        ]
    elif klass == 'zero':
        lines.append(f'Class: {"−0" if sign else "+0"}. Exponent and fraction are both 0.')
    elif klass == 'infinity':
        lines.append(f'Class: {"negative infinity" if sign else "positive infinity"}. Exponent field is all ones and the fraction is 0.')
    elif klass == 'qNaN':
        lines.append('Class: quiet NaN. Exponent is all ones, fraction is nonzero and its top bit (bit 22) is 1.')
    else:
        lines.append('Class: signaling NaN. Exponent is all ones, fraction is nonzero and its top bit (bit 22) is 0.')
    return lines


# ----------------------------------------------------------------- parsing
@dataclass
class Parsed:
    '''Parsed user input holding kind, sign bit, exact magnitude, and overflow/underflow note.'''
    kind: str                 # 'finite', 'inf', 'qnan', 'snan'
    sign: int
    magnitude: Fraction | None = None
    note: str = ''


_SPECIALS = {'inf': 'inf', 'infinity': 'inf', 'nan': 'qnan', 'qnan': 'qnan', 'snan': 'snan'}
_NUMBER = re.compile(
    r'(?:\d+(?:_\d+)*(?:\.(?:\d+(?:_\d+)*)?)?|\.\d+(?:_\d+)*)'
    r'(?:e[+-]?\d+(?:_\d+)*)?'
)


def parse_value(text: str) -> Parsed:
    '''Parse a decimal string (plain or scientific) or inf/-inf/nan/snan.'''
    raw = text.strip().lower()
    if not raw:
        raise ValueError('Enter a value.')
    if len(raw) > 400:
        raise ValueError('Input is too long (max 400 characters).')
    sign = 0
    body = raw
    if body[0] in '+-':
        sign = 1 if body[0] == '-' else 0
        body = body[1:]
    if body in _SPECIALS:
        return Parsed(_SPECIALS[body], sign)
    if not _NUMBER.fullmatch(body):
        raise ValueError(
            f'"{text.strip()}" is not a valid number. '
            'Use e.g. 0.1, -3.5e10, inf, -inf, nan or snan.'
        )
    try:
        number = Decimal(body.replace('_', ''))
    except InvalidOperation:
        raise ValueError('Number is outside the supported range.') from None
    # Decimal overflows to non-finite beyond its context Emax; substitute an overflow stand-in.
    if not number.is_finite():
        return Parsed(
            'finite',
            sign,
            Fraction(10) ** 1000,
            'Magnitude is astronomically large; '
            '10^1000 is used as a stand-in (same outcome: overflow).',
        )
    # Decimal underflows to 0 below Emin even with nonzero mantissa; keep directed-rounding nonzero.
    if number == 0:
        mantissa = body.split('e')[0]
        if any(ch in '123456789' for ch in mantissa):
            return Parsed(
                'finite',
                sign,
                Fraction(1, 10 ** 1000),
                'Magnitude is astronomically small; '
                '10^−1000 is used as a stand-in (same outcome: underflow).',
            )
        return Parsed('finite', sign, Fraction(0))
    note = ''
    if abs(number.adjusted()) > 1000:
        # Far beyond the binary32 range either way, so a stand-in gives the same result.
        if number.adjusted() > 0:
            magnitude = Fraction(10) ** 1000
            note = 'Magnitude is astronomically large; 10^1000 is used as a stand-in (same outcome: overflow).'
        else:
            magnitude = Fraction(1, 10 ** 1000)
            note = 'Magnitude is astronomically small; 10^−1000 is used as a stand-in (same outcome: underflow).'
        return Parsed('finite', sign, magnitude, note)
    return Parsed('finite', sign, Fraction(number))


# ------------------------------------------------------- exact rounding
def round_fraction(sign: int, magnitude: Fraction, mode: str = 'nearest') -> tuple[int, list[str]]:
    '''Round the exact value (-1)^sign * magnitude to binary32.

    Returns (bit pattern, steps). Handles normal, subnormal, zero and overflow.
    '''
    if mode not in MODES:
        raise ValueError(f'Unknown rounding mode: {mode}')
    steps: list[str] = []
    if magnitude == 0:
        steps.append('The value is zero -> exponent and fraction fields are all 0.')
        return pack(sign, 0, 0), steps

    # 1. find e2 with 2^e2 <= |x| < 2^(e2+1)
    e2 = magnitude.numerator.bit_length() - magnitude.denominator.bit_length()
    while pow2(e2) > magnitude:
        e2 -= 1
    while pow2(e2 + 1) <= magnitude:
        e2 += 1
    steps.append(f'Normalize: |x| = 1.xxx… × 2^{e2} (binary scientific notation).')

    # Subnormals share fixed exponent -126 and 23 fraction bits -> LSB weight is 2^(-149).
    if e2 < -126:
        q = -149
        steps.append(f'Exponent {e2} is below −126, so the result lies in the subnormal range; '
                     'the spacing is fixed at 2^−149.')
    else:
        q = e2 - 23
        steps.append(f'Normal range: keep 24 significant bits (hidden 1 + 23 fraction bits); spacing 2^{q}.')

    # 2. split into kept integer and discarded remainder
    scaled = magnitude / pow2(q)
    kept = scaled.numerator // scaled.denominator
    rem = scaled - kept
    steps.append(f'|x| / 2^{q} = {short_fraction(scaled)} -> integer part {kept} '
                 f'(binary {kept:b}), remainder {short_fraction(rem)}.')

    # 3. guard / round / sticky of the discarded part
    # Double remainder successively to inspect the first two discarded bits and any trailing bits.
    if rem == 0:
        steps.append('Nothing is discarded: the value is exactly representable, so no rounding occurs.')
    else:
        t = rem * 2
        guard = t.numerator // t.denominator
        t -= guard
        t *= 2
        round_bit = t.numerator // t.denominator
        t -= round_bit
        sticky = 1 if t > 0 else 0
        steps.append(f'Discarded part -> guard = {guard}, round = {round_bit}, sticky = {sticky}.')

    # 4. rounding decision
    half = Fraction(1, 2)
    increment = False
    if rem == 0:
        pass
    elif mode == 'chop':
        steps.append('Chop: discard the remainder (toward zero).')
    elif mode == 'up':
        increment = sign == 0
        steps.append('Round up (toward positive infinity): positive with nonzero remainder -> increment the magnitude.'
                     if increment else
                     'Round up (toward positive infinity): negative number, so toward positive infinity means toward zero -> keep the magnitude.')
    elif mode == 'down':
        increment = sign == 1
        steps.append('Round down (toward negative infinity): negative with nonzero remainder -> increment the magnitude.'
                     if increment else
                     'Round down (toward negative infinity): positive number, so toward negative infinity means toward zero -> keep the magnitude.')
    else:
        if rem > half:
            increment = True
            steps.append('Round to nearest: remainder > 1/2 -> round the magnitude up.')
        elif rem < half:
            steps.append('Round to nearest: remainder < 1/2 -> round the magnitude down.')
        else:
            # Break exact half-way ties toward the even least significant bit.
            increment = kept & 1 == 1
            steps.append('Round to nearest: exact tie (remainder = 1/2) -> choose the even significand; '
                         + ('the kept value is odd, so increment.' if increment
                            else 'the kept value is already even, so keep it.'))

    significand = kept + (1 if increment else 0)
    if significand >= 1 << 24:
        significand >>= 1
        q += 1
        steps.append('Rounding carried into a new bit: significand becomes 1.000… and the exponent increases by 1.')

    # 5. build the bit pattern
    if significand == 0:
        steps.append('The rounded significand is 0 -> result is ±0 (underflow to zero).')
        return pack(sign, 0, 0), steps
    if significand < 1 << 23:
        steps.append(f'Subnormal result: exponent field = 00000000, fraction = {significand:023b}.')
        return pack(sign, 0, significand), steps

    # Effective exponent is q + 23; adding BIAS (127) yields q + 150.
    biased = q + 150
    if biased >= 255:
        to_infinity = (mode == 'nearest' or (mode == 'up' and sign == 0) or (mode == 'down' and sign == 1))
        if to_infinity:
            steps.append(f'Overflow: the rounded value exceeds the largest finite number -> {"−" if sign else "+"}∞.')
            return pack(sign, 255, 0), steps
        steps.append('Overflow with a directed/chop mode that rounds toward zero here -> '
                     f'largest finite number ({"−" if sign else "+"}3.4028235 × 10^38).')
        return pack(sign, 254, FRAC_MASK), steps

    fraction = significand - (1 << 23)
    if biased == 1 and significand == 1 << 23 and e2 < -126:
        steps.append('Rounding carried a subnormal up to the smallest normal number.')
    steps.append(f'Significand = 1.{fraction:023b}; unbiased exponent {biased - BIAS} + 127 = '
                 f'{biased} = {biased:08b}.')
    return pack(sign, biased, fraction), steps


# ------------------------------------------------------------- Part 1 API
def convert(text: str, mode: str = 'nearest') -> Binary32:
    '''Convert a decimal string (or inf/nan/snan) to binary32 with a step trace.'''
    parsed = parse_value(text)
    steps = [f'Input: {text.strip()}']
    if parsed.kind == 'inf':
        bits = pack(parsed.sign, 255, 0)
        steps.append('Special input: infinity -> exponent all ones, fraction 0.')
    elif parsed.kind == 'qnan':
        bits = pack(parsed.sign, 255, QUIET_BIT)
        steps.append('Special input: quiet NaN -> exponent all ones, fraction bit 22 = 1.')
    elif parsed.kind == 'snan':
        bits = pack(parsed.sign, 255, 1)
        steps.append('Special input: signaling NaN -> exponent all ones, bit 22 = 0, remaining fraction nonzero.')
    else:
        steps.append(f'Sign = {parsed.sign} ({"negative" if parsed.sign else "positive"}); '
                     f'|x| parsed exactly as the rational number {short_fraction(parsed.magnitude)}.')
        if parsed.note:
            steps.append(parsed.note)
        steps.append(f'Rounding mode: {MODE_LABELS[mode]}.')
        bits, rounding_steps = round_fraction(parsed.sign, parsed.magnitude, mode)
        steps += rounding_steps
    steps.append('— Result fields —')
    steps += explain(bits)
    return describe(bits, steps)
