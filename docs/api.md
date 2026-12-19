# Planned API contract

The API is planned under `/api/v1`. The routes below describe the intended integration. They are not available in the current placeholder backend.

## Public and borrower routes

| Method and path | Purpose |
| --- | --- |
| `GET /health` | Report API availability |
| `GET /products` | List available products and package information |
| `GET /products/{id}` | Retrieve one product |
| `POST /quotes` | Calculate a quote for a product, amount and term |
| `POST /accounts` | Register a borrower account |
| `POST /accounts/sign-in` | Begin an account session |
| `POST /accounts/sign-out` | End the current session |
| `GET /accounts/me` | Retrieve the current profile |
| `PATCH /accounts/me` | Update supported profile fields |
| `POST /applications` | Save a submitted application |
| `GET /applications` | List the borrower's applications |
| `GET /applications/{id}` | Retrieve application details and next action |
| `GET /applications/{id}/events` | Retrieve the status timeline |
| `GET /applications/{id}/offer` | Retrieve an available offer |
| `POST /offers/{id}/accept` | Record acceptance of the displayed offer |
| `POST /offers/{id}/decline` | Record the borrower's decision to decline the offer |
| `GET /loans` | List the borrower's loans |
| `GET /loans/{id}` | Retrieve loan details and balances |
| `GET /loans/{id}/schedule` | Retrieve instalments and their status |
| `GET /loans/{id}/statement` | Retrieve a generated statement |
| `POST /repayments/requests` | Request an approved repayment payment flow |
| `GET /payments` | List payment records |
| `GET /payments/{id}` | Retrieve payment status |
| `POST /support/tickets` | Submit a support request |
| `GET /support/tickets` | List the borrower's support requests |

Provider result routes are implemented for Daraja payment and disbursement outcomes. The finance/admin disbursement request is manual and authorized; no borrower route, callback or background job may initiate a payout. Staff and administrator routes remain permission-controlled.

## Quote response

A quote should include product and pricing references, currency, principal, term in months, monthly rate, interest, fee, fee treatment, amount to be disbursed, total repayment, total customer outlay and the repayment schedule. Include the approved APR disclosure when available. Include quote expiry when the business uses expiring quotes.

For example, KES 20,000 over 12 months at 1.6% flat monthly interest produces KES 3,840 interest and KES 23,840 principal plus interest. A separately paid KES 999 fee gives KES 24,839 total outlay. The indicative monthly instalment is KES 1,986.67 before rounding adjustments.

## Application response

Submission returns the saved application reference, status, submitted time, current next action and any available quote reference. The status response includes event history and the expected processing deadline when the relevant event has occurred.

## Error and repeat handling

Use consistent business error codes for unsupported amounts, missing pricing, expired quotes, invalid state changes, missing records and unavailable payment services. Return a pending state for a payment awaiting its final outcome. Repeated submissions of the same business request must return its recorded outcome without creating a second financial event.

Document request and response models when the routes are implemented. List endpoints should support pagination. The frontend should retain form entries when a request fails.
