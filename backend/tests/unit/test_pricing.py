"""Tests for the supplied loan package prices."""

import unittest
from decimal import Decimal

from app.pricing.service import (
    MAX_PRINCIPAL,
    MIN_PRINCIPAL,
    WITHDRAWAL_FEES,
    quote_package,
)


class PackageQuoteTests(unittest.TestCase):
    def test_all_packages_have_expected_fees_and_balanced_schedule(self):
        for amount, fee in WITHDRAWAL_FEES.items():
            with self.subTest(amount=amount):
                quote = quote_package(amount)
                self.assertEqual(quote.withdrawal_fee, Decimal(fee))
                self.assertEqual(sum(quote.instalments), quote.total_repayment)
                self.assertEqual(quote.total_outlay, quote.total_repayment + quote.withdrawal_fee)

    def test_example(self):
        quote = quote_package(20000)
        self.assertEqual(quote.interest, Decimal("3840.00"))
        self.assertEqual(quote.total_repayment, Decimal("23840.00"))
        self.assertEqual(quote.total_outlay, Decimal("24839.00"))
        self.assertEqual(len(quote.instalments), 12)

    def test_exact_package_fees_remain_unchanged(self):
        quote = quote_package(100000)
        self.assertEqual(quote.withdrawal_fee, Decimal("4999.00"))
        self.assertEqual(quote.pricing_basis, "exact_package")

    def test_available_engine_quotes_intermediate_and_large_amounts(self):
        intermediate = quote_package(1500)
        self.assertEqual(intermediate.withdrawal_fee, Decimal("299.00"))
        self.assertEqual(intermediate.pricing_basis, "next_package_tier")

        large = quote_package(1_000_000)
        self.assertEqual(large.withdrawal_fee, Decimal("49990.00"))
        self.assertEqual(large.interest, Decimal("192000.00"))
        self.assertEqual(large.total_repayment, Decimal("1192000.00"))
        self.assertEqual(large.instalments[0], Decimal("99333.33"))
        self.assertEqual(large.instalments[-1], Decimal("99333.37"))
        self.assertEqual(large.pricing_basis, "largest_package_rate")

    def test_unsupported_inputs(self):
        for amount, months in [
            (MIN_PRINCIPAL - 1, 12),
            (MAX_PRINCIPAL + 1, 12),
            (1000, 6),
            (True, 12),
            (1000, 0),
        ]:
            with self.subTest(amount=amount, months=months), self.assertRaises(ValueError):
                quote_package(amount, months)


if __name__ == "__main__":
    unittest.main()
