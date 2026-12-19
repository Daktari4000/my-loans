"""Transport-independent business operations for the lending portal.

The application server supplies the established borrower and staff context.
These operations do not register HTTP routes or establish caller identity.
"""

from app.database.views import LendingViews


class LendingPortal:
    def __init__(self, store):
        self.store = store
        self.views = LendingViews(store)

    def submit_application(self, borrower_id, amount, details, *, key):
        application_id = self.store.submit_application(borrower_id, amount, details=details, key=key)
        status, reference = self.store.one(
            "SELECT status, public_reference FROM public.loan_applications WHERE id = %s", (application_id,)
        )
        return dict(id=application_id, application_reference=reference, tracking_reference=reference, status=status)

    def review_application(self, application_id, decision, *, key):
        result = self.store.record_review_decision(application_id, decision, key=key)
        status, = self.store.one("SELECT status FROM public.loan_applications WHERE id = %s", (result,))
        return dict(id=result, status=status)

    def issue_offer(self, application_id, *, key):
        result = self.store.issue_offer(application_id, key=key)
        return dict(id=result, offer_id=result)

    def accept_offer(self, offer_id, *, key):
        result = self.store.accept_offer(offer_id, key=key)
        return dict(id=result, offer_id=result)

    def create_support_ticket(self, borrower_id, subject, message, *, key):
        result = self.store.create_support_ticket(borrower_id, subject, message, key=key)
        status, = self.store.one("SELECT status FROM public.support_tickets WHERE id = %s", (result,))
        return dict(id=result, status=status)

    def update_support_status(self, ticket_id, status, *, key):
        result = self.store.update_support_status(ticket_id, status, key=key)
        return dict(id=result, status=status)
