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


class ApplicationInput(BaseModel):
    amount: int
    details: dict[str, str] = Field(default_factory=dict)


class ReviewInput(BaseModel):
    decision: str


class TicketInput(BaseModel):
    subject: str
    message: str


class TicketStatusInput(BaseModel):
    status: str


def create_lending_router(*, borrower_context: Callable, staff_context: Callable,
                          transaction_factory=lending_transaction):
    """Build business routes using context dependencies supplied by the host."""
    router = APIRouter()

    def run(operation):
        try:
            with transaction_factory() as store:
                return operation(store)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    def read_borrower(context, resource):
        return run(lambda store: {
            "data": LendingViews(store).borrower_view(context.borrower_id, resource)
        })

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
        return run(lambda store: {"data": LendingViews(store).events(context.borrower_id, application_id)})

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
        return run(lambda store: {"data": LendingViews(store).schedule(context.borrower_id, loan_id)})

    @router.get("/loans/{loan_id}/statement")
    def loan_statement(loan_id: str, context: BorrowerContext = Depends(borrower_context)):
        return run(lambda store: {"data": LendingViews(store).statement(context.borrower_id, loan_id)})

    @router.get("/support/tickets")
    def borrower_tickets(context: BorrowerContext = Depends(borrower_context)):
        return read_borrower(context, "support")

    @router.get("/notifications")
    def borrower_notifications(context: BorrowerContext = Depends(borrower_context)):
        return read_borrower(context, "notifications")

    @router.post("/applications")
    def submit_application(body: ApplicationInput, key: str = Header(alias="Idempotency-Key"),
                           context: BorrowerContext = Depends(borrower_context)):
        return run(lambda store: {"data": LendingPortal(store).submit_application(
            context.borrower_id, body.amount, body.details, key=key
        )})

    @router.post("/offers/{offer_id}/accept")
    def accept_offer(offer_id: str, key: str = Header(alias="Idempotency-Key"),
                     context: BorrowerContext = Depends(borrower_context)):
        return run(lambda store: {"data": context.accept_offer(store, offer_id, key=key)})

    @router.post("/support/tickets")
    def create_ticket(body: TicketInput, key: str = Header(alias="Idempotency-Key"),
                      context: BorrowerContext = Depends(borrower_context)):
        return run(lambda store: {"data": LendingPortal(store).create_support_ticket(
            context.borrower_id, body.subject, body.message, key=key
        )})

    @router.get("/admin/{resource}")
    def admin_resource(resource: str, q: str = "", offset: int = 0, limit: int = 50,
                       context=Depends(staff_context)):
        return run(lambda store: LendingViews(store).admin_view(
            resource, search=q, offset=offset, limit=limit
        ))

    @router.post("/admin/applications/{application_id}/review")
    def review_application(application_id: str, body: ReviewInput,
                           key: str = Header(alias="Idempotency-Key"), context=Depends(staff_context)):
        return run(lambda store: {"data": LendingPortal(store).review_application(
            application_id, body.decision, key=key
        )})

    @router.post("/admin/applications/{application_id}/offer")
    def issue_offer(application_id: str, key: str = Header(alias="Idempotency-Key"),
                    context=Depends(staff_context)):
        return run(lambda store: {"data": LendingPortal(store).issue_offer(application_id, key=key)})

    @router.post("/admin/support/tickets/{ticket_id}/status")
    def update_ticket(ticket_id: str, body: TicketStatusInput,
                      key: str = Header(alias="Idempotency-Key"), context=Depends(staff_context)):
        return run(lambda store: {"data": LendingPortal(store).update_support_status(ticket_id, body.status, key=key)})

    return router
