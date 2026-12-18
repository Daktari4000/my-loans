"""Calculations for returning fees that have already been charged."""

from decimal import Decimal, InvalidOperation

CENT = Decimal("0.01")


def calculate_full_fee_refund(*, fee_paid: Decimal, fee_already_refunded: Decimal) -> Decimal:
    """Calculate the remaining full refund without initiating a payment.

    The caller must establish that a full refund is due. No fee is requested
    or collected by this calculation.
    """
    for value in (fee_paid, fee_already_refunded):
        try:
            valid = (isinstance(value, Decimal) and value.is_finite()
                     and value >= 0 and value == value.quantize(CENT))
        except InvalidOperation:
            valid = False
        if not valid:
            raise ValueError("Refund amounts must be non-negative Decimal values in whole cents")
    if fee_already_refunded > fee_paid:
        raise ValueError("Refunds cannot exceed the fee paid")
    return (fee_paid - fee_already_refunded).quantize(CENT)
