# Integration configuration and deployment gates

## Server-only configuration

Required/optional server variables:

- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_ISSUER`, `SUPABASE_JWT_AUDIENCE`, `DATABASE_URL`.
- `DARAJA_ENVIRONMENT=sandbox` for testing or `production` only after go-live approval.
- `DARAJA_CONSUMER_KEY`, `DARAJA_CONSUMER_SECRET`, `DARAJA_SHORTCODE`, `DARAJA_PASSKEY`.
- `DARAJA_STK_CALLBACK_URL` must be a stable HTTPS URL in production.
- `DARAJA_CALLBACK_IP_ALLOWLIST` must contain the provider IPs enforced at the application/edge boundary. Do not trust a client-supplied forwarded header.
- `DARAJA_BASE_URL` is optional and should normally be omitted so the environment chooses the official host.

Never put the consumer secret, passkey, security credential, service-role key, or database URL in Vite variables, frontend source, logs, support tickets, or the ZIP package.

## Safaricom go-live checklist

- Create/approve the Daraja product and use the correct sandbox/production credentials.
- Confirm the public HTTPS callback is reachable from the provider and that the edge allowlist is active.
- Test accepted STK request, customer cancellation, timeout, insufficient funds, duplicate callback, unmatched callback, and amount mismatch.
- Confirm provider receipts in the M-Pesa business portal against internal payment records.
- Run a finance-approved reconciliation before enabling automatic borrower activation/disbursement workflows.

## Supabase and GitHub checklist

- Keep `develop` as the integration branch used for this delivery; do not push directly to `main`.
- Configure GitHub branch protection and required CI checks before merge.
- Use a secret manager for Supabase/Daraja values and rotate any credential that may have appeared in local shell history.
- Apply proposed SQL only through the approved migration workflow; this task intentionally left the live project unchanged.
