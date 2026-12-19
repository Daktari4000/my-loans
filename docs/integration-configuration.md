# Integration configuration and deployment gates

## Server-only configuration

Required/optional server variables:

- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_ISSUER`, `SUPABASE_JWT_AUDIENCE`, `DATABASE_URL`.
- `DARAJA_ENVIRONMENT=sandbox` for testing or `production` only after go-live approval.
- `DARAJA_CONSUMER_KEY`, `DARAJA_CONSUMER_SECRET`, `DARAJA_SHORTCODE`, `DARAJA_PASSKEY`.
- `DARAJA_STK_CALLBACK_URL` must be a stable HTTPS URL in production.
- `DARAJA_B2C_RESULT_URL` must point to the public B2C result callback.
- `DARAJA_B2C_TIMEOUT_URL` must point to the public B2C timeout callback.
- `DARAJA_INITIATOR_NAME` and `DARAJA_SECURITY_CREDENTIAL` are required only for the server-side B2C payout request.
- `DARAJA_B2C_ADMIN_ENABLED=false` is the safe default. If enabled, it permits only an explicit authorized finance/admin request; it does not enable an automated disbursement worker.
- `DARAJA_CALLBACK_IP_ALLOWLIST` must contain the provider IPs enforced at the application/edge boundary. Do not trust a client-supplied forwarded header.
- `DARAJA_BASE_URL` is optional and should normally be omitted so the environment chooses the official host.

Never put the consumer secret, passkey, security credential, service-role key, or database URL in Vite variables, frontend source, logs, support tickets, or the ZIP package.

## Safaricom go-live checklist

- Create/approve the Daraja product and use the correct sandbox/production credentials.
- Confirm the public HTTPS callback is reachable from the provider and that the edge allowlist is active.
- Test accepted STK request, customer cancellation, timeout, insufficient funds, duplicate callback, unmatched callback, and amount mismatch.
- Confirm provider receipts in the M-Pesa business portal against internal payment records.
- `supabase/migrations/20261219000600_safaricom_b2c_disbursement.sql` is applied to the linked Supabase project. Keep the manual B2C admin action disabled until the callback smoke matrix, HTTPS routing, IP allowlist and provider approval are complete.
- Test B2C accepted request, provider failure, timeout, duplicate callback, unmatched callback, transaction replay and amount mismatch.
- Confirm that a B2C provider acknowledgment leaves the application in `DISBURSEMENT_PENDING`; only a verified result creates the loan and ledger journal.
- Do not enable automatic borrower activation or disbursement workflows. Obtain finance approval before enabling the manual B2C admin action.

## Supabase and GitHub checklist

- Keep `develop` as the integration branch used for this delivery; do not push directly to `main`.
- Configure GitHub branch protection and required CI checks before merge.
- Use a secret manager for Supabase/Daraja values and rotate any credential that may have appeared in local shell history.
- Apply proposed SQL only through the approved migration workflow. The linked project was reconciled before applying only the genuinely pending `20261219000500` and `20261219000600` migrations; duplicate historical SQL was not replayed.
