from decimal import Decimal
import unittest

from app.pricing.cashflows import calculate_cash_flow
from app.pricing.service import WITHDRAWAL_FEES, quote_package


class BorrowerCashFlowTests(unittest.TestCase):
    def test_separate_fee(self):
        flow = calculate_cash_flow(quote_package(10000), fee_treatment="separate")
        self.assertEqual(flow.total_disbursed, Decimal("10000.00"))
        self.assertEqual(flow.net_received_after_fee, Decimal("9401.00"))
        self.assertEqual(flow.net_cost_of_credit, Decimal("2519.00"))

    def test_refund_is_returned_without_increasing_principal(self):
        flow = calculate_cash_flow(quote_package(10000), fee_treatment="refunded_on_disbursement")
        self.assertEqual(flow.upfront_fee, Decimal("599.00"))
        self.assertEqual(flow.returned_fee, Decimal("599.00"))
        self.assertEqual(flow.total_disbursed, Decimal("10599.00"))
        self.assertEqual(flow.net_received_after_fee, Decimal("10000.00"))
        self.assertEqual(flow.total_repayment, Decimal("11920.00"))
        self.assertEqual(flow.net_cost_of_credit, Decimal("1920.00"))

    def test_all_packages_reconcile(self):
        for principal in WITHDRAWAL_FEES:
            quote = quote_package(principal)
            for treatment in ("separate", "refunded_on_disbursement"):
                with self.subTest(principal=principal, treatment=treatment):
                    flow = calculate_cash_flow(quote, fee_treatment=treatment)
                    self.assertEqual(flow.total_disbursed - flow.upfront_fee, flow.net_received_after_fee)
                    self.assertEqual(flow.total_repayment - flow.net_received_after_fee, flow.net_cost_of_credit)
                    self.assertEqual(sum(quote.instalments), flow.total_repayment)

    def test_unknown_treatment_is_rejected(self):
        with self.assertRaises(ValueError):
            calculate_cash_flow(quote_package(10000), fee_treatment="unknown")


if __name__ == "__main__":
    unittest.main()
