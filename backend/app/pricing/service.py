"""Loan package quotes. Amounts are in Kenyan shillings."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from types import MappingProxyType

CENT = Decimal("0.01")
MONTHLY_RATE = Decimal("0.016")
MIN_PRINCIPAL = 1_000
MAX_PRINCIPAL = 2_000_000
AVAILABLE_ENGINE_VERSION = "available-engine-2026"
AVAILABLE_ENGINE_PRODUCT_CODE = "ALL_SUPPORTED_PRODUCTS"
AVAILABLE_ENGINE_FEE_RATE_PPM = 49_990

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

# Exact package prices remain authoritative. The generalized engine uses the
# next published package tier for amounts between packages and the largest
# package's fee rate above the published table, so arbitrary whole-KSh
# requests follow one deterministic rule instead of requiring hard-coded
# one-off entries.
PACKAGE_AMOUNTS = tuple(sorted(WITHDRAWAL_FEES))
GENERAL_WITHDRAWAL_FEE_RATE = (
    Decimal(WITHDRAWAL_FEES[PACKAGE_AMOUNTS[-1]]) / Decimal(PACKAGE_AMOUNTS[-1])
)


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
    pricing_basis: str


def _withdrawal_fee_for_amount(amount: int) -> tuple[Decimal, str]:
    exact_fee = WITHDRAWAL_FEES.get(amount)
    if exact_fee is not None:
        return Decimal(exact_fee).quantize(CENT), "exact_package"

    for package_amount in PACKAGE_AMOUNTS:
        if amount < package_amount:
            return Decimal(WITHDRAWAL_FEES[package_amount]).quantize(CENT), "next_package_tier"

    fee = (Decimal(amount) * GENERAL_WITHDRAWAL_FEE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return fee, "largest_package_rate"


def quote_package(amount: int, months: int = 12) -> LoanQuote:
    """Quote any supported whole-KSh amount with its fee paid separately.

    Exact package amounts retain their published fixed fees. Intermediate
    amounts use the next published package tier; amounts above the largest
    published package use the largest package's fee rate. The final
    instalment absorbs rounding differences.
    """
    if type(amount) is not int or not MIN_PRINCIPAL <= amount <= MAX_PRINCIPAL:
        raise ValueError(
            f"Loan amount must be a whole KSh amount between {MIN_PRINCIPAL:,} and {MAX_PRINCIPAL:,}"
        )
    if type(months) is not int or months != 12:
        raise ValueError("Only the supplied 12-month term is currently supported")

    principal = Decimal(amount).quantize(CENT)
    fee, pricing_basis = _withdrawal_fee_for_amount(amount)
    interest = (principal * MONTHLY_RATE * months).quantize(CENT, rounding=ROUND_HALF_UP)
    total = principal + interest
    regular = (total / months).quantize(CENT, rounding=ROUND_HALF_UP)
    instalments = (regular,) * (months - 1) + (total - regular * (months - 1),)
    return LoanQuote(
        principal,
        months,
        MONTHLY_RATE,
        interest,
        fee,
        total,
        total + fee,
        instalments,
        pricing_basis,
    )
