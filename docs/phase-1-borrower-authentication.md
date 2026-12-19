# Phase 1 borrower authentication and provisioning

## Scope and outcome

Phase 1 connects the borrower registration and application flow to Supabase
Auth and the FastAPI API. Borrowers create an account with a password, confirm
their email address, and keep the Supabase session in the browser. Protected
API calls send the Supabase access token as a Bearer token. Supabase Auth owns
password storage and verification; the application database never stores a
borrower password.

The API verifies the token against Supabase JWKS and checks the issuer,
audience, expiry, issued-at time, and subject before using the subject as the
borrower's identity. The server never trusts a borrower ID, email address, or
role supplied by the browser.

## Request flow

1. `BorrowerAuthPage` uses Supabase password sign-up for `/signup` and the
   signed-out `/application` entry, while `/login` and `/dashboard` use
   password sign-in. Redirect targets are same-origin and path-only.
2. New borrowers confirm the email link before continuing to the application.
   Password reset uses a separate same-origin recovery route and never reveals
   whether an email address exists.
3. Supabase returns a session containing an access token. The frontend keeps
   the session in Supabase's configured browser storage and obtains the current
   token with `supabase.auth.getSession()` immediately before protected API
   calls.
4. `fetchWithBearer` adds `Authorization: Bearer <access-token>` to borrower
   view requests and state-changing lending requests. Loan submissions also
   retain their `Idempotency-Key` across a retry.
5. FastAPI obtains the JWKS signing key and verifies the access token. The
   expected issuer is `SUPABASE_JWT_ISSUER`, or the configured Supabase URL with
   `/auth/v1` appended when the explicit issuer is omitted. The audience is
   `authenticated` by default.
6. Existing borrower views and lending actions resolve the profile by the
   verified Auth UUID (`borrower_profiles.auth_user_id`) and allow access only
   when `account_status = 'active'`.
7. A verified Auth user without a profile may submit the first application.
   The API validates the name and National ID, creates a profile with
   `account_status = 'pending'`, and creates the application in the same
   database transaction. A repeated Auth UUID or idempotency key returns the
   original result rather than creating a second profile or application.
8. Staff identities are rejected by the first-application API guard. An admin
   session therefore cannot be converted into a borrower by posting directly
   to the public application endpoint.
9. Pending users receive the application result but cannot use the borrower
   dashboard. Suspended and disabled profiles are denied with a safe `403`.
10. The borrower dashboard resolves `/api/v1/security/me` before loading borrower
   data. An active staff identity is redirected to `/admin`; a pending,
   suspended, disabled or otherwise unassociated identity receives an explicit
   application/account-state message instead of a misleading preview-service
   error.
11. Empty Supabase `maybe_single()` results are normalized as missing rows, so
   a confirmed Auth user without a borrower profile receives the intended safe
   account-state response instead of an API `500`.
12. The borrower sign-in form starts with an unchecked Terms and Conditions /
    Privacy Policy checkbox. The `Sign in` button is disabled until the borrower
    ticks it; a submit attempt without acceptance focuses the checkbox and shows
    a clear error. The links open `/compliance/terms` and `/compliance/privacy`.
13. After Supabase password authentication succeeds, the frontend calls the
    server-only `/api/v1/security/borrower/policy-acceptance` endpoint. The API
    rejects staff identities, writes the borrower acknowledgement to the
    existing restricted `security_audit_events` table with server-controlled
    policy revisions and paths, and only then allows the redirect to continue.

## Identity and data handling

- The full National ID is accepted only for the request-time identity check.
- The database stores a keyed HMAC of the last four digits, not the full ID.
- The full ID is excluded from the idempotency record and application details.
- The HMAC key is required server-side; provisioning fails closed if it is not
  configured.
- The M-Pesa number is a validated application contact/disbursement field. It
  is stored as application detail and is not used as an authentication factor.
- The flow does not collect a dashboard PIN, SMS OTP, M-Pesa PIN, STK payment
  code, or other payment credential. Supabase Auth handles the borrower
  password and the application never persists it.
- The Terms and Conditions / Privacy Policy checkbox is a borrower sign-in
  acknowledgement only. It is not email verification, does not replace
  Supabase Auth, and is not displayed on the staff/admin route.
- Consent audit records contain the authenticated user ID, server timestamp,
  scope, policy revisions, and canonical document paths. The browser does not
  write to the audit table directly and cannot choose the recorded revisions.
- Audit metadata redacts password, PIN, OTP, token, authorization, and National
  ID-shaped values before persistence.

## Hosted Supabase inspection

The hosted project inspected for this change is the `Hustler` project in
`eu-west-2` (`ufehwksvcqvuckegxstw`). It was reported as active and healthy.
The following checks were read-only:

- Hosted migrations include the security foundation, pricing baseline, lending
  core, application-details tracking, and Safaricom payment confirmation
  migrations.
- The live `public.borrower_profiles` table contains `auth_user_id`,
  `account_status`, `national_id_last4_hmac`, and `email`; it does **not** have
  a `national_id_number` column.
- RLS is enabled on the public tables inspected. There are no broad
  `anon`/`authenticated` table grants; the service role has the operational
  privileges used by the API.
- Hosted security, performance, and health issue checks returned no warnings.
- The hosted migration history already contains the local production schema
  changes through `single_admin_auth_guard`; no additional schema migration is
  required for password sign-up because Supabase Auth owns the password.
- The untracked local migration candidates were not replayed: they duplicate
  hosted changes and some target columns that do not exist in the live schema.
- The Auth cleanup leaves only the provisioned `info@agapehaven.online` staff
  identity and its single active `super_admin` mapping. Previously created
  non-admin Auth identities were revoked/removed; no borrower profile was
  attached to either identity, and no admin route or staff mapping was changed.

The local migration history contains older candidates that refer to
`national_id_number`. They must not be replayed against the hosted project.
Any future schema change must be reconciled with the hosted migration history,
reviewed, and explicitly approved before it is applied.

## Files changed

- `backend/app/security/jwt.py`: Supabase JWKS access-token verification.
- `backend/app/security/dependencies.py` and
  `backend/app/security/lending_bridge.py`: verified identity dependencies.
- `backend/app/lending_routes.py` and `backend/app/lending_portal.py`: first
  application submission and active-account authorization.
- `backend/app/database/repositories.py`: idempotent Auth UUID provisioning,
  HMAC-only identity persistence, and transaction-safe profile/application
  creation.
- `backend/app/security/audit.py`: sensitive audit metadata redaction.
- `frontend/src/lib/supabase.js` and
  `frontend/src/lib/authenticatedFetch.js`: session and Bearer-token helpers.
- `frontend/src/components/BorrowerAuthPage.jsx`, `BorrowerLogin.jsx`,
  `ApplicationPage.jsx`, and `BorrowerDashboard.jsx`: password sign-up,
  sign-in, mandatory borrower policy acknowledgement, password recovery, safe
  redirects, borrower-entry sequencing, and sign-out.
- `backend/app/routes/security.py`: borrower-only policy acceptance endpoint
  backed by the restricted security audit table.
- `frontend/src/services/api/borrowerViews.js` and `lendingActions.js`:
  protected API requests and idempotent submission retries.
- `frontend/src/markup/application.js` and `frontend/src/components/SiteFooter.jsx`:
  removed legacy PIN/OTP/payment-code collection, removed the obsolete hidden
  footer credential modal, and kept one validated M-Pesa contact field.
- `backend/tests/` and `frontend/tests/`: token verification, account-state
  authorization, IDOR scoping, provisioning idempotency, rollback, audit
  redaction, and Bearer-header coverage.

## Configuration required before production

Configure these through the deployment secret/configuration system; do not
commit them or place them in frontend source:

- Backend: `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` (or the supported
  secret-key alias), `SUPABASE_JWT_ISSUER` when the URL-derived issuer is not
  appropriate, and a high-entropy `ID_LAST4_HMAC_KEY`.
- Frontend: `VITE_SUPABASE_URL` and
  `VITE_SUPABASE_PUBLISHABLE_KEY`.
- Supabase Auth: email/password sign-up, email confirmation, password reset,
  and redirect allow-list entries for each approved environment origin.

The service-role key and HMAC key must remain backend-only. Frontend builds may
contain only the Supabase publishable key, never a service-role or secret key.

## Supplied integration package review

The supplied `hustler-borrower-auth-integration.zip` was inspected rather than
copied over the checkout. Its route-gate concept was adapted to the existing
borrower dashboard through the already implemented `/security/me` endpoint.
The package's second Supabase client and replacement styling were not imported.
The borrower password flow is implemented through this project's one shared
Supabase client, with the existing Hustler Loans colors, typography, layout and
navigation left unchanged. The admin route remains on its separate provisioned
staff sign-in flow.

This integration added no database schema objects and required no new
migration. The existing restricted `security_audit_events` table already
provides the server-only audit boundary for the acknowledgement. The live
borrower authorization fields and backend endpoint were verified before the
frontend gate was connected. The password registration page uses Supabase
Auth's existing email/password capability; no password or credential column
was added to public tables. The current policy revision recorded by the
endpoint is `2026-03`; update that server-controlled revision only when the
published legal documents are formally revised and approved.

Before production enablement, reconcile the local migration files with the
hosted migration history, configure a reviewed staff activation workflow for
pending borrowers, and run an end-to-end test using a disposable Supabase Auth
user. No production borrower data was created by this work.

## Verification

The following checks passed during implementation:

```text
backend: 62 passed, 4 existing pytest collection warnings
frontend request tests: 3 passed
frontend production build: passed
rendered UI smoke check: /signup, /login recovery, and /admin/login verified locally
policy acceptance tests: borrower record succeeds; staff record is rejected
git diff --check: passed
```

The final release review reruns the backend test suite, frontend request tests,
frontend production build, and `git diff --check` before the scoped commit is
created.
