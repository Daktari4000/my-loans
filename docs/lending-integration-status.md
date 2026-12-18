# Lending integration status

## Implemented locally

The pricing module calculates the supplied fixed packages. Application planning
combines a quote with a calendar-based repayment schedule. Lifecycle rules
validate proposed transitions, and the repayment module calculates an
oldest-due, interest-first allocation. The ledger helper checks proposed
entries for balance. These functions do not persist or execute transactions.

## Business decisions to confirm

- The existing quote calculation uses 1.6% of principal per month for 12
  months and treats the withdrawal fee as a separate outlay. Confirm the
  agreement and fee treatment before using the quote as a binding offer.
- The proposed repayment allocation applies interest before principal within
  each instalment. Confirm this policy and the handling of excess payments.
- The first repayment date must come from the approved agreement.
- Confirm the application statuses, cancellation rules, and treatment of
  declined or failed disbursements.

## Database proposal

The draft in supabase/proposals/202612180002_lending_core.sql depends on the
pricing baseline draft in the same directory. It describes application,
offer, loan, repayment, payment, disbursement and journal records. Neither
draft has been executed. The drafts require review and explicit approval
before any migration is applied. The core draft does not implement journal
balancing across rows, transaction orchestration, or account identity flows.

## Remaining integration

The application currently exposes pricing and health routes. Borrower and
staff views have read adapters, but their data workflows are not connected to
persistent services. Application submission, offer acceptance, fee
confirmation, repayment recording, disbursement, ledger posting, and
notifications still need end-to-end implementation and verification.
The M-Pesa gateway is not connected. No new public routes or live financial
transactions were introduced by these changes.
