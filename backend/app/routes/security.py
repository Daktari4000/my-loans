from fastapi import APIRouter, Depends, HTTPException
from supabase import Client

from app.config import get_settings
from app.schemas.security import IdentityResult, LastFourInput, ProfileResult, StaffStatusInput
from app.security.audit import record_event
from app.security.dependencies import borrower_context, current_claims, get_db, staff_context
from app.security.id_check import matches

router = APIRouter(prefix="/security", tags=["security"])

BORROWER_TERMS_VERSION = "2026-03"
BORROWER_PRIVACY_VERSION = "2026-03"


@router.get("/me", response_model=ProfileResult)
def me(claims=Depends(current_claims), db: Client = Depends(get_db)):
    uid = claims["sub"]
    staff = db.table("staff_members").select("role,status").eq("auth_user_id", uid).maybe_single().execute().data
    if staff and staff["status"] == "active":
        return ProfileResult(user_id=uid, email=claims.get("email"), account_type="staff", role=staff["role"])
    borrower = db.table("borrower_profiles").select("account_status").eq("auth_user_id", uid).maybe_single().execute().data
    if borrower and borrower["account_status"] == "active":
        return ProfileResult(user_id=uid, email=claims.get("email"), account_type="borrower")
    raise HTTPException(status_code=403, detail="Account access unavailable")


@router.get("/staff/me")
def staff_me(ctx=Depends(staff_context)):
    row = ctx["staff"]
    return {"staff_id": row["id"], "email": row["email"], "role": row["role"], "status": row["status"]}


@router.post("/staff", status_code=403)
def provision_staff():
    raise HTTPException(
        status_code=403,
        detail="Staff registration is disabled; the single staff account is provisioned through a controlled deployment operation",
    )


@router.post("/borrower/policy-acceptance")
def record_borrower_policy_acceptance(claims=Depends(current_claims), db: Client = Depends(get_db)):
    """Record the borrower-only terms/privacy acknowledgement server-side.

    The browser checkbox is a presentation gate, not an authentication factor.
    This endpoint is called only after Supabase has issued a valid access token,
    and staff identities are explicitly excluded from the borrower record.
    """
    uid = claims["sub"]
    staff = db.table("staff_members").select("id").eq("auth_user_id", uid).maybe_single().execute().data
    if staff:
        record_event(db, uid, "borrower_terms_privacy_acceptance", "denied", {
            "scope": "borrower_sign_in",
            "reason": "staff_identity",
        })
        raise HTTPException(status_code=403, detail="Borrower policy acceptance is unavailable for staff accounts")

    record_event(db, uid, "borrower_terms_privacy_acceptance", "success", {
        "scope": "borrower_sign_in",
        "terms_version": BORROWER_TERMS_VERSION,
        "privacy_version": BORROWER_PRIVACY_VERSION,
        "terms_path": "/compliance/terms",
        "privacy_path": "/compliance/privacy",
    })
    return {
        "data": {
            "accepted": True,
            "terms_version": BORROWER_TERMS_VERSION,
            "privacy_version": BORROWER_PRIVACY_VERSION,
        }
    }


@router.post("/staff/{staff_id}/status")
def update_staff_status(staff_id: str, payload: StaffStatusInput, ctx=Depends(staff_context)):
    require_role(ctx, STAFF_ADMIN_ROLES)
    result = ctx["db"].table("staff_members").update({"status": payload.status}).eq("id", staff_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Staff member not found")
    record_event(ctx["db"], ctx["claims"]["sub"], "staff_status_changed", "success",
                 {"staff_id": staff_id, "status": payload.status})
    return {"data": result.data[0]}


@router.post("/borrower/verify-id-last4", response_model=IdentityResult)
def verify_id_last4(payload: LastFourInput, ctx=Depends(borrower_context)):
    db = ctx["db"]
    uid = ctx["claims"]["sub"]
    allowed = db.rpc("consume_id_last4_attempt", {"p_user_id": uid}).execute().data
    if not allowed:
        record_event(db, uid, "borrower_id_last4_check", "rate_limited")
        return IdentityResult(verified=False, message="We could not verify those details. Try again later or contact support.")
    stored = ctx["profile"].get("national_id_last4_hmac") or ""
    ok = matches(payload.last4, stored, get_settings().id_last4_hmac_key)
    record_event(db, uid, "borrower_id_last4_check", "success" if ok else "failure")
    return IdentityResult(
        verified=ok,
        message="Identity details matched." if ok else "We could not verify those details. Check the digits or contact support.",
    )
