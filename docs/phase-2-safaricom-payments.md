# Phase 2 — Safaricom payments

## Implemented

- Server-side Daraja OAuth token acquisition and STK Push request construction in `backend/app/daraja/client.py`.
- Kenyan MSISDN normalization, whole-KSh validation, server-owned shortcode/passkey/callback configuration, and bounded provider timeouts.
- `POST /api/v1/applications/{application_id}/payments/fee` for withdrawal-fee initiation.
- `POST /api/v1/loans/{loan_id}/payments/repayment` for repayment initiation.
- `GET /api/v1/payments/{payment_id}` for the owning borrower only.
- `POST /api/v1/daraja/callback/stk` for asynchronous result processing.
- `POST /api/v1/admin/payments/{payment_id}/status-query` for authorized staff investigation.
- `payment_records` is created as `pending` before provider I/O. The provider checkout ID is attached only after Daraja accepts the request.
- Callback processing stores only normalized identifiers and a SHA-256 payload digest in `payment_provider_events`; raw provider payloads and credentials are not stored.

## Provider truth model

Daraja accepting an STK request is not a completed payment. A payment becomes `confirmed` only when a callback is matched to the stored provider request ID, the amount matches the authoritative quote/loan record, and the provider receipt is present. The callback parser follows the documented `Body.stkCallback` / `CallbackMetadata.Item` shape. See the [Safaricom M-Pesa Express documentation](https://developer.safaricom.co.ke/apis/MpesaExpressSimulate) and [Daraja Getting Started guidance](https://developer.safaricom.co.ke/apis/GettingStarted).

Safaricom's STK callback has no application-level signature field in the observed contract. The endpoint therefore does not invent signature verification. Production deployment must enforce HTTPS at the edge and configure the documented Safaricom callback IP allowlist through `DARAJA_CALLBACK_IP_ALLOWLIST`; the application fails closed in production when that allowlist is absent. Provider callbacks are still treated as untrusted input and are matched against a locally initiated checkout.

## State transitions

- Fee confirmation: `FEE_PAYMENT_PENDING → FEE_CONFIRMED → PROCESSING` in the same database transaction as the confirmed payment record and fee ledger journal.
- Repayment confirmation: confirmed payment record, oldest-due interest-first allocation, balanced ledger journal, notification event, and loan closure when the authoritative schedule is fully paid.
- Failure/cancellation: payment becomes `failed`; application/loan state is not advanced.
- Duplicate callbacks: unique provider event key plus payment status makes replay a no-op.
- Unmatched callbacks and amount mismatches are recorded/rejected and never create a loan or mark an application paid.

## Configuration

Set these only in the server secret manager/environment: `DARAJA_ENVIRONMENT`, `DARAJA_CONSUMER_KEY`, `DARAJA_CONSUMER_SECRET`, `DARAJA_SHORTCODE`, `DARAJA_PASSKEY`, `DARAJA_STK_CALLBACK_URL`, and `DARAJA_CALLBACK_IP_ALLOWLIST`. Do not expose any of them to Vite or the browser.

## Deliberate non-claims

The repository has not called the live Daraja gateway from this implementation run because no provider credentials or production callback endpoint were supplied. The client is tested against a deterministic transport, and the callback lifecycle is tested against the isolated database fixture. A sandbox smoke test remains a deployment gate.
