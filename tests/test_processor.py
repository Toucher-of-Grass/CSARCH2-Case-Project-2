'''Unit, edge-case, and fault tests for IEEE 754 binary32 encoding and decoding.'''
from __future__ import (
    annotations,
)

import struct
import unittest

from fractions import (
    Fraction,
)

from fp32.processor import (
    BIAS,
    INF_BITS,
    MAX_FINITE_BITS,
    MODES,
    QNAN_BITS,
    QUIET_BIT,
    SNAN_BITS,
    check_bits,
    classify,
    convert,
    describe,
    exact_decimal,
    explain,
    finite_parts,
    format_binary,
    format_hex,
    pack,
    parse_value,
    pow2,
    round_fraction,
    short_fraction,
    to_fraction,
    unpack,
)

def bits_to_float64(bits: int) -> float:
    '''Decode a 32-bit pattern via struct as an independent IEEE 754 oracle.'''
    return struct.unpack('>f', bits.to_bytes(4, 'big'))[0]

class TestBitHelpers(unittest.TestCase):
    '''Verify power-of-two, fraction formatting, validation, and bit-packing helpers.'''

    def test_pow2(self) -> None:
        self.assertEqual(pow2(0), Fraction(1))
        self.assertEqual(pow2(4), Fraction(16))
        self.assertEqual(pow2(-3), Fraction(1, 8))

    def test_short_fraction(self) -> None:
        self.assertEqual(short_fraction(Fraction(7, 1)), '7')
        self.assertEqual(short_fraction(Fraction(3, 4)), '3/4')
        long_value = Fraction(1, 10 ** 70)
        text = short_fraction(long_value, limit=60)
        self.assertEqual(len(text), 60)
        self.assertTrue(text.endswith('…'))

    def test_check_bits_valid_and_invalid(self) -> None:
        self.assertEqual(check_bits(0), 0)
        self.assertEqual(check_bits(0xFFFFFFFF), 0xFFFFFFFF)
        for bad in (-1, 0x100000000, '0x3F800000'):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    check_bits(bad)  # type: ignore[arg-type]

    def test_unpack_and_pack(self) -> None:
        cases = (
            (0x00000000, (0, 0, 0)),
            (0x80000000, (1, 0, 0)),
            (0x3F800000, (0, 127, 0)),
            (0xC2ED4000, (1, 133, 0x6D4000)),
            (0xFFFFFFFF, (1, 255, 0x7FFFFF)),
        )
        for bits, expected in cases:
            with self.subTest(bits=hex(bits)):
                self.assertEqual(unpack(bits), expected)
                self.assertEqual(pack(*expected), bits)

    def test_formatting(self) -> None:
        self.assertEqual(
            format_binary(0x3F800000),
            '0 01111111 00000000000000000000000',
        )
        self.assertEqual(format_hex(0x3F800000), '0x3F800000')
        self.assertEqual(format_hex(0x0000000A), '0x0000000A')

class TestClassificationAndDecoding(unittest.TestCase):
    '''Verify pattern classification, exact decoding, and round-trip parity with struct.'''

    def test_classify_all_classes(self) -> None:
        cases = (
            (0x00000000, 'zero'),
            (0x80000000, 'zero'),
            (0x00000001, 'subnormal'),
            (0x007FFFFF, 'subnormal'),
            (0x80000001, 'subnormal'),
            (0x00800000, 'normal'),
            (0x3F800000, 'normal'),
            (MAX_FINITE_BITS, 'normal'),
            (INF_BITS, 'infinity'),
            (0xFF800000, 'infinity'),
            (QNAN_BITS, 'qNaN'),
            (0xFFFFFFFF, 'qNaN'),
            (SNAN_BITS, 'sNaN'),
            (0xFF800001, 'sNaN'),
        )
        for bits, expected in cases:
            with self.subTest(bits=hex(bits)):
                self.assertEqual(classify(bits), expected)

    def test_finite_parts_and_to_fraction(self) -> None:
        self.assertEqual(finite_parts(0x3F800000), (0, 1 << 23, -23))
        self.assertEqual(finite_parts(0x00000001), (0, 1, -149))
        self.assertEqual(finite_parts(0x80000000), (1, 0, -149))

        self.assertEqual(to_fraction(0x3F800000), Fraction(1))
        self.assertEqual(to_fraction(0x00000001), Fraction(1, 1 << 149))
        self.assertEqual(to_fraction(0xC2ED4000), Fraction(-118625, 1000))
        self.assertEqual(to_fraction(0x80000000), Fraction(0))

        for non_finite in (INF_BITS, 0xFF800000, QNAN_BITS, SNAN_BITS):
            with self.subTest(bits=hex(non_finite)):
                with self.assertRaises(ValueError):
                    finite_parts(non_finite)
                self.assertIsNone(to_fraction(non_finite))

    def test_exact_decimal(self) -> None:
        self.assertEqual(exact_decimal(Fraction(0)), '0')
        self.assertEqual(exact_decimal(Fraction(1, 2)), '0.5')
        self.assertEqual(exact_decimal(Fraction(-118625, 1000)), '-118.625')
        self.assertEqual(exact_decimal(Fraction(3, 8)), '0.375')

    def test_struct_cross_check_and_round_trip(self) -> None:
        samples = (
            0x00000000,
            0x00000001,
            0x00400000,
            0x007FFFFF,
            0x00800000,
            0x3DCCCCCD,
            0x3F800000,
            0x3F800001,
            0xC2ED4000,
            0x7F7FFFFF,
            0xFF7FFFFF,
        )
        for bits in samples:
            with self.subTest(bits=hex(bits)):
                exact = to_fraction(bits)
                self.assertIsNotNone(exact)
                self.assertEqual(Fraction(bits_to_float64(bits)), exact)
                dec = exact_decimal(exact)
                self.assertEqual(convert(dec, 'nearest').bits, bits)

class TestParsing(unittest.TestCase):
    '''Verify valid, special, stand-in, and malformed input parsing.'''

    def test_parse_valid_numbers(self) -> None:
        parsed = parse_value('  +1_000.25 ')
        self.assertEqual(parsed.kind, 'finite')
        self.assertEqual(parsed.sign, 0)
        self.assertEqual(parsed.magnitude, Fraction(4001, 4))

        neg_zero = parse_value('-0')
        self.assertEqual(neg_zero.kind, 'finite')
        self.assertEqual(neg_zero.sign, 1)
        self.assertEqual(neg_zero.magnitude, Fraction(0))

        sci = parse_value('-.5e2')
        self.assertEqual(sci.kind, 'finite')
        self.assertEqual(sci.sign, 1)
        self.assertEqual(sci.magnitude, Fraction(50))

    def test_parse_specials(self) -> None:
        cases = (
            ('inf', 'inf', 0),
            ('+infinity', 'inf', 0),
            ('-inf', 'inf', 1),
            ('-infinity', 'inf', 1),
            ('nan', 'qnan', 0),
            ('qnan', 'qnan', 0),
            ('-nan', 'qnan', 1),
            ('snan', 'snan', 0),
            ('-snan', 'snan', 1),
        )
        for text, kind, sign in cases:
            with self.subTest(text=text):
                parsed = parse_value(text)
                self.assertEqual(parsed.kind, kind)
                self.assertEqual(parsed.sign, sign)

    def test_parse_stand_ins(self) -> None:
        huge = parse_value('1e2000')
        self.assertEqual(huge.magnitude, Fraction(10) ** 1000)
        self.assertNotEqual(huge.note, '')

        tiny = parse_value('1e-2000')
        self.assertEqual(tiny.magnitude, Fraction(1, 10 ** 1000))
        self.assertNotEqual(tiny.note, '')

    def test_parse_invalid(self) -> None:
        for bad in ('', '   ', 'abc', '1.2.3', '1e', '1' * 401):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_value(bad)

class TestRoundingAndConvert(unittest.TestCase):
    '''Verify ties-to-even, directed rounding modes, carries, subnormals, and overflow.'''

    def test_round_fraction_invalid_mode(self) -> None:
        with self.assertRaises(ValueError):
            round_fraction(0, Fraction(1), 'away')

    def test_round_fraction_ties_to_even(self) -> None:
        even_tie = Fraction(1) + pow2(-24)
        self.assertEqual(round_fraction(0, even_tie, 'nearest')[0], 0x3F800000)

        odd_tie = Fraction(1) + pow2(-23) + pow2(-24)
        self.assertEqual(round_fraction(0, odd_tie, 'nearest')[0], 0x3F800002)

    def test_round_fraction_all_modes_positive_and_negative(self) -> None:
        pos_mag = Fraction(1) + pow2(-25)
        expected_pos = {
            'nearest': 0x3F800000,
            'chop': 0x3F800000,
            'down': 0x3F800000,
            'up': 0x3F800001,
        }
        for mode in MODES:
            with self.subTest(sign=0, mode=mode):
                bits, _ = round_fraction(0, pos_mag, mode)
                self.assertEqual(bits, expected_pos[mode])

        expected_neg = {
            'nearest': 0xBF800000,
            'chop': 0xBF800000,
            'up': 0xBF800000,
            'down': 0xBF800001,
        }
        for mode in MODES:
            with self.subTest(sign=1, mode=mode):
                bits, _ = round_fraction(1, pos_mag, mode)
                self.assertEqual(bits, expected_neg[mode])

    def test_round_fraction_carry_to_next_exponent(self) -> None:
        near_two = Fraction(2) - pow2(-24)
        bits, steps = round_fraction(0, near_two, 'nearest')
        self.assertEqual(bits, 0x40000000)
        self.assertTrue(any('carried into a new bit' in step for step in steps))

    def test_round_fraction_subnormal_and_carry_to_normal(self) -> None:
        carry_up = Fraction((1 << 23) - 1) * pow2(-149) + pow2(-150)
        bits, steps = round_fraction(0, carry_up, 'nearest')
        self.assertEqual(bits, 0x00800000)
        self.assertTrue(any('smallest normal' in step for step in steps))

        half_min_sub = pow2(-150)
        self.assertEqual(round_fraction(0, half_min_sub, 'nearest')[0], 0x00000000)
        self.assertEqual(round_fraction(0, half_min_sub, 'up')[0], 0x00000001)
        self.assertEqual(round_fraction(1, half_min_sub, 'nearest')[0], 0x80000000)
        self.assertEqual(round_fraction(1, half_min_sub, 'down')[0], 0x80000001)

    def test_round_fraction_overflow_modes(self) -> None:
        huge = Fraction(10) ** 40
        self.assertEqual(round_fraction(0, huge, 'nearest')[0], INF_BITS)
        self.assertEqual(round_fraction(0, huge, 'up')[0], INF_BITS)
        self.assertEqual(round_fraction(0, huge, 'chop')[0], MAX_FINITE_BITS)
        self.assertEqual(round_fraction(0, huge, 'down')[0], MAX_FINITE_BITS)

        self.assertEqual(round_fraction(1, huge, 'nearest')[0], 0xFF800000)
        self.assertEqual(round_fraction(1, huge, 'down')[0], 0xFF800000)
        self.assertEqual(round_fraction(1, huge, 'chop')[0], 0xFF7FFFFF)
        self.assertEqual(round_fraction(1, huge, 'up')[0], 0xFF7FFFFF)

    def test_guard_round_sticky_trace(self) -> None:
        val = Fraction(1) + pow2(-24) + pow2(-26)
        _, steps = round_fraction(0, val, 'nearest')
        self.assertTrue(any('guard = 1, round = 0, sticky = 1' in step for step in steps))

    def test_convert_examples_and_specials(self) -> None:
        self.assertEqual(convert('0.1', 'nearest').bits, 0x3DCCCCCD)
        self.assertEqual(convert('-118.625', 'nearest').bits, 0xC2ED4000)

        neg_zero = convert('-0', 'nearest')
        self.assertEqual(neg_zero.bits, 0x80000000)
        self.assertEqual(neg_zero.klass, 'zero')
        self.assertEqual(neg_zero.decimal, '-0')

        self.assertEqual(convert('inf', 'nearest').bits, INF_BITS)
        self.assertEqual(convert('-inf', 'nearest').bits, 0xFF800000)
        self.assertEqual(convert('nan', 'nearest').bits, QNAN_BITS)
        self.assertEqual(convert('snan', 'nearest').bits, SNAN_BITS)
        self.assertEqual(convert('nan', 'nearest').bits & QUIET_BIT, QUIET_BIT)
        self.assertEqual(convert('snan', 'nearest').bits & QUIET_BIT, 0)

class TestProcessorEdgeCases(unittest.TestCase):
    '''Verify overflow thresholds, subnormal boundaries, extremes, and monotonicity.'''

    def test_overflow_exact_threshold_nearest(self) -> None:
        # Halfway threshold between MAX_FINITE (2^128 - 2^104) and 2^128.
        overflow_tie = ((1 << 25) - 1) * pow2(103)
        just_below_tie = overflow_tie - Fraction(1, 2)

        self.assertEqual(round_fraction(0, overflow_tie, 'nearest')[0], INF_BITS)
        self.assertEqual(round_fraction(0, just_below_tie, 'nearest')[0], MAX_FINITE_BITS)
        self.assertEqual(round_fraction(1, overflow_tie, 'nearest')[0], 0xFF800000)
        self.assertEqual(round_fraction(1, just_below_tie, 'nearest')[0], 0xFF7FFFFF)

    def test_subnormal_boundaries_all_modes(self) -> None:
        below_half = pow2(-150) - pow2(-170)
        above_half = pow2(-150) + pow2(-170)
        max_subnormal = ((1 << 23) - 1) * pow2(-149)
        subnormal_below_normal_tie = max_subnormal + pow2(-150) - pow2(-170)
        min_normal = pow2(-126)

        cases = (
            (
                below_half,
                {
                    'nearest': 0x00000000,
                    'chop': 0x00000000,
                    'down': 0x00000000,
                    'up': 0x00000001,
                },
            ),
            (
                above_half,
                {
                    'nearest': 0x00000001,
                    'chop': 0x00000000,
                    'down': 0x00000000,
                    'up': 0x00000001,
                },
            ),
            (
                max_subnormal,
                {
                    'nearest': 0x007FFFFF,
                    'chop': 0x007FFFFF,
                    'down': 0x007FFFFF,
                    'up': 0x007FFFFF,
                },
            ),
            (
                subnormal_below_normal_tie,
                {
                    'nearest': 0x007FFFFF,
                    'chop': 0x007FFFFF,
                    'down': 0x007FFFFF,
                    'up': 0x00800000,
                },
            ),
            (
                min_normal,
                {
                    'nearest': 0x00800000,
                    'chop': 0x00800000,
                    'down': 0x00800000,
                    'up': 0x00800000,
                },
            ),
        )
        for magnitude, expected_map in cases:
            for mode in MODES:
                with self.subTest(magnitude=magnitude, mode=mode):
                    bits, _ = round_fraction(0, magnitude, mode)
                    self.assertEqual(bits, expected_map[mode])

    def test_exact_decimal_extremes(self) -> None:
        min_sub_frac = to_fraction(0x00000001)
        self.assertIsNotNone(min_sub_frac)
        min_sub_dec = exact_decimal(min_sub_frac)
        self.assertTrue(min_sub_dec.startswith('0.' + '0' * 44 + '1401298464324817'))
        self.assertTrue(min_sub_dec.endswith('5'))
        self.assertEqual(len(min_sub_dec.split('.')[1]), 149)
        self.assertEqual(convert(min_sub_dec, 'nearest').bits, 0x00000001)

        max_fin_frac = to_fraction(MAX_FINITE_BITS)
        self.assertIsNotNone(max_fin_frac)
        self.assertEqual(
            exact_decimal(max_fin_frac),
            '340282346638528859811704183484516925440',
        )

    def test_parse_value_boundaries(self) -> None:
        length_400 = '1' + '0' * 399
        parsed_400 = parse_value(length_400)
        self.assertEqual(parsed_400.magnitude, Fraction(10) ** 399)
        self.assertEqual(parsed_400.note, '')

        with self.assertRaises(ValueError):
            parse_value('1' + '0' * 400)

        self.assertEqual(parse_value('1e1000').note, '')
        self.assertNotEqual(parse_value('1e1001').note, '')
        self.assertEqual(parse_value('1e-1000').note, '')
        self.assertNotEqual(parse_value('1e-1001').note, '')

        self.assertEqual(parse_value('000.000e10').magnitude, Fraction(0))
        neg_zero_sci = parse_value('-0.0e-5')
        self.assertEqual(neg_zero_sci.sign, 1)
        self.assertEqual(neg_zero_sci.magnitude, Fraction(0))

    def test_describe_and_explain_all_classes(self) -> None:
        self.assertEqual(BIAS, 127)
        cases = (
            (0x3F800000, 'normal', '1', 'Class: normal.'),
            (0x00000001, 'subnormal', None, 'Class: subnormal.'),
            (0x00000000, 'zero', '+0', 'Class: +0.'),
            (0x80000000, 'zero', '-0', 'Class: −0.'),
            (INF_BITS, 'infinity', 'positive infinity', 'Class: positive infinity.'),
            (0xFF800000, 'infinity', 'negative infinity', 'Class: negative infinity.'),
            (QNAN_BITS, 'qNaN', 'NaN (quiet)', 'Class: quiet NaN.'),
            (SNAN_BITS, 'sNaN', 'NaN (signaling)', 'Class: signaling NaN.'),
        )
        for bits, klass, dec, marker in cases:
            with self.subTest(bits=hex(bits)):
                info = describe(bits, explain(bits))
                self.assertEqual(info.klass, klass)
                if dec is not None:
                    self.assertEqual(info.decimal, dec)
                self.assertTrue(any(marker in line for line in info.steps))

    def test_mode_monotonicity_invariant(self) -> None:
        magnitudes = (
            Fraction(1, 3),
            Fraction(7, 10),
            Fraction(1) + pow2(-24),
            Fraction(1234567, 10000),
            pow2(-149) + pow2(-152),
        )
        for sign in (0, 1):
            for mag in magnitudes:
                signed_val = -mag if sign else mag
                with self.subTest(sign=sign, mag=mag):
                    down_bits, _ = round_fraction(sign, mag, 'down')
                    nearest_bits, _ = round_fraction(sign, mag, 'nearest')
                    up_bits, _ = round_fraction(sign, mag, 'up')
                    chop_bits, _ = round_fraction(sign, mag, 'chop')

                    down_val = to_fraction(down_bits)
                    nearest_val = to_fraction(nearest_bits)
                    up_val = to_fraction(up_bits)
                    chop_val = to_fraction(chop_bits)

                    self.assertIsNotNone(down_val)
                    self.assertIsNotNone(nearest_val)
                    self.assertIsNotNone(up_val)
                    self.assertIsNotNone(chop_val)
                    self.assertLessEqual(down_val, nearest_val)
                    self.assertLessEqual(nearest_val, up_val)
                    self.assertLessEqual(abs(chop_val), abs(signed_val))

class TestProcessorFaults(unittest.TestCase):
    '''Verify extreme Decimal bounds, bool rejection, and malformed input faults.'''

    def test_extreme_positive_exponent_beyond_decimal_emax(self) -> None:
        self.assertEqual(convert('1e1000000', 'nearest').bits, INF_BITS)
        self.assertEqual(convert('1e1000000', 'chop').bits, MAX_FINITE_BITS)
        self.assertEqual(convert('-1e1000000', 'up').bits, 0xFF7FFFFF)

    def test_extreme_negative_exponent_beyond_decimal_emin_directed_rounding(self) -> None:
        self.assertEqual(convert('1e-1000000', 'up').bits, 0x00000001)
        self.assertEqual(convert('-1e-1000000', 'down').bits, 0x80000001)

    def test_check_bits_rejects_booleans(self) -> None:
        for flag in (False, True):
            with self.subTest(flag=flag):
                with self.assertRaises(ValueError):
                    check_bits(flag)

    def test_parse_value_rejects_internal_spaces_and_misplaced_underscores(self) -> None:
        for malformed in ('1 e 2', '0 _ . _ 1', 'i n f'):
            with self.subTest(malformed=malformed):
                with self.assertRaises(ValueError):
                    parse_value(malformed)

if __name__ == '__main__':
    unittest.main()
