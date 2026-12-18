"""Prepare an indicative application plan without submitting or storing it."""

from dataclasses import dataclass
from datetime import date

from app.loans.service import Instalment, build_schedule
from app.pricing.service import LoanQuote, quote_package


@dataclass(frozen=True)
class ApplicationPlan:
    quote: LoanQuote
    schedule: tuple[Instalment, ...]


def prepare_application(amount: int, *, first_due: date, months: int = 12) -> ApplicationPlan:
    """Build a consistent quote and proposed schedule for an application.

    The caller must determine the actual first due date from the approved
    agreement. This calculation does not create an application or a loan.
    """
    quote = quote_package(amount, months)
    return ApplicationPlan(quote, build_schedule(quote, first_due=first_due))
