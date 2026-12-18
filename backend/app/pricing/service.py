"""Loan package quotes. Amounts are in Kenyan shillings."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from types import MappingProxyType

CENT = Decimal("0.01")
MONTHLY_RATE = Decimal("0.016")

# Fixed package prices supplied by the business.
WITHDRAWAL_FEES = MappingProxyType({
    1000: 199,
    3000: 299,
    5000: 399,
    10000: 599,
    20000: 999,
    30000: 1499,
    50000: 1600,
    100000: 4999,
})


@dataclass(frozen=True)
class LoanQuote:
    principal: Decimal
    months: int
    monthly_rate: Decimal
    interest: Decimal
    withdrawal_fee: Decimal
    total_repayment: Decimal
    total_outlay: Decimal
    instalments: tuple[Decimal, ...]


def quote_package(amount: int, months: int = 12) -> LoanQuote:
    """Quote a supplied package with its fee paid separately.

    The final instalment absorbs rounding differences. This is an indicative
    calculation pending approval of the agreement and fee treatment.
    """
    if type(amount) is not int or amount not in WITHDRAWAL_FEES:
        raise ValueError("Unsupported loan package")
    if type(months) is not int or months != 12:
        raise ValueError("Only the supplied 12-month term is currently supported")

    principal = Decimal(amount).quantize(CENT)
    fee = Decimal(WITHDRAWAL_FEES[amount]).quantize(CENT)
    interest = (principal * MONTHLY_RATE * months).quantize(CENT, rounding=ROUND_HALF_UP)
    total = principal + interest
    regular = (total / months).quantize(CENT, rounding=ROUND_HALF_UP)
    instalments = (regular,) * (months - 1) + (total - regular * (months - 1),)
    return LoanQuote(principal, months, MONTHLY_RATE, interest, fee, total, total + fee, instalments)
