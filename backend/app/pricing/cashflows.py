"""Illustrative borrower cash flows for an explicitly chosen fee treatment.

These scenarios do not initiate payments or change the approved quote.
A refund scenario assumes the fee is returned in full at disbursement,
without interest on the returned fee.
"""

from dataclasses import dataclass
from decimal import Decimal

from app.pricing.service import LoanQuote
from app.pricing.refunds import calculate_full_fee_refund


@dataclass(frozen=True)
class BorrowerCashFlow:
    fee_treatment: str
    upfront_fee: Decimal
    loan_principal: Decimal
    returned_fee: Decimal
    total_disbursed: Decimal
    net_received_after_fee: Decimal
    total_repayment: Decimal
    net_cost_of_credit: Decimal


def calculate_cash_flow(quote: LoanQuote, *, fee_treatment: str) -> BorrowerCashFlow:
    """Compare separate payment with a full refund at disbursement.

    The repayment schedule remains based on the quoted principal.
    Fee treatment must be selected explicitly by the caller.
    """
    if fee_treatment not in ("separate", "refunded_on_disbursement"):
        raise ValueError("Unsupported fee treatment")
    returned_fee = (
        calculate_full_fee_refund(fee_paid=quote.withdrawal_fee, fee_already_refunded=Decimal("0.00"))
        if fee_treatment == "refunded_on_disbursement" else Decimal("0.00")
    )
    total_disbursed = quote.principal + returned_fee
    return BorrowerCashFlow(
        fee_treatment=fee_treatment,
        upfront_fee=quote.withdrawal_fee,
        loan_principal=quote.principal,
        returned_fee=returned_fee,
        total_disbursed=total_disbursed,
        net_received_after_fee=total_disbursed - quote.withdrawal_fee,
        total_repayment=quote.total_repayment,
        net_cost_of_credit=quote.total_repayment + quote.withdrawal_fee - total_disbursed,
    )
