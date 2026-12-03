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
    def _row_map(self, text: str, base: int, n: int) -> dict[str, str]:  # Got this from
        result = round_number(text, base, n)                             # Stack Overflow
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

    def test_current_negative_remainder_and_chop_zero_behavior(self) -> None:
        neg = round_number('-0.12', 10, 1)
        self.assertEqual(neg.discarded_text, '2')
        self.assertEqual(neg.remainder, '4/5')

        chop_zero = round_number('-0.01', 10, 1)
        rows = {row.method: row.result for row in chop_zero.rows}
        self.assertEqual(chop_zero.kept_text, '-0.0')
        self.assertEqual(rows['Chop (toward zero)'], '0.0')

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

if __name__ == '__main__':
    unittest.main()
