"""Map a verified Supabase session onto the lending portal context.

Borrower and staff identity are loaded with the service role. The lending
store then limits each read and write to that identity. This module does not
create accounts from payment events.
"""

from fastapi import Depends

from app.lending_portal import LendingPortal
from app.lending_routes import ApplicationContext, BorrowerContext
from app.security.dependencies import application_context, borrower_context, payment_context, staff_context
from app.security.permissions import (
    FINANCE_ROLES, OFFER_ROLES, PAYMENT_READ_ROLES, PRICING_ROLES, READ_ROLES,
    REVIEW_ROLES, STAFF_ADMIN_ROLES, SUPPORT_ROLES, require_role,
)


def borrower_lending_context(ctx=Depends(borrower_context)):
    profile = ctx["profile"]
    borrower_id = str(profile["id"])

    def accept_offer(store, offer_id, *, key):
        return LendingPortal(store).accept_offer(offer_id, key=key)

    return BorrowerContext(
        borrower_id,
        accept_offer,
        auth_user_id=ctx["claims"]["sub"],
    )


def application_lending_context(ctx=Depends(application_context)):
    claims = ctx["claims"]
    return ApplicationContext(
        auth_user_id=claims["sub"],
        email=claims.get("email"),
    )


def payment_lending_context(ctx=Depends(payment_context)):
    return ctx


def staff_lending_context(ctx=Depends(staff_context)):
    return require_role(ctx, READ_ROLES)


def staff_review_context(ctx=Depends(staff_context)):
    return require_role(ctx, REVIEW_ROLES)


def staff_offer_context(ctx=Depends(staff_context)):
    return require_role(ctx, OFFER_ROLES)


def staff_support_context(ctx=Depends(staff_context)):
    return require_role(ctx, SUPPORT_ROLES)


def staff_payment_read_context(ctx=Depends(staff_context)):
    return require_role(ctx, PAYMENT_READ_ROLES)


def staff_finance_context(ctx=Depends(staff_context)):
    return require_role(ctx, FINANCE_ROLES)


def staff_admin_context(ctx=Depends(staff_context)):
    return require_role(ctx, STAFF_ADMIN_ROLES)


def staff_pricing_context(ctx=Depends(staff_context)):
    return require_role(ctx, PRICING_ROLES)
