# Lending integration status

## Current implementation

The backend has transaction-scoped PostgreSQL operations for borrower profiles,
application submission, review decisions, offers, acceptance, confirmed fees,
confirmed disbursements, repayment allocation and balanced journal entries.
Support tickets and status changes are also recorded. Repeating the same
request key returns the original result, while reuse for different input is
rejected. The transaction boundary is provided by
`app.database.connection.lending_transaction`.

Dashboard projections in `app.database.views` read the same application,
offer, loan and payment records. They provide borrower and admin summaries
and lists for the implemented lending workspaces. The views take an already
identified borrower reference where applicable. They do not establish an
identity or deliver a response over HTTP.

## Database review

The linked production project's migration history returned no migrations.
Read-only catalog queries found no visible public relations or public columns.
A read-only connection using the configured database URL also reported zero
public tables. Managed schemas and any records outside the inspected public
schema remain outside this conclusion.

The local pricing and lending proposals are in `supabase/proposals/`.
They remain unexecuted. The proposed pricing version is a draft and must be
approved separately, with fee treatment explicitly decided. The lending
proposal assumes new public tables and depends on the pricing proposal.
A fresh deployment-time catalog comparison and a reviewed migration plan
remain necessary. No production migrations or financial writes were made.

## Verification

The unit tests cover pricing, schedules, lifecycle rules, allocation and
journal validation. Integration tests use an isolated in-memory SQLite
representation of the proposed tables and synthetic records. They cover the
full business lifecycle, shared dashboard projections, repeat requests,
rollback, loan closure, excess payments and support status changes.

These tests do not verify PostgreSQL row locking, concurrent transactions,
the actual proposed PostgreSQL DDL or the browser-to-server handoff. Those
checks require a disposable PostgreSQL test environment and an integrated
application entry point.

## Remaining work

- Obtain explicit approval before applying any production migration.
- Confirm the fee treatment, repayment allocation order, first due date and
  accounting recognition rules with the business.
- Connect the application wizard and borrower and admin actions to the
  transaction layer through the application server. Existing HTTP routes
  still serve pricing and health only.
- Connect the existing dashboard read adapters to the server's responses.
  Additional admin sections for risk, verification, reporting, staff,
  settings and audit need their own data contracts.
- Complete account/session integration and verify that each dashboard
  receives the appropriate records before using real borrower data.
- Verify the complete browser flow against a disposable PostgreSQL database,
  including simultaneous submissions and failed transactions.
- Integrate M-Pesa confirmations and reconciliation when gateway access is
  available. Confirmation methods in the transaction layer require an
  independently confirmed external reference and amount. They do not contact
  the gateway.
