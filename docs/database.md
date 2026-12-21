# Database design

## Platform and conventions

Use Supabase PostgreSQL as the only database. Keep ordered SQL migrations in `supabase/migrations/` and fictional development records in `supabase/seed.sql`. No application tables have been migrated yet.

Use UUID identifiers for business records, timestamp with time zone for events, and dates for repayment due dates. Store monetary amounts as integer KES minor units, where 100 minor units equal KES 1.00. Use decimal arithmetic for rates and rounding in Python. Store the monthly rate in basis points, where 160 basis points equal 1.6%.

Record references and unique business identifiers for submitted applications, provider transactions and posted financial events. Store the pricing version and agreed terms used for each offer so later pricing changes do not change existing agreements.

## Planned tables

| Table | Main fields and purpose |
| --- | --- |
| `accounts` | Account reference, status and timestamps |
| `borrower_profiles` | Account reference, name, national ID reference, M-Pesa number, optional email and county |
| `loan_products` | Code, name, description, amount and term bounds, availability |
| `pricing_rules` | Product, version, exact package principal, monthly rate, fee and fee treatment |
| `pricing_amount_policies` | Versioned amount range, generalized fee rule, rate, term and fee treatment for quote calculations |
| `applications` | Account, product, requested amount and term, purpose, description, status and submission time |
| `application_business_details` | Application, hustle type, county, business age, income band and registration details |
| `application_events` | Application, previous and new status, event time and reason |
| `loan_quotes` | Pricing version, principal, interest, fee, treatment, disbursement amount, repayment total and expiry |
| `loan_offers` | Application, quote, offer status and acceptance or decline time |
| `loan_agreements` | Offer, agreement version, accepted terms and acceptance time |
| `loans` | Agreement, account, principal, status, disbursement time and maturity date |
| `repayment_schedules` | Loan, instalment number, due date, principal and interest due, paid amount and status |
| `payment_requests` | Account, loan or application, purpose, amount, provider reference and status |
| `payments` | Request, provider transaction reference, confirmed amount, type and receipt time |
| `disbursements` | Loan, amount, provider reference, request time and final result |
| `payment_events` | Provider result reference, event type, receipt time and processing outcome |
| `ledger_transactions` | Business reference, loan, transaction type, posting time and linked adjustment |
| `ledger_entries` | Transaction, ledger account, debit or credit amount and currency |
| `notifications` | Account, channel, message type, schedule and delivery status |
| `support_tickets` | Account, category, subject, description, status and timestamps |
| `processing_jobs` | Job type, related record, next run, attempt count and completion status |
| `request_records` | Operation reference, request reference, resulting resource and outcome |

The table list is a design plan. Final migrations should define exact types, relationships, constraints and indexes alongside the corresponding services. Staff activity records belong to the later administration phase.

## Relationships and financial records

An account may have multiple applications and loans. An application may have multiple quotes and status events. An accepted offer points to the exact quote and agreement shown to the borrower. A loan has a repayment schedule, disbursement records and payments.

Post related financial changes together in a database transaction. Each ledger transaction must balance. Corrections create linked adjustments. Repeated provider results must resolve to the existing financial event. Account balances and reporting totals must agree with the posted ledger.

Index application status and submission time, account and loan references, due dates, pending jobs and provider transaction references. Make unique references enforce the business rule that one provider transaction is posted once.

## Seed data

Seed the eight exact packages and the approved available amount policy in [business rules](business-rules.md). Keep product mapping and any future fee policy changes versioned. Do not use real borrower records in development seeds.
