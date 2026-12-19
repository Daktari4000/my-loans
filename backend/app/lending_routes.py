"""HTTP adapters for lending business operations.

The host application supplies the borrower and staff context dependencies.
No caller identity is established by this module.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Callable

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field

from app.database.connection import lending_transaction
from app.database.views import LendingViews
from app.config import get_settings
from app.lending_portal import LendingPortal
from app.daraja.client import DarajaError, get_daraja_client, normalize_msisdn
from app.payments.schemas import ApplicationFeePaymentInput, RepaymentPaymentInput
from app.daraja.schemas import B2CDisbursementInput, ManualDisbursementInput, ManualRepaymentInput
from app.disbursements.service import process_b2c_callback
from app.payments.service import process_stk_callback


@dataclass
class BorrowerContext:
    borrower_id: str
    accept_offer: Callable
    auth_user_id: str | None = None


@dataclass
class ApplicationContext:
    """Verified Auth identity used only for application submission."""

    auth_user_id: str
    email: str | None = None


class RecordNotFound(Exception):
    """The caller is not allowed to see whether the record exists."""


class ApplicationInput(BaseModel):
    model_config = {"extra": "forbid"}
    amount: int
    full_name: str | None = None
    national_id_number: str | None = None
    details: dict[str, str] = Field(default_factory=dict)


class ReviewInput(BaseModel):
    model_config = {"extra": "forbid"}
    decision: str


class TicketInput(BaseModel):
    model_config = {"extra": "forbid"}
    subject: str
    message: str


class TicketStatusInput(BaseModel):
    model_config = {"extra": "forbid"}
    status: str


def bind_actor(store, context):
    store.actor_user_id = None
    store.actor_kind = None
    if isinstance(context, BorrowerContext):
        store.actor_kind = "borrower"
        store.actor_user_id = context.auth_user_id
    elif isinstance(context, ApplicationContext):
        store.actor_kind = "borrower"
        store.actor_user_id = context.auth_user_id
    elif isinstance(context, dict) and context.get("staff"):
        store.actor_kind = "staff"
        store.actor_user_id = context["staff"].get("auth_user_id")


def assert_offer_owner(store, offer_id, borrower_id):
    row = store.execute(
        "SELECT a.borrower_id FROM public.loan_offers o "
        "JOIN public.application_quotes q ON q.id = o.quote_id "
        "JOIN public.loan_applications a ON a.id = q.application_id WHERE o.id = %s",
        (offer_id,),
    ).fetchone()
    if row is None or str(row[0]) != str(borrower_id):
        raise RecordNotFound()


def create_lending_router(*, borrower_context: Callable, staff_context: Callable,
                          application_context: Callable | None = None,
                          transaction_factory=lending_transaction, staff_review: Callable | None = None,
                          staff_offer: Callable | None = None, staff_support: Callable | None = None,
                          payment_context: Callable | None = None,
                          staff_finance: Callable | None = None,
                          staff_payment_read: Callable | None = None):
    """Build business routes using context dependencies supplied by the host."""
    router = APIRouter()
    application_dependency = application_context or borrower_context
    review_context = staff_review or staff_context
    offer_context = staff_offer or staff_review or staff_context
    support_context = staff_support or staff_context
    provider_payment_context = payment_context or borrower_context
    finance_context = staff_finance or staff_context
    payment_read_context = staff_payment_read or staff_context

    def run(operation, context=None):
        try:
            with transaction_factory() as store:
                bind_actor(store, context)
                return operation(store)
        except RecordNotFound as exc:
            raise HTTPException(status_code=404, detail="Record not found") from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    def read_borrower(context, resource):
        return run(lambda store: {
            "data": LendingViews(store).borrower_view(context.borrower_id, resource)
        }, context)

    def assert_application_owner(store, application_id, borrower_id):
        row = store.execute(
            "SELECT borrower_id, public_reference FROM public.loan_applications WHERE id = %s",
            (application_id,),
        ).fetchone()
        if row is None or str(row[0]) != str(borrower_id):
            raise RecordNotFound()
        return row[1]

    def assert_loan_owner(store, loan_id, borrower_id):
        row = store.execute(
            "SELECT a.borrower_id, a.id, a.public_reference FROM public.loans l "
            "JOIN public.loan_offers o ON o.id = l.offer_id JOIN public.application_quotes q ON q.id = o.quote_id "
            "JOIN public.loan_applications a ON a.id = q.application_id WHERE l.id = %s",
            (loan_id,),
        ).fetchone()
        if row is None or str(row[0]) != str(borrower_id):
            raise RecordNotFound()
        return row[1], row[2]

    def assert_daraja_callback_ingress(request):
        settings = get_settings()
        allowed_ips = settings.daraja_callback_ip_list
        if settings.app_env == 'production' and not allowed_ips:
            raise HTTPException(status_code=503, detail='Payment callback ingress is not configured')
        if allowed_ips and (not request.client or request.client.host not in allowed_ips):
            raise HTTPException(status_code=403, detail='Payment callback source is not allowed')

    @router.get("/portal/overview")
    def borrower_overview(context: BorrowerContext = Depends(borrower_context)):
        return read_borrower(context, "overview")

    @router.get("/accounts/me")
    def borrower_account(context: BorrowerContext = Depends(borrower_context)):
        return read_borrower(context, "profile")

    @router.get("/applications")
    def borrower_applications(context: BorrowerContext = Depends(borrower_context)):
        return read_borrower(context, "applications")

    @router.get("/applications/{application_id}/events")
    def application_events(application_id: str, context: BorrowerContext = Depends(borrower_context)):
        return run(lambda store: {"data": LendingViews(store).events(context.borrower_id, application_id)}, context)

    @router.get("/offers")
    def borrower_offers(context: BorrowerContext = Depends(borrower_context)):
        return read_borrower(context, "offers")

    @router.get("/payments")
    def borrower_payments(context: BorrowerContext = Depends(borrower_context)):
        return read_borrower(context, "payments")

    @router.post("/applications/{application_id}/payments/fee")
    def initiate_fee_payment(application_id: str, body: ApplicationFeePaymentInput,
                             key: str = Header(alias="Idempotency-Key"),
                             context=Depends(provider_payment_context)):
        borrower_id = context.borrower_id if isinstance(context, BorrowerContext) else context["profile"]["id"]
        try:
            normalized_phone = normalize_msisdn(body.phone_number)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="A valid Kenyan mobile number is required") from exc
        pending = run(lambda store: store.create_pending_payment(
            application_id=application_id, purpose="WITHDRAWAL_FEE",
            amount=Decimal(store.one("SELECT fee_minor FROM public.application_quotes WHERE application_id = %s", (application_id,))[0]) / 100,
            external_reference="HL-FEE-" + str(store.one("SELECT id FROM public.loan_applications WHERE id = %s", (application_id,))[0])[:12],
            key=key, request_fingerprint=normalized_phone,
        ) if str(assert_application_owner(store, application_id, borrower_id)) else None, context)
        if not run(lambda store: store.claim_payment_initiation(pending["id"]), context):
            return {"data": pending}
        try:
            provider = get_daraja_client()
            result = provider.initiate_stk_push(
                amount_minor=pending["amount_minor"], phone_number=normalized_phone,
                account_reference=run(lambda store: assert_application_owner(store, application_id, borrower_id), context),
                transaction_description="Loan fee",
            )
        except DarajaError as exc:
            if not exc.retryable:
                run(lambda store: store.mark_provider_payment_failed(pending["id"]), context)
            raise HTTPException(status_code=502, detail="The payment provider could not accept this request") from exc
        attached = run(lambda store: (store.attach_provider_request(
            pending["id"], provider_request_id=result.checkout_request_id
        ), store.payment(pending["id"]))[1], context)
        return {"data": attached}

    @router.post("/loans/{loan_id}/payments/repayment")
    def initiate_repayment(loan_id: str, body: RepaymentPaymentInput,
                           key: str = Header(alias="Idempotency-Key"),
                           context: BorrowerContext = Depends(borrower_context)):
        try:
            normalized_phone = normalize_msisdn(body.phone_number)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="A valid Kenyan mobile number is required") from exc
        def create(store):
            application_id, reference = assert_loan_owner(store, loan_id, context.borrower_id)
            return store.create_pending_payment(
                application_id=application_id, loan_id=loan_id, purpose="REPAYMENT",
                amount=body.amount, external_reference="HL-REP-" + str(loan_id)[:12], key=key,
                request_fingerprint=normalized_phone,
            )
        pending = run(create, context)
        if not run(lambda store: store.claim_payment_initiation(pending["id"]), context):
            return {"data": pending}
        try:
            result = get_daraja_client().initiate_stk_push(
                amount_minor=pending["amount_minor"], phone_number=normalized_phone,
                account_reference=run(lambda store: assert_loan_owner(store, loan_id, context.borrower_id)[1], context),
                transaction_description="Loan repayment",
            )
        except DarajaError as exc:
            if not exc.retryable:
                run(lambda store: store.mark_provider_payment_failed(pending["id"]), context)
            raise HTTPException(status_code=502, detail="The payment provider could not accept this request") from exc
        attached = run(lambda store: (store.attach_provider_request(
            pending["id"], provider_request_id=result.checkout_request_id
        ), store.payment(pending["id"]))[1], context)
        return {"data": attached}

    @router.get("/payments/{payment_id}")
    def payment_status(payment_id: str, context=Depends(provider_payment_context)):
        borrower_id = context.borrower_id if isinstance(context, BorrowerContext) else context["profile"]["id"]
        def read(store):
            payment = store.payment(payment_id)
            owner = store.execute(
                "SELECT borrower_id FROM public.loan_applications WHERE id = %s", (payment["application_id"],)
            ).fetchone()
            if owner is None or str(owner[0]) != str(borrower_id):
                raise RecordNotFound()
            return {"data": payment}
        return run(read, context)

    @router.post("/daraja/callback/stk")
    def daraja_stk_callback(payload: dict, request: Request):
        assert_daraja_callback_ingress(request)
        try:
            result = run(lambda store: process_stk_callback(store, payload))
        except ValueError:
            # A malformed/unmatched callback is recorded as a rejected provider event
            # where possible; it must not be surfaced as a payment success.
            raise HTTPException(status_code=400, detail="Invalid payment callback")
        return {"ResultCode": 0, "ResultDesc": "Accepted", "processing": result}

    @router.post("/daraja/callback/b2c")
    def daraja_b2c_callback(payload: dict, request: Request):
        assert_daraja_callback_ingress(request)
        try:
            result = run(lambda store: process_b2c_callback(store, payload))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid disbursement callback")
        return {"ResultCode": 0, "ResultDesc": "Accepted", "processing": result}

    @router.post("/daraja/callback/b2c-timeout")
    def daraja_b2c_timeout_callback(payload: dict, request: Request):
        assert_daraja_callback_ingress(request)
        try:
            result = run(lambda store: process_b2c_callback(store, payload))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid disbursement timeout callback")
        return {"ResultCode": 0, "ResultDesc": "Accepted", "processing": result}

    @router.get("/loans")
    def borrower_loans(context: BorrowerContext = Depends(borrower_context)):
        return read_borrower(context, "loans")

    @router.get("/loans/{loan_id}/schedule")
    def loan_schedule(loan_id: str, context: BorrowerContext = Depends(borrower_context)):
        return run(lambda store: {"data": LendingViews(store).schedule(context.borrower_id, loan_id)}, context)

    @router.get("/loans/{loan_id}/statement")
    def loan_statement(loan_id: str, context: BorrowerContext = Depends(borrower_context)):
        return run(lambda store: {"data": LendingViews(store).statement(context.borrower_id, loan_id)}, context)

    @router.get("/support/tickets")
    def borrower_tickets(context: BorrowerContext = Depends(borrower_context)):
        return read_borrower(context, "support")

    @router.get("/notifications")
    def borrower_notifications(context: BorrowerContext = Depends(borrower_context)):
        return read_borrower(context, "notifications")

    @router.post("/applications")
    def submit_application(body: ApplicationInput, key: str = Header(alias="Idempotency-Key"),
                           context=Depends(application_dependency)):
        if isinstance(context, ApplicationContext):
            if not body.full_name or not body.national_id_number:
                raise HTTPException(status_code=422, detail="Name and national ID are required")
            return run(lambda store: {"data": LendingPortal(store).submit_application_for_auth(
                context.auth_user_id,
                context.email,
                body.full_name,
                body.national_id_number,
                body.amount,
                body.details,
                key=key,
            )}, context)
        return run(lambda store: {"data": LendingPortal(store).submit_application(
            context.borrower_id, body.amount, body.details, key=key
        )}, context)

    @router.post("/offers/{offer_id}/accept")
    def accept_offer(offer_id: str, key: str = Header(alias="Idempotency-Key"),
                     context: BorrowerContext = Depends(borrower_context)):
        def action(store):
            assert_offer_owner(store, offer_id, context.borrower_id)
            return {"data": context.accept_offer(store, offer_id, key=key)}
        return run(action, context)

    @router.post("/support/tickets")
    def create_ticket(body: TicketInput, key: str = Header(alias="Idempotency-Key"),
                      context: BorrowerContext = Depends(borrower_context)):
        return run(lambda store: {"data": LendingPortal(store).create_support_ticket(
            context.borrower_id, body.subject, body.message, key=key
        )}, context)

    @router.get("/admin/{resource}")
    def admin_resource(resource: str, q: str = "", offset: int = 0, limit: int = 50,
                       context=Depends(staff_context)):
        return run(lambda store: LendingViews(store).admin_view(
            resource, search=q, offset=offset, limit=limit
        ), context)

    @router.post("/admin/applications/{application_id}/review")
    def review_application(application_id: str, body: ReviewInput,
                           key: str = Header(alias="Idempotency-Key"), context=Depends(review_context)):
        return run(lambda store: {"data": LendingPortal(store).review_application(
            application_id, body.decision, key=key
        )}, context)

    @router.post("/admin/applications/{application_id}/offer")
    def issue_offer(application_id: str, key: str = Header(alias="Idempotency-Key"),
                    context=Depends(offer_context)):
        return run(lambda store: {"data": LendingPortal(store).issue_offer(application_id, key=key)}, context)

    @router.post("/admin/support/tickets/{ticket_id}/status")
    def update_ticket(ticket_id: str, body: TicketStatusInput,
                      key: str = Header(alias="Idempotency-Key"), context=Depends(support_context)):
        return run(lambda store: {"data": LendingPortal(store).update_support_status(ticket_id, body.status, key=key)}, context)

    @router.post("/admin/payments/{payment_id}/status-query")
    def query_payment_status(payment_id: str, context=Depends(payment_read_context)):
        payment = run(lambda store: store.payment(payment_id), context)
        if not payment.get('provider_request_id'):
            raise HTTPException(status_code=409, detail='This payment has no provider request to query')
        try:
            result = get_daraja_client().query_stk_status(
                checkout_request_id=payment['provider_request_id']
            )
        except DarajaError as exc:
            raise HTTPException(status_code=502, detail='The payment provider status service is unavailable') from exc
        return {'data': {
            'payment_id': payment_id, 'provider_request_id': payment['provider_request_id'],
            'response_code': result.response_code, 'response_description': result.response_description,
            'result_code': result.result_code, 'result_description': result.result_description,
        }}

    @router.post("/admin/disbursements/{application_id}/request")
    def request_b2c_disbursement(application_id: str, body: B2CDisbursementInput,
                                 key: str = Header(alias="Idempotency-Key"),
                                 context=Depends(finance_context)):
        if not get_settings().daraja_b2c_admin_enabled:
            raise HTTPException(
                status_code=503,
                detail='Manual B2C disbursement is disabled until staging approval is complete',
            )
        try:
            first_due = date.fromisoformat(body.first_due)
            normalized_phone = normalize_msisdn(body.phone_number)
        except (AttributeError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail="A valid M-Pesa number and ISO first_due date are required") from exc
        attempt = run(lambda store: store.create_disbursement_attempt(
            application_id, normalized_phone, first_due, key=key,
        ), context)
        if attempt['status'] != 'pending':
            return {'data': attempt}
        if not run(lambda store: store.claim_disbursement_attempt(attempt['id']), context):
            return {'data': run(lambda store: store.disbursement_attempt(attempt['id']), context)}
        try:
            provider_result = get_daraja_client().initiate_b2c_payment(
                amount_minor=attempt['amount_minor'],
                phone_number=attempt['recipient_msisdn'],
            )
        except DarajaError as exc:
            if not exc.retryable:
                run(lambda store: store.fail_disbursement_attempt(
                    attempt['id'], result_description='Provider rejected the disbursement request'
                ), context)
            raise HTTPException(status_code=502, detail='The disbursement provider could not accept this request') from exc
        attached = run(lambda store: store.attach_disbursement_provider_request(
            attempt['id'],
            originator_conversation_id=provider_result.originator_conversation_id,
            conversation_id=provider_result.conversation_id,
            response_code=provider_result.response_code,
            response_description=provider_result.response_description,
        ), context)
        return {'data': attached}

    @router.post("/admin/disbursements/{application_id}/confirm")
    def confirm_disbursement(application_id: str, body: ManualDisbursementInput, key: str = Header(alias="Idempotency-Key"),
                             context=Depends(finance_context)):
        try:
            first_due = date.fromisoformat(body.first_due)
        except (AttributeError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=422, detail="first_due must be an ISO date") from exc
        return run(lambda store: {"data": store.record_confirmed_disbursement(
            application_id, body.amount, body.external_reference, first_due, key=key
        )}, context)

    @router.post("/admin/repayments/{loan_id}/confirm")
    def confirm_repayment(loan_id: str, body: ManualRepaymentInput, key: str = Header(alias="Idempotency-Key"),
                          context=Depends(finance_context)):
        return run(lambda store: {"data": store.record_confirmed_repayment(
            loan_id, body.amount, body.external_reference, key=key
        )}, context)

    return router
