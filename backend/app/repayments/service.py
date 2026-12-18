"""Pure repayment allocation calculations. No payment is posted here."""

from dataclasses import dataclass
from decimal import Decimal

from app.loans.service import Instalment

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def money(value: Decimal) -> Decimal:
    if not isinstance(value, Decimal) or not value.is_finite() or value < 0 or value != value.quantize(CENT):
        raise ValueError("Amounts must be non-negative Decimal values in whole cents")
    return value


@dataclass(frozen=True)
class InstalmentBalance:
    instalment: Instalment
    principal_paid: Decimal = ZERO
    interest_paid: Decimal = ZERO


@dataclass(frozen=True)
class Allocation:
    instalment_number: int
    principal: Decimal
    interest: Decimal


@dataclass(frozen=True)
class AllocationResult:
    allocations: tuple[Allocation, ...]
    unallocated: Decimal


def allocate_interest_first(amount: Decimal, balances: tuple[InstalmentBalance, ...]) -> AllocationResult:
    """Calculate an oldest-due, interest-first allocation for explicit review.

    This function does not select a lending policy or update balances.
    Any excess remains unallocated for a separate business decision.
    """
    remaining = money(amount)
    if remaining == 0:
        raise ValueError("Payment amount must be positive")
    if len({b.instalment.number for b in balances}) != len(balances):
        raise ValueError("Duplicate instalment number")
    allocations = []
    for balance in sorted(balances, key=lambda b: (b.instalment.due_date, b.instalment.number)):
        row = balance.instalment
        principal_left = money(row.principal_due) - money(balance.principal_paid)
        interest_left = money(row.interest_due) - money(balance.interest_paid)
        if principal_left < 0 or interest_left < 0:
            raise ValueError("Paid amount exceeds instalment component")
        interest = min(remaining, interest_left)
        remaining -= interest
        principal = min(remaining, principal_left)
        remaining -= principal
        if interest or principal:
            allocations.append(Allocation(row.number, principal, interest))
    return AllocationResult(tuple(allocations), remaining)
