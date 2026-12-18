"""Tests for the supplied loan package prices."""

from decimal import Decimal
import unittest

from app.pricing.service import WITHDRAWAL_FEES, quote_package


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

    def test_unsupported_inputs(self):
        for amount, months in [(1500, 12), (1000, 6), (True, 12), (1000, 0)]:
            with self.subTest(amount=amount, months=months):
                with self.assertRaises(ValueError):
                    quote_package(amount, months)


if __name__ == "__main__":
    unittest.main()
