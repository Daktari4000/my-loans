# Business workflow implementation plan

## Verified starting point

- The backend entry point currently registers pricing and health only.
- Application, account and staff route modules are placeholders.
- Transactional lending operations and dashboard projections exist in
  `backend/app/database/`. They have isolated synthetic integration tests.
- Borrower and admin frontend read adapters exist. The application submit and
  admin decision interfaces are not connected to persistent operations.
- The linked production catalog returned no visible public tables and the
  migration history was empty at this inspection. Local SQL proposals remain
  outside the migrations directory. Managed schemas are outside this finding.
- No production data or migrations were changed during this inspection.

## Dependencies and boundaries

The business layer needs an identified borrower for borrower operations and an
identified staff actor for review operations. The external security integration
must supply these identities and its approved interfaces before real borrower
or staff workflows can be connected. The business layer must never infer
identity from a form field. Security controls are owned by the security engineer.

The payment boundary accepts confirmed outcomes from an independent trusted
server process. No M-Pesa PIN, OTP, verification code or payment-code entry is
part of the current application. Pending payments remain pending until a trusted
confirmation exists.

## Stage 1 — agree the data contract

1. Compare the existing catalog and proposed tables, including any managed
   schema dependencies, with the business documents.
2. Confirm package pricing, fee treatment, repayment allocation, due dates,
   offer expiry, cancellation rules and accounting recognition with the team.
3. Have the responsible engineer finalize the database deployment package and
   approve it before any production migration. Keep existing records intact.
4. Verify the proposed business schema and transactions in a disposable
   PostgreSQL environment without Docker.

## Stage 2 — application submission

1. Map the existing wizard fields to the application and borrower records.
2. Reuse the existing quote calculation and submission transaction.
3. Generate the application reference on the server and return it only after
   the transaction succeeds.
4. Connect the wizard to the application server once the external identity
   interface is available. Show pending, success and recoverable error states.
5. Test retries, rollback, unsupported packages and duplicate submissions.

## Stage 3 — admin review and offers

1. Connect the application queue to the shared application projection.
2. Connect review, information requests, decline and offer creation to the
   existing transaction methods.
3. Connect borrower offer acceptance to the same offer record.
4. Test the status sequence and simultaneous decisions using synthetic data.

## Stage 4 — borrower portal

1. Connect overview, application history, tracking events, offers, loans,
   schedules, payments, statements and support to the shared projections.
2. Connect support submission and track status changes.
3. Refresh the relevant views after successful actions. Preserve form data
   when a request fails.
4. Test that the same application reference and status appear in both portals.

## Stage 5 — loan and payment records

1. Record confirmed fee and disbursement outcomes only through the trusted
   external confirmation boundary.
2. Create the loan and schedule after confirmed disbursement.
3. Record confirmed repayments, allocations and balanced journals in one
   transaction. Reconcile excess payments separately.
4. Verify loan closure, duplicate confirmations, failed transactions and
   statement totals using synthetic records.

## Stage 6 — release verification

Run the full borrower-to-admin journey against a disposable database and
application server. Verify error states and mobile layouts. Document remaining
workspace contracts for reports, notifications delivery, support and other
admin sections. Request explicit approval before production migrations or
production data changes.
