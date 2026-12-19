"""HTTP adapters for lending business operations.

The host application supplies the borrower and staff context dependencies.
No caller identity is established by this module.
"""

from dataclasses import dataclass
from typing import Callable

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from app.database.connection import lending_transaction
from app.database.views import LendingViews
from app.lending_portal import LendingPortal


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
                          staff_offer: Callable | None = None, staff_support: Callable | None = None):
    """Build business routes using context dependencies supplied by the host."""
    router = APIRouter()
    application_dependency = application_context or borrower_context
    review_context = staff_review or staff_context
    offer_context = staff_offer or staff_review or staff_context
    support_context = staff_support or staff_context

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

    return router
