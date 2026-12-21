"""Read-only package pricing endpoints."""

from fastapi import APIRouter, HTTPException

from app.pricing.cashflows import calculate_cash_flow
from app.pricing.service import WITHDRAWAL_FEES, quote_package

router = APIRouter(prefix="/pricing", tags=["pricing"])


@router.get("/packages")
def list_packages():
    return [
        {"amount": amount, "withdrawal_fee": fee, "months": 12}
        for amount, fee in WITHDRAWAL_FEES.items()
    ]


@router.get("/quote")
def get_quote(amount: int, months: int = 12):
    try:
        quote = quote_package(amount, months)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    refund_preview = calculate_cash_flow(quote, fee_treatment="refunded_on_disbursement")
    return {
        "refund_preview": {
            "status": "proposed",
            "returned_fee": str(refund_preview.returned_fee),
            "total_disbursed": str(refund_preview.total_disbursed),
            "net_received_after_fee": str(refund_preview.net_received_after_fee),
            "net_cost_of_credit": str(refund_preview.net_cost_of_credit),
        },
        "principal": str(quote.principal),
        "months": quote.months,
        "monthly_rate": str(quote.monthly_rate),
        "pricing_basis": quote.pricing_basis,
        "interest": str(quote.interest),
        "withdrawal_fee": str(quote.withdrawal_fee),
        "total_repayment": str(quote.total_repayment),
        "total_outlay": str(quote.total_outlay),
        "instalments": [str(value) for value in quote.instalments],
    }
