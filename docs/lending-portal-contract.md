# Lending HTTP routes

The lending route module contains HTTP adapters for the existing business
operations. The application factory accepts host-supplied borrower and staff
context dependencies and an optional transaction factory. The default
application currently registers pricing and health only. Lending routes are
registered by the factory when the host supplies both context dependencies.

## Route coverage

All paths below are relative to the configured API prefix.

| Method | Path | Business operation |
| --- | --- | --- |
| GET | /portal/overview | Borrower overview |
| GET | /accounts/me | Borrower profile |
| GET | /applications | Borrower applications |
| POST | /applications | Submit an application |
| GET | /applications/{id}/events | Application timeline |
| GET | /offers | Borrower offers |
| POST | /offers/{id}/accept | Accept an offer using the host-supplied operation |
| GET | /loans | Borrower loans |
| GET | /loans/{id}/schedule | Repayment schedule |
| GET | /loans/{id}/statement | Loan statement |
| GET | /payments | Recorded payments |
| GET | /support/tickets | Borrower support tickets |
| POST | /support/tickets | Create a support ticket |
| GET | /notifications | Recorded notifications |
| GET | /admin/{resource} | Implemented admin projections |
| POST | /admin/applications/{id}/review | Record a review decision |
| POST | /admin/applications/{id}/offer | Issue an offer |
| POST | /admin/support/tickets/{id}/status | Update a ticket |

Mutating operations take an Idempotency-Key header. The host supplies the
borrower context, including an offer-acceptance operation, and the staff
context dependency. The route adapter does not implement these dependencies.

Admin projections currently cover overview, borrowers, applications,
approvals, offers, loans, repayments, payments, ledger, products, support
and notifications. Other dashboard sections have no implemented projection.

## Verification

The HTTP workflow tests use an isolated synthetic SQLite database and test
context dependencies. They cover submission, repeat submission, review,
offer issuance and acceptance, shared dashboard reads, and support updates.
The tests do not establish that a deployed host or the remote database is
configured for these operations.

The local application-details migration proposal remains unapplied. No
payment-provider actions or remote database changes are part of this work.
