"""Transport-independent business operations for the lending portal.

The application server supplies the established borrower and staff context.
These operations do not register HTTP routes or establish caller identity.
"""

from app.config import get_settings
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

    def submit_application_for_auth(
        self,
        auth_user_id,
        email,
        full_name,
        national_id_number,
        amount,
        details,
        *,
        key,
    ):
        """Provision a pending borrower and submit one application atomically.

        The national ID is accepted only to calculate the keyed last-four HMAC;
        the repository never writes the full value to the database or request
        idempotency record.
        """
        borrower_id, account_status = self.store.provision_borrower(
            auth_user_id=auth_user_id,
            email=email,
            full_name=full_name,
            national_id_number=national_id_number,
            last4_hmac_key=get_settings().id_last4_hmac_key,
        )
        if account_status in {"suspended", "disabled"}:
            raise PermissionError("Borrower account unavailable")
        result = self.submit_application(borrower_id, amount, details, key=key)
        result["account_status"] = account_status
        return result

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
