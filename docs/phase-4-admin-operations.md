# Phase 4 — Staff and admin operations

## Authorization model

Supabase Auth authenticates the subject. The API then looks up `public.staff_members` by `auth_user_id` and requires `status = 'active'`. Roles come from that server-side mapping, never from client-supplied claims. Current roles are `super_admin`, `operations_manager`, `loan_officer`, `finance_officer`, `risk_officer`, `customer_support`, and `auditor`.

Permission groups in `backend/app/security/permissions.py` separate read, review, offer, support, payment investigation, finance, staff administration, and pricing actions. Finance-only endpoints are used for controlled manual disbursement and repayment reconciliation.

## Implemented admin surface

- Authenticated admin projections: overview, borrowers, applications, approvals, offers, loans, repayments, payments, M-Pesa payment records, ledger, pricing, support, notifications, staff, and security audit events.
- Existing review, offer, support, manual disbursement, and manual repayment operations are backed by the same transaction-scoped repository as borrower views.
- Status-query investigation is restricted to staff with payment-read permission.
- Staff provisioning creates a mapping for an already-created Supabase Auth user and always starts it as `invited`; no public staff registration or client-side role assignment exists.
- Super-admin status changes are audited through `security_audit_events`.
- The admin UI uses the Supabase session bearer token for both reads and writes, checks `/security/staff/me`, and signs out through Supabase instead of using a preview alert.

## Explicit source-of-truth boundaries

Risk, KYC, reports, and settings routes return an honest empty projection marked `implemented: false` because the inspected live schema has no corresponding source tables. The dashboard does not invent metrics. Those domains require an approved schema and policy decision before being activated.
