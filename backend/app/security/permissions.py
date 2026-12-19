"""Staff permission checks.

Roles come from public.staff_members, never from client-supplied JWT metadata.
Payment confirmation is not an HTTP permission: confirmed payments are recorded
only by trusted server-side reconciliation.
"""

from fastapi import HTTPException

READ_ROLES = frozenset({
    "super_admin",
    "operations_manager",
    "loan_officer",
    "finance_officer",
    "risk_officer",
    "customer_support",
    "auditor",
})
REVIEW_ROLES = frozenset({"super_admin", "operations_manager", "loan_officer"})
OFFER_ROLES = frozenset({"super_admin", "operations_manager", "loan_officer"})
SUPPORT_ROLES = frozenset({"super_admin", "operations_manager", "customer_support"})
PAYMENT_READ_ROLES = frozenset({"super_admin", "operations_manager", "finance_officer", "auditor"})
FINANCE_ROLES = frozenset({"super_admin", "finance_officer"})
STAFF_ADMIN_ROLES = frozenset({"super_admin"})
PRICING_ROLES = frozenset({"super_admin", "operations_manager", "risk_officer"})


def require_role(ctx, allowed: frozenset[str]):
    role = (ctx.get("staff") or {}).get("role")
    if role not in allowed:
        raise HTTPException(status_code=403, detail="Insufficient permission")
    return ctx
