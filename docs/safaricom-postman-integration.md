# Safaricom Postman collection integration

The attached `Safaricom APIs.postman_collection.json` was used as an API
reference. Its descriptions and sample values do not override the Hustler
Loans application requirements, and no credentials or sample secrets from the
collection are stored in this repository.

## Lending endpoints mapped

| Collection capability | Hustler Loans implementation |
| --- | --- |
| OAuth client credentials | `DarajaClient.access_token()` |
| Lipa na M-Pesa Online STK Push | Existing `POST /api/v1/applications/{id}/payments/fee` and `POST /api/v1/loans/{id}/payments/repayment` flows |
| STK Push status query | Existing finance-only `POST /api/v1/admin/payments/{payment_id}/status-query` |
| B2C payment request | New finance-only `POST /api/v1/admin/disbursements/{application_id}/request` |
| B2C result callback | New public `POST /api/v1/daraja/callback/b2c` |
| B2C timeout callback | New public `POST /api/v1/daraja/callback/b2c-timeout` |

The B2C path is manually initiated by an authorized finance/admin user; there
is no automatic approval, scheduled payout or callback-triggered payout retry.
It does not create a loan when Safaricom merely accepts the request.
It creates a provider attempt, waits for the callback, verifies both provider
conversation identifiers and the exact approved amount, rejects transaction
reference reuse, then creates the loan, repayment schedule, disbursement record
and balanced ledger journal exactly once.

## Collection endpoints intentionally excluded

The following collection groups are not imported because they do not belong to
the current lending workflow:

- IoT messaging and SIM operations.
- IMSI, Age on Network and SIM lifecycle lookups.
- B2B payment requests.
- C2B simulation and C2B URL registration.
- Account balance, pull transactions and unrelated validation products.
- B2C Hakikisha.

They can be added later as separate reviewed business capabilities, but adding
them now would expand permissions and sensitive data handling without a defined
Hustler Loans use case.

## Required deployment configuration

The backend reads these values from server-only environment configuration:

- `DARAJA_CONSUMER_KEY`
- `DARAJA_CONSUMER_SECRET`
- `DARAJA_SHORTCODE`
- `DARAJA_PASSKEY`
- `DARAJA_INITIATOR_NAME`
- `DARAJA_SECURITY_CREDENTIAL`
- `DARAJA_STK_CALLBACK_URL`
- `DARAJA_B2C_RESULT_URL`
- `DARAJA_B2C_TIMEOUT_URL`
- `DARAJA_CALLBACK_IP_ALLOWLIST`

Never expose the consumer secret, passkey, security credential or service-role
key through Vite variables or frontend code.

## Database gate

The B2C attempt and callback tables are defined in
`supabase/migrations/20261219000600_safaricom_b2c_disbursement.sql`. The
migration was applied and verified on the linked Supabase project. B2C payout
requests remain disabled until the callback smoke matrix, HTTPS routing,
provider IP allowlist and deployment configuration are complete.

## Verification status

- Backend tests: passed.
- Frontend tests: passed.
- Frontend production build: passed.
- Sandbox OAuth handshake: passed without exposing the returned token.
- Manual B2C payout request: not sent because B2C-specific credentials and callback
  URLs are not currently complete in the local server configuration.
