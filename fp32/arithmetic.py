'''Part 3: binary32 addition and multiplication with a step-by-step trace.

Significands are handled as exact Python ints, so alignment never loses bits.
That is equivalent to a hardware adder with guard/round/sticky bits; those
three bits are reported in the rounding step in processor.round_fraction).
'''
from __future__ import annotations

import re
from dataclasses import dataclass, field
from fractions import Fraction

from fp32.processor import (MODE_LABELS, MODES, QNAN_BITS, QUIET_BIT, Binary32, classify, convert,
                        describe, explain, finite_parts, pack, pow2, round_fraction, unpack)

OPERATIONS = {'add': ('Addition', '+'), 'mul': ('Multiplication', '×')}


@dataclass
class ArithResult:
    '''Decoded operands, rounded binary32 result, and full trace for an arithmetic call.'''
    op: str
    mode: str
    a: Binary32
    b: Binary32
    result: Binary32
    steps: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- operands
def parse_operand(text: str, label: str) -> Binary32:
    '''Hex (0x + exactly 8 digits) is read as raw bits; anything else is a decimal value.'''
    raw = text.strip()
    try:
        if raw.lower().startswith('0x'):
            digits = raw[2:]
            if not re.fullmatch(r'[0-9a-fA-F]{8}', digits):
                raise ValueError('hex input needs exactly 8 hex digits after 0x (e.g. 0x3F800000).')
            bits = int(digits, 16)
            steps = [f'Hex input {raw} is used directly as the 32-bit pattern.']
            return describe(bits, steps + explain(bits))
        converted = convert(raw, 'nearest')
        if converted.klass not in ('infinity', 'qNaN', 'sNaN'):
            converted.steps.insert(1, 'Decimal operands are converted with round-to-nearest-even.')
        return converted
    except ValueError as exc:
        raise ValueError(f'Operand {label}: {exc}') from None


# ----------------------------------------------------------- special cases
def _nan_rule(a: int, b: int) -> tuple[int, str] | None:
    '''Apply IEEE 754 NaN rules: quiet any sNaN first, otherwise propagate qNaN.'''
    ka, kb = classify(a), classify(b)
    if ka == 'sNaN':
        return a | QUIET_BIT, 'Operand A is a signaling NaN -> invalid operation; the result is a quiet NaN.'
    if kb == 'sNaN':
        return b | QUIET_BIT, 'Operand B is a signaling NaN -> invalid operation; the result is a quiet NaN.'
    if ka == 'qNaN':
        return a, 'Operand A is a quiet NaN -> it propagates to the result.'
    if kb == 'qNaN':
        return b, 'Operand B is a quiet NaN -> it propagates to the result.'
    return None


def _bin(value: int, width: int = 0) -> str:
    '''Format an integer in binary, zero-padded on the left to at least width bits.'''
    return format(value, 'b').zfill(width)


# --------------------------------------------------------------------- add
def add_bits(a: int, b: int, mode: str) -> tuple[int, list[str]]:
    '''Add two 32-bit IEEE 754 binary32 patterns and round under mode.'''
    if mode not in MODES:
        raise ValueError(f'Unknown rounding mode: {mode}')
    steps: list[str] = []
    nan = _nan_rule(a, b)
    if nan:
        steps.append(nan[1])
        return nan[0], steps

    ka, kb = classify(a), classify(b)
    sa, sb = unpack(a)[0], unpack(b)[0]
    if ka == 'infinity' or kb == 'infinity':
        if ka == 'infinity' and kb == 'infinity':
            # Opposite-signed infinities are invalid in addition and produce canonical qNaN.
            if sa != sb:
                steps.append('infinity + (negative infinity) is an invalid operation -> quiet NaN.')
                return QNAN_BITS, steps
            steps.append('Two infinities of the same sign -> that infinity.')
            return a, steps
        steps.append('Infinity plus a finite number -> the infinity.')
        return (a if ka == 'infinity' else b), steps

    _, siga, qa = finite_parts(a)
    _, sigb, qb = finite_parts(b)
    steps.append(f'Operand A: sign {sa}, effective exponent {qa + 23}, '
                 f'24-bit significand {_bin(siga, 24)}.')
    steps.append(f'Operand B: sign {sb}, effective exponent {qb + 23}, '
                 f'24-bit significand {_bin(sigb, 24)}.')

    # Opposite-sign zeros yield +0 in every mode except round-down (toward -inf).
    if siga == 0 and sigb == 0:
        sign = sa if sa == sb else (1 if mode == 'down' else 0)
        steps.append('Both operands are zero -> ' + (
            'same signs keep that sign.' if sa == sb else
            'opposite signs give +0 (−0 under round-down).'))
        return pack(sign, 0, 0), steps

    # Align to the smaller exponent q by left-shifting so no lower bits are dropped.
    q = min(qa, qb)
    shifted_a, shifted_b = siga << (qa - q), sigb << (qb - q)
    steps.append(f'Exponent difference = {abs(qa - qb)}: the operand with the smaller exponent is shifted '
                 'right by that many bits (kept exactly, with extended precision).')
    width = max(shifted_a.bit_length(), shifted_b.bit_length())
    steps.append(f'Aligned |A| = {_bin(shifted_a, width)}  (units of 2^{q})')
    steps.append(f'Aligned |B| = {_bin(shifted_b, width)}')

    total = (-shifted_a if sa else shifted_a) + (-shifted_b if sb else shifted_b)
    steps.append('Same signs -> add the significands.' if sa == sb else
                 'Different signs -> subtract the smaller magnitude from the larger; the sign of the larger wins.')
    # IEEE 754 exact cancellation yields +0 in all modes except round-down.
    if total == 0:
        sign = 1 if mode == 'down' else 0
        steps.append(f'The operands cancel exactly -> {"−0" if sign else "+0"} '
                     '(+0 in every mode except round-down).')
        return pack(sign, 0, 0), steps

    sign = 1 if total < 0 else 0
    magnitude = abs(total)
    steps.append(f'Raw sum = {"−" if sign else ""}{_bin(magnitude)} × 2^{q}.')
    steps.append(f'Normalize and round ({MODE_LABELS[mode]}):')
    bits, rounding_steps = round_fraction(sign, Fraction(magnitude) * pow2(q), mode)
    return bits, steps + ['  ' + s for s in rounding_steps]


# ---------------------------------------------------------------- multiply
def mul_bits(a: int, b: int, mode: str) -> tuple[int, list[str]]:
    '''Multiply two 32-bit IEEE 754 binary32 patterns and round under mode.'''
    if mode not in MODES:
        raise ValueError(f'Unknown rounding mode: {mode}')
    steps: list[str] = []
    nan = _nan_rule(a, b)
    if nan:
        steps.append(nan[1])
        return nan[0], steps

    ka, kb = classify(a), classify(b)
    sa, ea, _ = unpack(a)
    sb, eb, _ = unpack(b)
    sign = sa ^ sb  # Product sign follows XOR even for zeros and infinities.
    steps.append(f'XOR the signs: {sa} ⊕ {sb} = {sign}.')

    if ka == 'infinity' or kb == 'infinity':
        other = kb if ka == 'infinity' else ka
        if other == 'zero':
            steps.append('infinity × 0 is an invalid operation -> quiet NaN.')
            return QNAN_BITS, steps
        steps.append(f'Infinity times a nonzero value -> {"−" if sign else "+"}infinity.')
        return pack(sign, 255, 0), steps

    _, siga, qa = finite_parts(a)
    _, sigb, qb = finite_parts(b)
    if siga == 0 or sigb == 0:
        steps.append(f'One operand is zero -> result is {"−" if sign else "+"}0 (sign by the XOR rule).')
        return pack(sign, 0, 0), steps

    # Subnormals have exponent field 0 but effective biased exponent 1 (unbiased -126).
    biased_a, biased_b = max(ea, 1), max(eb, 1)
    steps.append(f'Biased exponents (subnormals use 1): {biased_a} and {biased_b}.')
    steps.append(f'Add exponents and subtract the bias: {biased_a} + {biased_b} − 127 = '
                 f'{biased_a + biased_b - 127}.')
    product = siga * sigb
    steps.append(f'Multiply the significands: {_bin(siga, 24)} × {_bin(sigb, 24)}')
    steps.append(f'  = {_bin(product, 48)} ({product.bit_length()}-bit product, units of 2^{qa + qb}).')
    top = product.bit_length() - 1 + qa + qb
    steps.append(f'Normalize: leading 1 is at position {product.bit_length() - 1}, '
                 f'so the unrounded result is 1.xxx × 2^{top}.')
    steps.append(f'Round ({MODE_LABELS[mode]}):')
    # Round the exact rational product directly so subnormal scaling stays exact.
    bits, rounding_steps = round_fraction(sign, Fraction(product) * pow2(qa + qb), mode)
    return bits, steps + ['  ' + s for s in rounding_steps]


# --------------------------------------------------------------------- API
def compute(op: str, a_text: str, b_text: str, mode: str = 'nearest') -> ArithResult:
    '''Add or multiply two operands (decimal text, inf/nan/snan, or 0x… hex).'''
    if op not in OPERATIONS:
        raise ValueError('Operation must be "add" or "mul".')
    if mode not in MODES:
        raise ValueError(f'Unknown rounding mode: {mode}')
    a = parse_operand(a_text, 'A')
    b = parse_operand(b_text, 'B')
    name, symbol = OPERATIONS[op]
    bits, op_steps = (add_bits if op == 'add' else mul_bits)(a.bits, b.bits, mode)
    result = describe(bits, explain(bits))

    steps = [
        f'{name}: A {symbol} B, rounding mode: {MODE_LABELS[mode]}.',
        f'A = {a.hex} = {a.binary} ({a.klass}) = {a.decimal}',
        f'B = {b.hex} = {b.binary} ({b.klass}) = {b.decimal}',
        '— Computation —',
        *op_steps,
        '— Result —',
        f'Binary: {result.binary}',
        f'Hex:    {result.hex}',
        f'Decimal (exact): {result.decimal}',
        *result.steps,
    ]
    return ArithResult(op, mode, a, b, result, steps)
