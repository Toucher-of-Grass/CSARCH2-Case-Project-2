'''Unit, edge-case, and fault tests for base-2 and base-10 positional rounding.'''
from __future__ import (
    annotations,
)

import unittest

from decimal import (
    ROUND_CEILING,
    ROUND_DOWN,
    ROUND_FLOOR,
    ROUND_HALF_EVEN,
    Decimal,
)

from fp32.rounding import (
    MAX_DIGITS,
    format_scaled,
    round_number,
)

class TestFormatScaled(unittest.TestCase):
    '''Verify decimal and binary fixed-point string formatting.'''

    def test_decimal_formatting(self) -> None:
        self.assertEqual(format_scaled(123, 2, 10), '1.23')
        self.assertEqual(format_scaled(5, 3, 10), '0.005')
        self.assertEqual(format_scaled(-5, 3, 10), '-0.005')
        self.assertEqual(format_scaled(12, 0, 10), '12')
        self.assertEqual(format_scaled(0, 2, 10), '0.00')

    def test_binary_formatting(self) -> None:
        self.assertEqual(format_scaled(0b1101, 2, 2), '11.01')
        self.assertEqual(format_scaled(-1, 3, 2), '-0.001')
        self.assertEqual(format_scaled(0b101, 0, 2), '101')

class TestRoundNumber(unittest.TestCase):
    '''Verify all four rounding modes, input validation, and Decimal.quantize oracle parity.'''

    def _row_map(self, text: str, base: int, n: int) -> dict[str, str]:
        '''Run round_number and index formatted results by rounding method label.'''
        result = round_number(text, base, n)
        return {row.method: row.result for row in result.rows}

    def test_exact_value(self) -> None:
        res = round_number('1.25', 10, 2)
        self.assertEqual(res.shown_input, '1.25')
        self.assertEqual(res.kept_text, '1.25')
        self.assertEqual(res.discarded_text, '')
        self.assertEqual(res.remainder, '0')
        for row in res.rows:
            self.assertEqual(row.result, '1.25')

    def test_decimal_positive_and_negative(self) -> None:
        pos = self._row_map('1.23', 10, 1)
        self.assertEqual(pos['Chop (toward zero)'], '1.2')
        self.assertEqual(pos['Round up (toward positive infinity)'], '1.3')
        self.assertEqual(pos['Round down (toward negative infinity)'], '1.2')
        self.assertEqual(pos['Round to nearest, ties to even'], '1.2')

        neg = self._row_map('-1.23', 10, 1)
        self.assertEqual(neg['Chop (toward zero)'], '-1.2')
        self.assertEqual(neg['Round up (toward positive infinity)'], '-1.2')
        self.assertEqual(neg['Round down (toward negative infinity)'], '-1.3')
        self.assertEqual(neg['Round to nearest, ties to even'], '-1.2')

    def test_decimal_ties_to_even(self) -> None:
        self.assertEqual(
            self._row_map('1.25', 10, 1)['Round to nearest, ties to even'],
            '1.2',
        )
        self.assertEqual(
            self._row_map('1.35', 10, 1)['Round to nearest, ties to even'],
            '1.4',
        )
        self.assertEqual(
            self._row_map('-1.25', 10, 1)['Round to nearest, ties to even'],
            '-1.2',
        )
        self.assertEqual(
            self._row_map('-1.35', 10, 1)['Round to nearest, ties to even'],
            '-1.4',
        )

    def test_binary_rounding_and_split(self) -> None:
        res = round_number('0.1101101', 2, 4)
        self.assertEqual(res.kept_text, '0.1101')
        self.assertEqual(res.discarded_text, '101')
        self.assertEqual(res.shown_input, '0.1101 | 101')
        self.assertEqual(res.remainder, '5/8')

        rows = {row.method: row.result for row in res.rows}
        self.assertEqual(rows['Chop (toward zero)'], '0.1101')
        self.assertEqual(rows['Round up (toward positive infinity)'], '0.1110')
        self.assertEqual(rows['Round down (toward negative infinity)'], '0.1101')
        self.assertEqual(rows['Round to nearest, ties to even'], '0.1110')

        tie_even = self._row_map('0.101', 2, 2)
        self.assertEqual(tie_even['Round to nearest, ties to even'], '0.10')

        tie_odd = self._row_map('0.111', 2, 2)
        self.assertEqual(tie_odd['Round to nearest, ties to even'], '1.00')

    def test_zero_digits_and_trailing_padding(self) -> None:
        zero_places = round_number('12.7', 10, 0)
        self.assertEqual(zero_places.kept_text, '12')
        self.assertEqual(zero_places.discarded_text, '7')
        self.assertEqual(zero_places.shown_input, '12 | 7')
        rows = {row.method: row.result for row in zero_places.rows}
        self.assertEqual(rows['Chop (toward zero)'], '12')
        self.assertEqual(rows['Round up (toward positive infinity)'], '13')
        self.assertEqual(rows['Round down (toward negative infinity)'], '12')
        self.assertEqual(rows['Round to nearest, ties to even'], '13')

        padded = round_number('1.5', 10, 4)
        self.assertEqual(padded.kept_text, '1.5000')
        self.assertEqual(padded.discarded_text, '')
        for row in padded.rows:
            self.assertEqual(row.result, '1.5000')

    def test_shorthand_decimal_forms(self) -> None:
        self.assertEqual(round_number('.5', 10, 1).kept_text, '0.5')
        self.assertEqual(round_number('12.', 10, 2).kept_text, '12.00')

    def test_decimal_oracle_cross_check(self) -> None:
        samples = (
            '0.000',
            '3.14159',
            '-3.14159',
            '2.50',
            '-2.50',
            '3.50',
            '-3.50',
            '9.999',
            '-9.999',
        )
        modes = (
            ('Chop (toward zero)', ROUND_DOWN),
            ('Round up (toward positive infinity)', ROUND_CEILING),
            ('Round down (toward negative infinity)', ROUND_FLOOR),
            ('Round to nearest, ties to even', ROUND_HALF_EVEN),
        )
        for text in samples:
            for n in (0, 1, 2):
                rows = self._row_map(text, 10, n)
                quant = Decimal(10) ** (-n)
                dec = Decimal(text)
                for label, dec_mode in modes:
                    with self.subTest(text=text, n=n, label=label):
                        expected = str(dec.quantize(quant, rounding=dec_mode))
                        self.assertEqual(rows[label], expected)

    def test_max_digits_and_invalid_inputs(self) -> None:
        res = round_number('1.5', 10, MAX_DIGITS)
        self.assertEqual(len(res.kept_text.split('.')[1]), MAX_DIGITS)

        bad_calls = (
            ('1.5', 8, 1),
            ('1.5', 10, -1),
            ('1.5', 10, MAX_DIGITS + 1),
            ('1.5', 10, 1.5),
            ('', 10, 1),
            ('.', 10, 1),
            ('-.', 10, 1),
            ('012', 2, 1),
            ('1.2.3', 10, 1),
            ('1' * 2001, 10, 1),
        )
        for text, base, n in bad_calls:
            with self.subTest(text=text[:10], base=base, n=n):
                with self.assertRaises(ValueError):
                    round_number(text, base, n)  # type: ignore[arg-type]


class TestRoundingEdgeCases(unittest.TestCase):
    '''Verify multi-place carries, negative binary ties, zero inputs, and length limits.'''

    def _row_map(self, text: str, base: int, n: int) -> dict[str, str]:
        '''Run round_number and index formatted results by rounding method label.'''
        result = round_number(text, base, n)
        return {row.method: row.result for row in result.rows}

    def test_carry_propagation_across_200_places(self) -> None:
        dec_input = '1.' + '9' * 250
        dec_rows = self._row_map(dec_input, 10, MAX_DIGITS)
        self.assertEqual(
            dec_rows['Chop (toward zero)'],
            '1.' + '9' * MAX_DIGITS,
        )
        self.assertEqual(
            dec_rows['Round up (toward positive infinity)'],
            '2.' + '0' * MAX_DIGITS,
        )
        self.assertEqual(
            dec_rows['Round to nearest, ties to even'],
            '2.' + '0' * MAX_DIGITS,
        )

        bin_input = '1.' + '1' * 250
        bin_rows = self._row_map(bin_input, 2, MAX_DIGITS)
        self.assertEqual(
            bin_rows['Chop (toward zero)'],
            '1.' + '1' * MAX_DIGITS,
        )
        self.assertEqual(
            bin_rows['Round up (toward positive infinity)'],
            '10.' + '0' * MAX_DIGITS,
        )
        self.assertEqual(
            bin_rows['Round to nearest, ties to even'],
            '10.' + '0' * MAX_DIGITS,
        )

    def test_binary_negative_ties_and_carry(self) -> None:
        neg_odd_tie = self._row_map('-0.111', 2, 2)
        self.assertEqual(neg_odd_tie['Chop (toward zero)'], '-0.11')
        self.assertEqual(neg_odd_tie['Round up (toward positive infinity)'], '-0.11')
        self.assertEqual(neg_odd_tie['Round down (toward negative infinity)'], '-1.00')
        self.assertEqual(neg_odd_tie['Round to nearest, ties to even'], '-1.00')

        neg_even_tie = self._row_map('-0.101', 2, 2)
        self.assertEqual(neg_even_tie['Chop (toward zero)'], '-0.10')
        self.assertEqual(neg_even_tie['Round up (toward positive infinity)'], '-0.10')
        self.assertEqual(neg_even_tie['Round down (toward negative infinity)'], '-0.11')
        self.assertEqual(neg_even_tie['Round to nearest, ties to even'], '-0.10')

        carry_bin = self._row_map('11.11', 2, 1)
        self.assertEqual(carry_bin['Chop (toward zero)'], '11.1')
        self.assertEqual(carry_bin['Round up (toward positive infinity)'], '100.0')
        self.assertEqual(carry_bin['Round to nearest, ties to even'], '100.0')

    def test_zero_inputs_and_shorthand_binary(self) -> None:
        for text, base, n, expected in (
            ('0', 10, 0, '0'),
            ('0.000', 10, 2, '0.00'),
            ('0', 2, 3, '0.000'),
        ):
            with self.subTest(text=text, base=base, n=n):
                res = round_number(text, base, n)
                self.assertEqual(res.remainder, '0')
                for row in res.rows:
                    self.assertEqual(row.result, expected)

        shorthand = round_number('.101', 2, 1)
        self.assertEqual(shorthand.kept_text, '0.1')
        self.assertEqual(shorthand.discarded_text, '01')
        self.assertEqual(shorthand.remainder, '1/4')

        plus_signed = self._row_map('+1.26', 10, 1)
        self.assertEqual(plus_signed['Round to nearest, ties to even'], '1.3')

    def test_input_length_and_invalid_tokens(self) -> None:
        exactly_2000 = '0.' + '1' * 1999
        self.assertEqual(round_number(exactly_2000, 10, 1).kept_text, '0.1')

        with self.assertRaises(ValueError):
            round_number('0.' + '1' * 2000, 10, 1)

        for bad in ('+', '-', '     ', '1e2', '0.1\t2', '0.1_2'):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    round_number(bad, 10, 1)


class TestRoundingFaults(unittest.TestCase):
    '''Verify remainder magnitudes, -0 sign preservation, bool rejection, and leading zeros.'''

    def test_negative_remainder_matches_discarded_magnitude(self) -> None:
        dec_neg = round_number('-0.12', 10, 1)
        self.assertEqual(dec_neg.remainder, '1/5')

        bin_neg = round_number('-0.101', 2, 1)
        self.assertEqual(bin_neg.remainder, '1/4')

    def test_negative_value_rounding_to_zero_preserves_minus_sign(self) -> None:
        res = round_number('-0.01', 10, 1)
        rows = {row.method: row.result for row in res.rows}
        self.assertEqual(rows['Chop (toward zero)'], '-0.0')
        self.assertEqual(rows['Round up (toward positive infinity)'], '-0.0')
        self.assertEqual(rows['Round to nearest, ties to even'], '-0.0')

    def test_rejects_boolean_n(self) -> None:
        for flag in (False, True):
            with self.subTest(flag=flag):
                with self.assertRaises(ValueError):
                    round_number('1.5', 10, flag)

    def test_rejects_internal_spaces(self) -> None:
        for spaced in ('1 . 2 3', '0. 1 0 1'):
            with self.subTest(spaced=spaced):
                with self.assertRaises(ValueError):
                    round_number(spaced, 10, 1)

    def test_leading_zeros_consistent_between_kept_and_result(self) -> None:
        res = round_number('007.25', 10, 1)
        rows = {row.method: row.result for row in res.rows}
        self.assertEqual(res.kept_text, rows['Chop (toward zero)'])


if __name__ == '__main__':
    unittest.main()
