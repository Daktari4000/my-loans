"""Calendar-based repayment schedules for indicative loan agreements."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from app.pricing.service import LoanQuote

CENT = Decimal("0.01")


def add_months(day: date, months: int) -> date:
    if type(months) is not int:
        raise ValueError("Months must be an integer")
    index = day.month - 1 + months
    year, month = day.year + index // 12, index % 12 + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


@dataclass(frozen=True)
class Instalment:
    number: int
    due_date: date
    principal_due: Decimal
    interest_due: Decimal

    @property
    def amount_due(self) -> Decimal:
        return self.principal_due + self.interest_due


def build_schedule(quote: LoanQuote, *, first_due: date) -> tuple[Instalment, ...]:
    """Split the quoted totals across months using the supplied first due date.

    Each due date is calculated from the original date to avoid month-end drift.
    The final row absorbs principal rounding differences.
    """
    if len(quote.instalments) != quote.months or quote.months <= 0:
        raise ValueError("Quote has an invalid instalment count")
    if sum(quote.instalments, Decimal("0")) != quote.total_repayment:
        raise ValueError("Quote instalments do not match repayment total")
    principal_regular = (quote.principal / quote.months).quantize(CENT, rounding=ROUND_HALF_UP)
    rows = []
    principal_left = quote.principal
    for index, amount in enumerate(quote.instalments):
        principal = principal_left if index == quote.months - 1 else principal_regular
        interest = amount - principal
        if principal < 0 or interest < 0:
            raise ValueError("Quote cannot be split into non-negative instalments")
        rows.append(Instalment(index + 1, add_months(first_due, index), principal, interest))
        principal_left -= principal
    if principal_left != 0 or sum((r.interest_due for r in rows), Decimal("0")) != quote.interest:
        raise ValueError("Schedule does not match quote components")
    return tuple(rows)
