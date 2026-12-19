# Backend architecture

## Responsibilities

Use Python with FastAPI for the application API. Keep one modular application with separate services for pricing, applications, accounts, loans, repayments, payments and the ledger. Supabase PostgreSQL stores persistent records. Daraja handles the approved M-Pesa products. Vercel is the planned host for the API.

The existing `backend/app/config.py` loads local settings through Pydantic Settings. Most other Python files are placeholders. No working FastAPI server, database connection, payment integration or account service exists yet.

## Module layout

| Module | Responsibility |
| --- | --- |
| `accounts` | Account registration, sign-in, recovery and account state |
| `borrowers` | Borrower profile and contact details |
| `pricing` | Versioned package lookup, quotes and repayment calculations |
| `applications` | Drafts, submission, state changes and application history |
| `loans` | Accepted terms, loan records, balances and lifecycle |
| `repayments` | Instalments, payment allocation and remaining amounts |
| `payments` | Payment requests, results, reconciliation and refunds |
| `daraja` | Provider communication and transaction result handling |
| `ledger` | Balanced financial postings and adjustments |
| `notifications` | Scheduled messages and delivery status |
| `database` | PostgreSQL connection and data access |
| `staff` | Reserved for a later administration phase |

Routes accept and return documented data models. Services perform business calculations and state changes. Data access is kept separate so the same rules are used by the calculator, application and payment flows.

## Application lifecycle

1. The borrower selects a product, amount and term and requests a quote.
2. The API returns the applicable pricing version and full cost breakdown.
3. The borrower completes the six application steps and submits.
4. The API saves the application and returns its reference and status.
5. The borrower opens the saved application in the account portal.
6. An offer can be accepted when the applicable review and business conditions have been met.
7. If the approved fee workflow requires a separate payment, the account shows the fee and payment status.
8. After confirmed payment, the planned processing window begins. The account shows progress and the expected deadline.
9. Staff records the final decision. An authorized finance user manually initiates any approved disbursement through the admin system. An active loan has a repayment schedule and financial history.

Submission, offer acceptance, payment confirmation and disbursement are distinct events. A submitted application is not an approved loan. Record the time and reason for each state change. The 72-hour window must never automatically approve a loan when it expires.

No automatic approval or automatic disbursement is allowed. Background jobs may
send reminders or reconcile an uncertain provider result, but they may not
approve applications, initiate payouts or create loans.

## Financial consistency

Use one pricing service for quotes, offers and schedules. Store the pricing version and the exact terms accepted by the borrower. Use integer minor units for money and decimal arithmetic for rates and intermediate calculations. See [business rules](business-rules.md).

Record related financial changes in one database transaction. Use stable request and provider references so a repeated submission or result does not create a second application, payment or ledger posting. Record corrections as linked adjustments. Reconcile uncertain payment outcomes before starting another transfer.

## Scheduled work

Use durable job records for reminders, reconciliation, statement generation and deadline monitoring. Schedule bounded work through the selected hosting services. A job may be invoked more than once, so completion and result records must prevent duplicate business effects. Review execution limits before choosing the deployment pattern.

The current project has no running job processor. Staff review tools and reporting are deferred until the borrower and financial workflows are ready.
