from typing import Callable

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from supabase import Client, create_client

from app.config import get_settings
from app.security.jwt import verify_access_token

bearer = HTTPBearer(auto_error=False)


def maybe_single_data(query):
    """Return one Supabase row or None when no row matches.

    postgrest's ``maybe_single().execute()`` returns ``None`` itself for an
    empty result set, rather than a response object with ``data = None``.
    Normalizing that behavior here keeps an unassociated borrower a safe
    authorization result instead of turning it into a 500 response.
    """
    response = query.maybe_single().execute()
    return response.data if response is not None else None


def get_db() -> Client:
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise RuntimeError("Supabase server credentials are required")
    return create_client(settings.supabase_url, settings.supabase_service_role_key)


def current_claims(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required")
    return verify_access_token(credentials.credentials)


def application_context(claims=Depends(current_claims), db=Depends(get_db)):
    """Allow a verified Supabase user to submit the first application.

    This intentionally does not require an existing active borrower profile:
    the application transaction provisions a pending profile from the verified
    Auth subject. Staff identities are excluded so a staff account cannot be
    converted into a borrower by posting to the public application route.
    Account reads and other borrower actions use borrower_context below and
    remain active-account-only.
    """
    staff = maybe_single_data(
        db.table("staff_members")
        .select("id,status")
        .eq("auth_user_id", claims["sub"])
    )
    if staff:
        raise HTTPException(status_code=403, detail="Staff accounts cannot submit borrower applications")
    return {"claims": claims}


def borrower_context(claims=Depends(current_claims), db=Depends(get_db)):
    row = maybe_single_data(
        db.table("borrower_profiles")
        .select("id,auth_user_id,account_status,national_id_last4_hmac")
        .eq("auth_user_id", claims["sub"])
    )
    if not row or row.get("account_status") != "active":
        raise HTTPException(status_code=403, detail="Borrower account unavailable")
    return {"claims": claims, "profile": row, "db": db}


def payment_context(claims=Depends(current_claims), db=Depends(get_db)):
    """Allow a verified owner to see/initiate only their own provider payment.

    Pending borrowers are intentionally allowed here because a confirmed fee is
    part of the controlled activation workflow. This dependency does not grant
    dashboard, offer, or loan access.
    """
    row = maybe_single_data(
        db.table("borrower_profiles")
        .select("id,auth_user_id,account_status,email,display_name")
        .eq("auth_user_id", claims["sub"])
    )
    if not row or row.get("account_status") not in {"pending", "active"}:
        raise HTTPException(status_code=403, detail="Payment access denied")
    return {"claims": claims, "profile": row, "db": db}


def staff_context(claims=Depends(current_claims), db=Depends(get_db)):
    row = maybe_single_data(
        db.table("staff_members")
        .select("id,auth_user_id,email,role,status")
        .eq("auth_user_id", claims["sub"])
    )
    if not row or row.get("status") != "active":
        raise HTTPException(status_code=403, detail="Staff access denied")
    return {"claims": claims, "staff": row, "db": db}


def staff_roles(*roles: str) -> Callable:
    def check(ctx=Depends(staff_context)):
        if ctx["staff"]["role"] not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permission")
        return ctx
    return check
