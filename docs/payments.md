# Daraja and payment workflow

## Scope

Daraja integration supports approved M-Pesa payment requests and a manually
initiated finance/admin B2C disbursement workflow. The provider products and
business onboarding must be confirmed before production use. No automatic
approval or automatic disbursement is permitted.

## Repayment

The borrower opens the repayment tab and sees the amount due and payment options. The API creates a payment request using the loan's recorded balance. The account shows a pending result until the provider confirms the outcome. A confirmed repayment is allocated under the approved business policy and posted to the ledger and schedule.

## Disbursement

An approved and accepted offer may proceed to disbursement once the applicable business conditions are met. An authorized finance/admin user must initiate each disbursement manually through the admin system. Record the request and provider acknowledgment separately from the final result. Activate the loan and its schedule only after the callback confirms the exact manually initiated transfer. A timeout requires reconciliation before another transfer is considered. A callback must never create a new payout request.

## Withdrawal fee and processing

The requested experience opens the account status screen after submission. Where a separately paid fee is approved, the account shows the fee and payment action after the applicable offer acceptance and review conditions. The proposed 72-hour processing period begins after confirmed fee payment. Record the start and expected deadline and show the current status.

Real fee collection requires the team's approved fee treatment, refund policy and applicable lending review. A declined application or unsuccessful disbursement must have a defined resolution for any fee already paid. A timer reaching zero never guarantees approval.

## Outcomes

Record pending, confirmed, failed and uncertain outcomes. Match provider references to existing requests. Repeated results must not create another payment or ledger posting. Reconcile uncertain results with provider records and record the resolution. Never request a borrower M-Pesa PIN on the Hustler Loans website.

## Environments

Use the Daraja sandbox for development. Production products and business accounts require the appropriate Safaricom onboarding. The local configuration contains placeholders for provider settings and callback addresses. Provider callback addresses must be reachable by the provider.
