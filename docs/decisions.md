# Architecture decisions

## Current frontend

Use the existing Hustler Loans interface as the product frontend. Preserve the design, content order, loading motion, emblem, calculator and application experience. The active implementation is React/Vite in `frontend/`. The earlier Next.js tree is preserved in `archive/next-frontend/` and is inactive.

## Backend and data

Use Python with FastAPI for the application API and Supabase PostgreSQL for persistent records. Keep business logic in Python modules. Use SQL migrations in the repository. The project owner selected Supabase as the database platform.

## Payments and hosting

Use Safaricom Daraja for approved M-Pesa workflows. Host the web and Python API on Vercel, with Supabase for data and files. The payment products and business onboarding remain prerequisites for real transactions.

## Accounts

The project owner prefers account management within Hustler Loans and has not selected an external identity provider. Account lifecycle and recovery requirements remain part of the product design. The final implementation approach is still to be decided.

## Administration

Staff and administrator routes are the control plane for lending decisions.
Borrower-facing screens never approve applications or initiate disbursements.
Every approval and disbursement must be an explicit, authorized admin action.
Earlier admin page drafts are preserved in the inactive archive.

## Human approval and disbursement policy

No automatic approval is permitted. No payment callback, timer, score,
scheduled job or provider acknowledgment may approve an application or create a
loan.

No automatic disbursement is permitted. An authorized finance user must use the
admin system to initiate each payout manually. The Safaricom callback confirms
only the request that the finance user initiated; it cannot start a new payout.
The B2C admin capability is disabled by default and is enabled only through an
approved staging-to-production change.

## Open decisions

Record decisions on product pricing coverage, fee treatment, repayment
allocation, APR, account implementation and production deployment. The approval
policy is human-only as recorded above. See [business rules](business-rules.md)
for the outstanding lending decisions.
