# Deployment guide — phases 2 to 5

## 1. Pre-deploy

1. Confirm the checkout is `develop`, review `git diff --check`, and verify no environment files, service-role keys, provider secrets, or raw callback payloads are staged.
2. Run backend tests, frontend tests, and the production frontend build.
3. Validate environment names and URLs in staging; staging must use sandbox Daraja and synthetic data only.
4. Review the migration proposal and backup/restore evidence. Do not run it automatically.

## 2. Deploy application code

Deploy the backend and frontend artifact built from the same commit. The callback URL must route to `/api/v1/daraja/callback/stk`. The edge must terminate HTTPS and enforce the Safaricom callback source allowlist before forwarding to the API.

## 3. Smoke test

- Sign in as a provisioned staff user and verify that an unprovisioned Auth user is rejected.
- Submit an application with synthetic data, review it, issue/accept an offer, and verify the fee state.
- Run a sandbox STK request, confirm the browser stays pending until the callback, and verify the receipt/payment status in the admin payment view.
- Re-deliver the callback and confirm no second ledger journal or allocation is created.
- Run a rejected amount-mismatch callback and confirm the application does not advance.
- Exercise the finance-only manual disbursement/reconciliation endpoint with an idempotency-key retry.

## 4. Rollback

Roll back the application artifact to the previous known-good commit if health checks or payment smoke tests fail. Do not delete payment or ledger rows. Preserve callback/event hashes and reconcile provider receipts before retrying. If the optional database proposal was applied, use its reviewed rollback statements only under incident/change approval; otherwise no schema rollback is required for this code delivery.

## 5. Monitoring

Alert on callback rejection/amount mismatch spikes, unmatched provider events, payment status stuck pending beyond the provider window, failed staff authorization spikes, and post-deploy 5xx increases. Logs must contain correlation IDs and normalized references only—never tokens, PINs, secrets, full national IDs, or raw callback payloads.
