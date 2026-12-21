# Loan business rules

## Supplied package data

The project owner identified the frontend package amounts and fees as the team's data. Use these values as the initial pricing records. The current frontend applies a flat monthly interest rate of 1.6% and advertises terms of 3 to 12 months on the cards.

| Principal (KES) | Withdrawal fee (KES) | Flat monthly rate | Indicative instalment at 12 months (KES) |
| ---: | ---: | ---: | ---: |
| 1,000 | 199 | 1.6% | 99.33 |
| 3,000 | 299 | 1.6% | 298.00 |
| 5,000 | 399 | 1.6% | 496.67 |
| 10,000 | 599 | 1.6% | 993.33 |
| 20,000 | 999 | 1.6% | 1,986.67 |
| 30,000 | 1,499 | 1.6% | 2,980.00 |
| 50,000 | 1,600 | 1.6% | 4,966.67 |
| 100,000 | 4,999 | 1.6% | 9,933.33 |

Fees are fixed amounts for these packages. There is no single percentage that produces all eight fees. The instalments above exclude a separately paid fee.

## Calculation model

```text
interest = principal x 0.016 x months
total repayment = principal + interest
indicative instalment = total repayment / months
```

For a separately paid fee, total customer outlay is total repayment plus the fee. If a future approved policy deducts or finances the fee, the cash flows change. Store the treatment with the quote. Use decimal arithmetic and a documented rounding rule. Adjust the last instalment for rounding so the schedule sums to the repayment total.

Example for KES 20,000 over 12 months

| Item | KES |
| --- | ---: |
| Principal | 20,000.00 |
| Interest | 3,840.00 |
| Withdrawal fee | 999.00 |
| Principal plus interest | 23,840.00 |
| Indicative monthly instalment | 1,986.67 |
| Total outlay with separately paid fee | 24,839.00 |

The available amount engine accepts any whole-KSh amount from KES 1,000 to KES 2,000,000 over the currently supported 12-month term. It preserves the eight exact package fees above. An amount between published packages uses the next published package tier fee. An amount above KES 100,000 uses the highest published package fee rate, KES 4,999 / KES 100,000 = 4.999%, through the KES 2,000,000 limit. The engine records the pricing basis so the quote remains auditable. This is a quote rule only: it does not approve an application or initiate disbursement.

The old modal contains a separate 70% qualification and 15% check-fee calculation. It does not define the supplied package pricing. The public dashboard's sample transactions are fictional. The static APR shown in the frontend is not a verified APR calculation. Use the approved method and actual cash flows before publishing APR for a real offer.

## Fee and processing sequence

The requested experience is submission followed by the account status screen, with the displayed fee and next action. The team described a processing window of up to 72 hours after verified fee payment. An application submission, accepted offer, payment confirmation, decision and disbursement are separate events.

Before collecting a real fee, the business must confirm the fee treatment, timing, refund rules and applicable lending requirements. A declined application or failed disbursement needs a documented refund or adjustment outcome. The timer never guarantees approval.

## Human approval and disbursement boundary

There is no automatic approval in Hustler Loans. No timer, payment callback,
score, background job or provider response may approve an application or create
a loan without the recorded staff decision.

There is no automatic disbursement. An authorized finance/admin user must
explicitly initiate each disbursement from the admin system after the offer,
terms, recipient number and first repayment date have been reviewed. A
Safaricom B2C callback only confirms or rejects that manually initiated request;
it never initiates a new payout. Automatic disbursement workers, scheduled
payouts and callback-triggered payout retries are prohibited.

The only acceptable sequence is:

```text
Staff reviews application
  -> staff issues/approves offer
  -> borrower accepts the offer where required
  -> required fee is independently confirmed
  -> authorized finance user manually initiates disbursement
  -> Safaricom callback confirms the exact manual request
  -> system records the loan, schedule and ledger transaction once
```

The B2C admin action is disabled by default and may be enabled only after the
staging migration, sandbox smoke test, finance approval and production change
approval are complete.

## Decisions still needed

- Which products use each package and whether any terms differ by product.
- The approved treatment and refund policy for withdrawal fees.
- APR methodology, rounding and repayment allocation policy.
- Approval criteria, evidence of repayment ability, and the legal lending entity.
- Early settlement, overdue handling and any additional charges.
- The precise event that starts the 72-hour window and how delays are handled.

The human-only approval and disbursement policy above is an approved product
constraint and must not be replaced by an automated workflow.

Confirm these decisions before enabling the affected production workflows.
