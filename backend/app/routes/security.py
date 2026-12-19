from fastapi import APIRouter, Depends, HTTPException
from supabase import Client

from app.config import get_settings
from app.schemas.security import IdentityResult, LastFourInput, ProfileResult
from app.security.audit import record_event
from app.security.dependencies import borrower_context, current_claims, get_db, staff_context
from app.security.id_check import matches

router = APIRouter(prefix="/security", tags=["security"])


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
