# Security suite integration status

The supplied security suite was reviewed and partially integrated. It is a foundation
package, not a complete borrower, application, loan, repayment or payment system.

## Integrated

- FastAPI JWT/Supabase authorization modules and security routes.
- Supabase staff and borrower server-side authorization checks.
- National ID last-four HMAC comparison and atomic attempt-window RPC usage.
- Security audit event helper.
- Supabase security foundation SQL migration.
- Vite Supabase browser client and borrower OTP sign-in entry.
- Environment variable examples and backend dependencies.

## Explicitly not implemented or not production-ready

- Full borrower application, tracking, dashboard and status workflow.
- Unique random public tracking-reference generation and lifecycle.
- Staff permission matrix for every operational action.
- Loan, repayment schedule, payment history and notification product tables.
- Trusted server-side payment confirmation integration.
- Complete RLS policies for application and financial tables.
- CSRF controls for cookie-authenticated mutations.
- Production security headers, monitoring, alerting and restore tests.
- Deployed Supabase project credentials and migration execution.

Do not interpret the presence of a payment event or a payment callback as
authorization to create an account or advance an application. No M-Pesa PIN,
OTP or borrower-entered transaction code is collected by this integration.

## Deployment boundary

Apply the security foundation migration only to an approved development or staging
project after comparing it with the live catalog and existing borrower schema.
The migration is not a substitute for the missing application schema and RLS review.
Production deployment requires credentials, schema reconciliation, staff provisioning,
redirect and SMTP configuration, and operational sign-off.
