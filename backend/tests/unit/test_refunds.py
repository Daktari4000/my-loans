from decimal import Decimal
import unittest

from app.pricing.refunds import calculate_full_fee_refund
from app.pricing.routes import get_quote

D = Decimal


class FeeRefundTests(unittest.TestCase):
    def test_remaining_refund_excludes_previous_refunds(self):
        self.assertEqual(calculate_full_fee_refund(fee_paid=D("599"), fee_already_refunded=D("200")), D("399.00"))
        self.assertEqual(calculate_full_fee_refund(fee_paid=D("599"), fee_already_refunded=D("599")), D("0.00"))

    def test_invalid_refunds_are_rejected(self):
        for paid, refunded in [(D("-1"), D("0")), (D("599"), D("600")), (D("1.001"), D("0")),
                               (D("NaN"), D("0")), (D("Infinity"), D("0")), (599, D("0"))]:
            with self.subTest(paid=paid, refunded=refunded), self.assertRaises(ValueError):
                calculate_full_fee_refund(fee_paid=paid, fee_already_refunded=refunded)

    def test_quote_labels_refund_as_proposed(self):
        quote = get_quote(10000)
        self.assertEqual(quote["refund_preview"]["status"], "proposed")
        self.assertEqual(quote["refund_preview"]["total_disbursed"], "10599.00")
        self.assertEqual(quote["refund_preview"]["net_cost_of_credit"], "1920.00")
        self.assertEqual(quote["total_repayment"], "11920.00")


if __name__ == "__main__":
    unittest.main()
