'''Unit, edge-case, and fault tests for binary32 addition and multiplication.'''
from __future__ import (
    annotations,
)

import struct
import unittest

from fractions import (
    Fraction,
)

from fp32.arithmetic import (
    add_bits,
    compute,
    mul_bits,
    parse_operand,
)

from fp32.processor import (
    INF_BITS,
    MAX_FINITE_BITS,
    MODES,
    QNAN_BITS,
    QUIET_BIT,
    SNAN_BITS,
    pack,
    pow2,
    to_fraction,
)

def bits_to_float64(bits: int) -> float:
    '''Decode a 32-bit pattern via struct as an independent IEEE 754 oracle.'''
    return struct.unpack('>f', bits.to_bytes(4, 'big'))[0]

def float64_to_bits(value: float) -> int:
    '''Encode a Python float into binary32 bits via struct for oracle comparison.'''
    return int.from_bytes(struct.pack('>f', value), 'big')

class TestParseOperand(unittest.TestCase):
    '''Verify hex and decimal operand parsing and error label attribution.'''

    def test_hex_and_decimal_operands(self) -> None:
        hex_upper = parse_operand('0x3F800000', 'A')
        hex_lower = parse_operand('0x3f800000', 'B')
        self.assertEqual(hex_upper.bits, 0x3F800000)
        self.assertEqual(hex_lower.bits, 0x3F800000)

        dec = parse_operand('0.1', 'A')
        self.assertEqual(dec.bits, 0x3DCCCCCD)

        self.assertEqual(parse_operand('inf', 'A').bits, INF_BITS)
        self.assertEqual(parse_operand('nan', 'A').bits, QNAN_BITS)
        self.assertEqual(parse_operand('snan', 'A').bits, SNAN_BITS)

    def test_invalid_operands(self) -> None:
        for bad in ('0x123', '0x123456789', '0xZZZZZZZZ', '', 'bad'):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError) as ctx:
                    parse_operand(bad, 'A')
                self.assertIn('Operand A:', str(ctx.exception))

class TestAddition(unittest.TestCase):
    '''Verify NaN, infinity, signed zero, alignment, subnormal, and overflow addition.'''

    def test_nan_propagation_and_quieting(self) -> None:
        one = 0x3F800000
        custom_snan = 0x7F800005
        custom_qnan = 0x7FC00007

        self.assertEqual(add_bits(custom_snan, one, 'nearest')[0], custom_snan | QUIET_BIT)
        self.assertEqual(add_bits(one, custom_snan, 'nearest')[0], custom_snan | QUIET_BIT)
        self.assertEqual(add_bits(custom_qnan, custom_snan, 'nearest')[0], custom_snan | QUIET_BIT)
        self.assertEqual(add_bits(custom_qnan, one, 'nearest')[0], custom_qnan)
        self.assertEqual(add_bits(one, custom_qnan, 'nearest')[0], custom_qnan)

    def test_infinities(self) -> None:
        neg_inf = 0xFF800000
        one = 0x3F800000

        self.assertEqual(add_bits(INF_BITS, INF_BITS, 'nearest')[0], INF_BITS)
        self.assertEqual(add_bits(neg_inf, neg_inf, 'nearest')[0], neg_inf)
        self.assertEqual(add_bits(INF_BITS, neg_inf, 'nearest')[0], QNAN_BITS)
        self.assertEqual(add_bits(INF_BITS, one, 'nearest')[0], INF_BITS)
        self.assertEqual(add_bits(one, neg_inf, 'nearest')[0], neg_inf)

    def test_signed_zeros_and_cancellation(self) -> None:
        pos_zero = 0x00000000
        neg_zero = 0x80000000
        one = 0x3F800000
        neg_one = 0xBF800000

        for mode in MODES:
            with self.subTest(mode=mode):
                self.assertEqual(add_bits(pos_zero, pos_zero, mode)[0], pos_zero)
                self.assertEqual(add_bits(neg_zero, neg_zero, mode)[0], neg_zero)
                expected_opp = neg_zero if mode == 'down' else pos_zero
                self.assertEqual(add_bits(pos_zero, neg_zero, mode)[0], expected_opp)
                self.assertEqual(add_bits(one, neg_one, mode)[0], expected_opp)

    def test_point_one_plus_point_two(self) -> None:
        bits, _ = add_bits(0x3DCCCCCD, 0x3E4CCCCD, 'nearest')
        self.assertEqual(bits, 0x3E99999A)

    def test_sticky_bit_and_tie_resolution(self) -> None:
        two_pow_24 = 0x4B800000
        one = 0x3F800000
        just_over_one = 0x3F800001

        self.assertEqual(add_bits(two_pow_24, one, 'nearest')[0], 0x4B800000)
        self.assertEqual(add_bits(two_pow_24, one, 'up')[0], 0x4B800001)
        self.assertEqual(add_bits(two_pow_24, just_over_one, 'nearest')[0], 0x4B800001)

    def test_subnormal_and_overflow_addition(self) -> None:
        self.assertEqual(add_bits(0x00000001, 0x00000001, 'nearest')[0], 0x00000002)
        self.assertEqual(add_bits(0x007FFFFF, 0x00000001, 'nearest')[0], 0x00800000)

        self.assertEqual(add_bits(MAX_FINITE_BITS, MAX_FINITE_BITS, 'nearest')[0], INF_BITS)
        self.assertEqual(add_bits(MAX_FINITE_BITS, MAX_FINITE_BITS, 'up')[0], INF_BITS)
        self.assertEqual(add_bits(MAX_FINITE_BITS, MAX_FINITE_BITS, 'chop')[0], MAX_FINITE_BITS)
        self.assertEqual(add_bits(MAX_FINITE_BITS, MAX_FINITE_BITS, 'down')[0], MAX_FINITE_BITS)

class TestMultiplication(unittest.TestCase):
    '''Verify NaN, infinity, zero, struct oracle parity, subnormals, and overflow.'''

    def test_nan_and_infinity_rules(self) -> None:
        pos_zero = 0x00000000
        neg_zero = 0x80000000
        neg_two = 0xC0000000
        neg_inf = 0xFF800000

        self.assertEqual(mul_bits(SNAN_BITS, 0x3F800000, 'nearest')[0], SNAN_BITS | QUIET_BIT)
        self.assertEqual(mul_bits(QNAN_BITS, SNAN_BITS, 'nearest')[0], SNAN_BITS | QUIET_BIT)
        self.assertEqual(mul_bits(INF_BITS, pos_zero, 'nearest')[0], QNAN_BITS)
        self.assertEqual(mul_bits(neg_inf, neg_zero, 'nearest')[0], QNAN_BITS)
        self.assertEqual(mul_bits(INF_BITS, neg_two, 'nearest')[0], neg_inf)
        self.assertEqual(mul_bits(neg_inf, neg_two, 'nearest')[0], INF_BITS)

    def test_zero_signs(self) -> None:
        pos_zero = 0x00000000
        neg_zero = 0x80000000
        pos_five = 0x40A00000
        neg_five = 0xC0A00000

        self.assertEqual(mul_bits(pos_zero, pos_five, 'nearest')[0], pos_zero)
        self.assertEqual(mul_bits(neg_zero, pos_five, 'nearest')[0], neg_zero)
        self.assertEqual(mul_bits(neg_zero, neg_five, 'nearest')[0], pos_zero)

    def test_normal_products_against_struct_oracle(self) -> None:
        pairs = (
            (0x3FC00000, 0xC0000000),
            (0x3DCCCCCD, 0x3E4CCCCD),
            (0xC2ED4000, 0x3F800001),
            (0x41200000, 0xBF400000),
        )
        for a, b in pairs:
            with self.subTest(a=hex(a), b=hex(b)):
                actual, _ = mul_bits(a, b, 'nearest')
                expected = float64_to_bits(bits_to_float64(a) * bits_to_float64(b))
                self.assertEqual(actual, expected)

    def test_subnormal_and_overflow_multiplication(self) -> None:
        two = 0x40000000
        half = 0x3F000000
        neg_half = 0xBF000000
        min_sub = 0x00000001

        self.assertEqual(mul_bits(min_sub, two, 'nearest')[0], 0x00000002)
        self.assertEqual(mul_bits(min_sub, half, 'nearest')[0], 0x00000000)
        self.assertEqual(mul_bits(min_sub, half, 'up')[0], 0x00000001)
        self.assertEqual(mul_bits(min_sub, neg_half, 'nearest')[0], 0x80000000)
        self.assertEqual(mul_bits(min_sub, neg_half, 'down')[0], 0x80000001)

        two_pow_127 = pack(0, 254, 0)
        self.assertEqual(mul_bits(two_pow_127, two, 'nearest')[0], INF_BITS)
        self.assertEqual(mul_bits(two_pow_127, two, 'up')[0], INF_BITS)
        self.assertEqual(mul_bits(two_pow_127, two, 'chop')[0], MAX_FINITE_BITS)
        self.assertEqual(mul_bits(two_pow_127, two, 'down')[0], MAX_FINITE_BITS)

class TestComputeAPI(unittest.TestCase):
    '''Verify high-level compute() results, trace sections, and argument validation.'''

    def test_compute_add_and_mul(self) -> None:
        add_res = compute('add', '0.1', '0.2', 'nearest')
        self.assertEqual(add_res.op, 'add')
        self.assertEqual(add_res.mode, 'nearest')
        self.assertEqual(add_res.a.bits, 0x3DCCCCCD)
        self.assertEqual(add_res.b.bits, 0x3E4CCCCD)
        self.assertEqual(add_res.result.bits, 0x3E99999A)
        self.assertIn('— Computation —', add_res.steps)
        self.assertIn('— Result —', add_res.steps)

        mul_res = compute('mul', '0x3FC00000', '-2', 'nearest')
        self.assertEqual(mul_res.result.bits, 0xC0400000)

    def test_compute_invalid_args(self) -> None:
        with self.assertRaises(ValueError):
            compute('sub', '1', '2', 'nearest')
        with self.assertRaises(ValueError):
            compute('add', '1', '2', 'unknown')


class TestArithmeticEdgeCases(unittest.TestCase):
    '''Verify cancellation, Sterbenz subtraction, commutativity, and subnormal ties.'''

    def test_subtraction_across_power_of_two_boundary(self) -> None:
        one = 0x3F800000
        neg_pow_m25 = 0xB3000000
        neg_pow_m26 = 0xB2800000
        neg_three_halves_m25 = 0xB3400000

        self.assertEqual(add_bits(one, neg_pow_m25, 'nearest')[0], 0x3F800000)
        self.assertEqual(add_bits(one, neg_pow_m25, 'up')[0], 0x3F800000)
        self.assertEqual(add_bits(one, neg_pow_m25, 'chop')[0], 0x3F7FFFFF)
        self.assertEqual(add_bits(one, neg_pow_m25, 'down')[0], 0x3F7FFFFF)

        self.assertEqual(add_bits(one, neg_pow_m26, 'nearest')[0], 0x3F800000)
        self.assertEqual(add_bits(one, neg_three_halves_m25, 'nearest')[0], 0x3F7FFFFF)

    def test_sterbenz_exact_subtraction_all_modes(self) -> None:
        pairs = (
            (0x3FC00000, 0xBF800000),
            (0x3F800001, 0xBF800000),
            (0x00800000, 0x80400000),
        )
        for a, b in pairs:
            expected_frac = to_fraction(a) + to_fraction(b)
            self.assertIsNotNone(expected_frac)
            for mode in MODES:
                with self.subTest(a=hex(a), b=hex(b), mode=mode):
                    bits, _ = add_bits(a, b, mode)
                    self.assertEqual(to_fraction(bits), expected_frac)

    def test_addition_carry_out_and_massive_exponent_gap(self) -> None:
        just_below_two = 0x3FFFFFFF
        pow_m24 = 0x33800000
        self.assertEqual(add_bits(just_below_two, pow_m24, 'nearest')[0], 0x40000000)

        min_sub = 0x00000001
        self.assertEqual(add_bits(MAX_FINITE_BITS, min_sub, 'nearest')[0], MAX_FINITE_BITS)
        self.assertEqual(add_bits(MAX_FINITE_BITS, min_sub, 'chop')[0], MAX_FINITE_BITS)
        self.assertEqual(add_bits(MAX_FINITE_BITS, min_sub, 'down')[0], MAX_FINITE_BITS)
        self.assertEqual(add_bits(MAX_FINITE_BITS, min_sub, 'up')[0], INF_BITS)

        for zero in (0x00000000, 0x80000000):
            for mode in MODES:
                with self.subTest(zero=hex(zero), mode=mode):
                    self.assertEqual(add_bits(zero, MAX_FINITE_BITS, mode)[0], MAX_FINITE_BITS)

    def test_commutativity_all_modes(self) -> None:
        pairs = (
            (0x3DCCCCCD, 0x3E4CCCCD),
            (0x00000001, 0x00800000),
            (0x80000000, 0x00000000),
            (0xC2ED4000, 0x41200000),
        )
        for a, b in pairs:
            for mode in MODES:
                with self.subTest(a=hex(a), b=hex(b), mode=mode):
                    self.assertEqual(add_bits(a, b, mode)[0], add_bits(b, a, mode)[0])
                    self.assertEqual(mul_bits(a, b, mode)[0], mul_bits(b, a, mode)[0])

    def test_multiplication_subnormal_ties_and_boundaries(self) -> None:
        half = 0x3F000000
        two = 0x40000000

        self.assertEqual(mul_bits(0x00400000, two, 'nearest')[0], 0x00800000)

        even_tie_bits = 0x00800001
        self.assertEqual(mul_bits(even_tie_bits, half, 'nearest')[0], 0x00400000)
        self.assertEqual(mul_bits(even_tie_bits, half, 'up')[0], 0x00400001)
        self.assertEqual(mul_bits(even_tie_bits, half, 'chop')[0], 0x00400000)
        self.assertEqual(mul_bits(even_tie_bits, half, 'down')[0], 0x00400000)

        odd_tie_bits = 0x00800003
        self.assertEqual(mul_bits(odd_tie_bits, half, 'nearest')[0], 0x00400002)

        self.assertEqual(mul_bits(0x3F800001, pack(0, 254, 0), 'nearest')[0], 0x7F000001)
        self.assertEqual(mul_bits(0x3F800000, MAX_FINITE_BITS, 'nearest')[0], MAX_FINITE_BITS)

    def test_parse_operand_and_compute_directed_mode(self) -> None:
        self.assertEqual(parse_operand('  0x00000000  ', 'A').bits, 0x00000000)

        for bad, label in (('-0x3F800000', 'A'), ('0x3F80_0000', 'B')):
            with self.subTest(bad=bad, label=label):
                with self.assertRaises(ValueError) as ctx:
                    parse_operand(bad, label)
                self.assertIn(f'Operand {label}:', str(ctx.exception))

        chop_res = compute('add', '0.1', '0.2', 'chop')
        self.assertEqual(chop_res.result.bits, 0x3E999999)
        self.assertEqual(
            to_fraction(0x3DCCCCCD) + to_fraction(0x3E4CCCCD),
            Fraction(40265319, 1) * pow2(-27),
        )


class TestArithmeticFaults(unittest.TestCase):
    '''Verify mode checks on special cases, extreme operands, and bool rejection.'''

    def test_add_bits_validates_mode_on_special_cases(self) -> None:
        for a, b in (
            (QNAN_BITS, 0x00000000),
            (INF_BITS, 0x3F800000),
            (0x00000000, 0x00000000),
        ):
            with self.subTest(a=hex(a), b=hex(b)):
                with self.assertRaises(ValueError):
                    add_bits(a, b, 'invalid')

    def test_mul_bits_validates_mode_on_special_cases(self) -> None:
        for a, b in (
            (QNAN_BITS, 0x00000000),
            (INF_BITS, 0x3F800000),
            (0x00000000, 0x3F800000),
        ):
            with self.subTest(a=hex(a), b=hex(b)):
                with self.assertRaises(ValueError):
                    mul_bits(a, b, 'invalid')

    def test_parse_operand_specials_do_not_claim_decimal_rounding(self) -> None:
        for special in ('inf', 'nan', 'snan'):
            with self.subTest(special=special):
                parsed = parse_operand(special, 'A')
                self.assertFalse(
                    any('Decimal operands' in step for step in parsed.steps),
                )

    def test_compute_extreme_decimal_operands(self) -> None:
        self.assertEqual(compute('add', '1e1000000', '1', 'nearest').result.bits, INF_BITS)
        # 1e-1000000 underflows to +0 during round-to-nearest-even operand pre-conversion.
        self.assertEqual(compute('add', '1e-1000000', '0', 'up').result.bits, 0x00000000)
        # Subnormal min * 0.5 rounds up to min subnormal when directed toward +inf.
        self.assertEqual(compute('mul', '0x00000001', '0.5', 'up').result.bits, 0x00000001)

    def test_add_and_mul_reject_booleans(self) -> None:
        with self.assertRaises(ValueError):
            add_bits(True, False, 'nearest')
        with self.assertRaises(ValueError):
            mul_bits(True, False, 'nearest')


if __name__ == '__main__':
    unittest.main()
