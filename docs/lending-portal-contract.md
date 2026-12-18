# Lending portal integration contract

## Implemented business components

The browser now prepares application, offer acceptance, support and review
actions using the same-origin action client. Successful actions refresh the
corresponding dashboard. Failed requests leave the form in place and show an
error. A retry of the same action retains its request key.

`app.lending_portal.LendingPortal` provides transport-independent business
operations over a `LendingStore` transaction. Application details are retained
with the application and appear in the admin projection. The client and
business operations are prepared for the following handoff.

| Browser action | Expected application-server path | Business operation |
| --- | --- | --- |
| Submit application | `POST /api/v1/applications` | `submit_application` |
| Accept offer | `POST /api/v1/offers/{id}/accept` | `accept_offer` |
| Review application | `POST /api/v1/admin/applications/{id}/review` | `review_application` |
| Issue offer | `POST /api/v1/admin/applications/{id}/offer` | `issue_offer` |
| Open support ticket | `POST /api/v1/support/tickets` | `create_support_ticket` |

The application server must supply the established borrower context and
transaction boundary to these operations. The browser does not supply a
borrower identifier. The current HTTP entry point does not register these
routes. The action response must contain an `id`, either directly or in
`data`. The application response also includes `application_reference` and
`status`. The `Idempotency-Key` header carries the request key.

## Database dependency

The application-details increment is prepared locally as
`supabase/proposals/202612180003_application_details.sql`, following the
pricing and lending proposals. It adds the application-details column used by
the updated repository. These proposals are outside the tracked migrations
directory. None was executed in this work.

## Verification scope

The synthetic integration suite exercises the business handoff, details
round-trip, review, offer acceptance and support status. The production
PostgreSQL schema and browser-to-server actions remain unverified until the
separate application-server and database deployment are available.

The proposed fee-refund policy remains subject to business approval. No
payment initiation, refund transfer or M-Pesa confirmation was added.
