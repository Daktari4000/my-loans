import unittest
from datetime import date
from decimal import Decimal

from app.applications.state import validate_transition
from app.ledger.service import LedgerEntry, validate_balanced
from app.loans.service import add_months, build_schedule
from app.pricing.service import WITHDRAWAL_FEES, quote_package
from app.repayments.service import InstalmentBalance, allocate_interest_first

D = Decimal


class LoanScheduleTests(unittest.TestCase):
    def test_all_packages_balance(self):
        for amount in WITHDRAWAL_FEES:
            with self.subTest(amount=amount):
                quote = quote_package(amount)
                rows = build_schedule(quote, first_due=date(2028, 1, 31))
                self.assertEqual(len(rows), 12)
                self.assertEqual(sum(r.principal_due for r in rows), quote.principal)
                self.assertEqual(sum(r.interest_due for r in rows), quote.interest)
                self.assertEqual(sum(r.amount_due for r in rows), quote.total_repayment)
                self.assertEqual(tuple(r.amount_due for r in rows), quote.instalments)

    def test_month_end_does_not_drift(self):
        start = date(2028, 1, 31)
        self.assertEqual(add_months(start, 1), date(2028, 2, 29))
        self.assertEqual(add_months(start, 2), date(2028, 3, 31))

    def test_allocation_preserves_excess(self):
        rows = build_schedule(quote_package(1000), first_due=date(2028, 1, 31))
        balances = tuple(InstalmentBalance(row) for row in rows)
        result = allocate_interest_first(D("2000.00"), balances)
        allocated = sum((x.principal + x.interest for x in result.allocations), D("0"))
        self.assertEqual(allocated + result.unallocated, D("2000.00"))
        self.assertGreater(result.unallocated, 0)

    def test_partial_allocation_uses_interest_first(self):
        row = build_schedule(quote_package(20000), first_due=date(2028, 1, 1))[0]
        result = allocate_interest_first(D("10.00"), (InstalmentBalance(row),))
        self.assertEqual(result.allocations[0].interest, D("10.00"))
        self.assertEqual(result.allocations[0].principal, D("0.00"))

    def test_invalid_paid_balance_is_rejected(self):
        row = build_schedule(quote_package(1000), first_due=date(2028, 1, 1))[0]
        with self.assertRaises(ValueError):
            allocate_interest_first(D("1.00"), (InstalmentBalance(row, D("9999.00")),))


class LedgerAndLifecycleTests(unittest.TestCase):
    def test_balanced_journal(self):
        self.assertEqual(validate_balanced((
            LedgerEntry("cash", debit=D("100.00")),
            LedgerEntry("receivable", credit=D("100.00")),
        )), D("100.00"))

    def test_unbalanced_and_invalid_entries_rejected(self):
        with self.assertRaises(ValueError):
            validate_balanced((LedgerEntry("a", debit=D("2.00")), LedgerEntry("b", credit=D("1.00"))))
        with self.assertRaises(ValueError):
            validate_balanced((LedgerEntry("a", debit=D("1.001")), LedgerEntry("b", credit=D("1.001"))))

    def test_lifecycle_requires_valid_transition_and_confirmation_reference(self):
        validate_transition("DRAFT", "SUBMITTED")
        with self.assertRaises(ValueError):
            validate_transition("DRAFT", "DISBURSED")
        with self.assertRaises(ValueError):
            validate_transition("DISBURSEMENT_PENDING", "DISBURSED")
        validate_transition("DISBURSEMENT_PENDING", "DISBURSED", confirmation_reference="recorded-reference")


class ApplicationPlanTests(unittest.TestCase):
    def test_plan_matches_pricing_and_schedule(self):
        from app.applications.service import prepare_application
        plan = prepare_application(30000, first_due=date(2028, 1, 31))
        self.assertEqual(plan.quote, quote_package(30000))
        self.assertEqual(sum(row.amount_due for row in plan.schedule), plan.quote.total_repayment)

    def test_amount_outside_available_engine_is_rejected(self):
        from app.applications.service import prepare_application
        with self.assertRaises(ValueError):
            prepare_application(999, first_due=date(2028, 1, 31))


if __name__ == "__main__":
    unittest.main()
