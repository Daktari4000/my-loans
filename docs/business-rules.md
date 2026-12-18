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

The calculator currently allows KES 500 to 100,000 in increments of KES 500, with a default of KES 20,000 over 12 months. It allows terms from 3 to 12 months. The eight packages do not define a fee for every slider value. Until the team supplies a rule for intermediate amounts, return an unavailable quote for those amounts. Do not extrapolate pricing for the larger products shown in the wizard.

The old modal contains a separate 70% qualification and 15% check-fee calculation. It does not define the supplied package pricing. The public dashboard's sample transactions are fictional. The static APR shown in the frontend is not a verified APR calculation. Use the approved method and actual cash flows before publishing APR for a real offer.

## Fee and processing sequence

The requested experience is submission followed by the account status screen, with the displayed fee and next action. The team described a processing window of up to 72 hours after verified fee payment. An application submission, accepted offer, payment confirmation, decision and disbursement are separate events.

Before collecting a real fee, the business must confirm the fee treatment, timing, refund rules and applicable lending requirements. A declined application or failed disbursement needs a documented refund or adjustment outcome. The timer never guarantees approval.

## Decisions still needed

- Pricing for intermediate amounts and products above KES 100,000.
- Which products use each package and whether any terms differ by product.
- The approved treatment and refund policy for withdrawal fees.
- APR methodology, rounding and repayment allocation policy.
- Approval criteria, evidence of repayment ability, and the legal lending entity.
- Early settlement, overdue handling and any additional charges.
- The precise event that starts the 72-hour window and how delays are handled.

Confirm these decisions before enabling the affected production workflows.
