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

Defer staff and administrator routes and screens. Earlier admin page drafts are preserved in the inactive archive. Prioritize pricing, borrower applications, account status and repayment workflows first.

## Open decisions

Record decisions on product pricing coverage, fee treatment, approval policy, repayment allocation, APR, account implementation and production deployment. See [business rules](business-rules.md) for the outstanding lending decisions.
