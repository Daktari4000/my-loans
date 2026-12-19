# Phase 1 borrower authentication and provisioning

## Scope and outcome

Phase 1 connects the borrower application flow to Supabase Auth and the
FastAPI API without introducing a second password or PIN system. A borrower
signs in with Supabase email OTP, the browser keeps the Supabase session, and
protected API calls send the Supabase access token as a Bearer token.

The API verifies the token against Supabase JWKS and checks the issuer,
audience, expiry, issued-at time, and subject before using the subject as the
borrower's identity. The server never trusts a borrower ID, email address, or
role supplied by the browser.

## Request flow

1. `BorrowerLogin` requests a Supabase email OTP and uses a same-origin,
   path-only redirect target.
2. Supabase returns a session containing an access token. The frontend keeps
   the session in Supabase's configured browser storage and obtains the current
   token with `supabase.auth.getSession()` immediately before protected API
   calls.
3. `fetchWithBearer` adds `Authorization: Bearer <access-token>` to borrower
   view requests and state-changing lending requests. Loan submissions also
   retain their `Idempotency-Key` across a retry.
4. FastAPI obtains the JWKS signing key and verifies the access token. The
   expected issuer is `SUPABASE_JWT_ISSUER`, or the configured Supabase URL with
   `/auth/v1` appended when the explicit issuer is omitted. The audience is
   `authenticated` by default.
5. Existing borrower views and lending actions resolve the profile by the
   verified Auth UUID (`borrower_profiles.auth_user_id`) and allow access only
   when `account_status = 'active'`.
6. A verified Auth user without a profile may submit the first application.
   The API validates the name and National ID, creates a profile with
   `account_status = 'pending'`, and creates the application in the same
   database transaction. A repeated Auth UUID or idempotency key returns the
   original result rather than creating a second profile or application.
7. New borrower identities may be created only from the `/application` entry
   flow. The general `/login` and `/dashboard` entry points use
   `shouldCreateUser: false`, so an unknown email cannot create an orphaned
   Auth account by attempting to sign in there.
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

## Identity and data handling

- The full National ID is accepted only for the request-time identity check.
- The database stores a keyed HMAC of the last four digits, not the full ID.
- The full ID is excluded from the idempotency record and application details.
- The HMAC key is required server-side; provisioning fails closed if it is not
  configured.
- The M-Pesa number is a validated application contact/disbursement field. It
  is stored as application detail and is not used as an authentication factor.
- The flow does not collect a dashboard PIN, password, SMS OTP, M-Pesa PIN,
  STK payment code, or other payment credential.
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
- This implementation did not apply, alter, or replay any Supabase migration.
- The Auth cleanup leaves only the provisioned `info@agapehaven.online` staff
  identity and its single active `super_admin` mapping. Previously created
  non-admin Auth identities were revoked/removed; no borrower profile was
  attached to either identity, and no admin route or staff mapping was changed.

The untracked local migration history contains an older candidate that refers
to `national_id_number`. It must not be replayed against the hosted project.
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
- `frontend/src/components/BorrowerLogin.jsx`, `ApplicationPage.jsx`, and
  `BorrowerDashboard.jsx`: sign-in gates, safe redirects, borrower-entry
  sequencing, and sign-out.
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
- Supabase Auth: email OTP settings and redirect allow-list entries for each
  approved environment origin.

The service-role key and HMAC key must remain backend-only. Frontend builds may
contain only the Supabase publishable key, never a service-role or secret key.

## Supplied integration package review

The supplied `hustler-borrower-auth-integration.zip` was inspected rather than
copied over the checkout. Its route-gate concept was adapted to the existing
borrower dashboard through the already implemented `/security/me` endpoint.
The package's second Supabase client and password/OTP registration screens were
not imported: this project already has one shared Supabase client and an
approved passwordless email-link borrower flow, and introducing a competing
password or PIN system would create an authentication path that is not part of
the current product decision. The existing Hustler Loans colors, typography,
layout and navigation were left unchanged.

This integration added no database schema objects and required no new
migration. The live borrower authorization fields and backend endpoint were
verified before the frontend gate was connected.

Before production enablement, reconcile the local migration files with the
hosted migration history, configure a reviewed staff activation workflow for
pending borrowers, and run an end-to-end test using a disposable Supabase Auth
user. No production borrower data was created by this work.

## Verification

The following checks passed during implementation:

```text
backend: 48 passed, 3 existing pytest collection warnings
frontend request tests: 3 passed
frontend production build: passed
git diff --check: passed
```

The final release review reruns the backend test suite, frontend request tests,
frontend production build, and `git diff --check` before the scoped commit is
created.
