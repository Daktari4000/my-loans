"""Validation of proposed ledger entries. Posting requires a database transaction."""

from dataclasses import dataclass
from decimal import Decimal

from app.repayments.service import money, ZERO


@dataclass(frozen=True)
class LedgerEntry:
    account: str
    debit: Decimal = ZERO
    credit: Decimal = ZERO


def validate_balanced(entries: tuple[LedgerEntry, ...]) -> Decimal:
    """Return the balanced amount, or reject an invalid proposed journal."""
    if len(entries) < 2:
        raise ValueError("A journal requires at least two entries")
    for entry in entries:
        debit, credit = money(entry.debit), money(entry.credit)
        if not entry.account.strip() or (debit > 0) == (credit > 0):
            raise ValueError("Each entry needs an account and exactly one non-zero side")
    debits = sum((entry.debit for entry in entries), ZERO)
    credits = sum((entry.credit for entry in entries), ZERO)
    if debits != credits:
        raise ValueError("Journal debits and credits do not balance")
    return debits


def reversal_entries(entries: tuple[LedgerEntry, ...]) -> tuple[LedgerEntry, ...]:
    """Build an equal-and-opposite journal without mutating the posted one."""
    validate_balanced(entries)
    return tuple(LedgerEntry(entry.account, debit=entry.credit, credit=entry.debit) for entry in entries)
