"""Application lifecycle rules. Persistence is handled by a future repository."""

from types import MappingProxyType

TRANSITIONS = MappingProxyType({
    "DRAFT": frozenset({"SUBMITTED", "CANCELLED"}),
    "SUBMITTED": frozenset({"UNDER_REVIEW", "CANCELLED"}),
    "UNDER_REVIEW": frozenset({"MORE_INFORMATION_REQUIRED", "OFFER_READY", "DECLINED"}),
    "MORE_INFORMATION_REQUIRED": frozenset({"UNDER_REVIEW", "CANCELLED"}),
    "OFFER_READY": frozenset({"OFFER_ACCEPTED", "DECLINED", "CANCELLED"}),
    "OFFER_ACCEPTED": frozenset({"FEE_PAYMENT_PENDING", "CANCELLED"}),
    "FEE_PAYMENT_PENDING": frozenset({"FEE_CONFIRMED", "CANCELLED"}),
    "FEE_CONFIRMED": frozenset({"PROCESSING"}),
    "PROCESSING": frozenset({"DISBURSEMENT_PENDING", "DECLINED"}),
    "DISBURSEMENT_PENDING": frozenset({"DISBURSED", "PROCESSING"}),
    "DISBURSED": frozenset(),
    "DECLINED": frozenset(),
    "CANCELLED": frozenset(),
})


def validate_transition(current: str, proposed: str, *, confirmation_reference: str | None = None) -> None:
    """Validate a proposed transition without recording or executing it.

    Confirmation references must come from a completed external workflow.
    Their presence alone does not establish that the external event occurred.
    """
    if proposed not in TRANSITIONS.get(current, frozenset()):
        raise ValueError(f"Transition {current} to {proposed} is not allowed")
    if proposed in {"FEE_CONFIRMED", "DISBURSED"} and not (confirmation_reference or "").strip():
        raise ValueError("A recorded confirmation reference is required")
