# Delivery roadmap

## 1. Preserve and connect the frontend

Keep the current website available. Identify the data used by the loan cards, calculator and application wizard. Connect each feature to the API as its corresponding service becomes available. Complete the Next.js migration only with the existing interface carried forward.

## 2. Database and pricing

Create Supabase migrations and development seed data for the eight supplied packages. Implement the Python quote engine and verify the calculation and rounding for each amount and term. Resolve pricing for intermediate amounts and other products.

## 3. Borrower accounts and applications

Implement the account lifecycle and the six-step application submission. Save applications and status history. Make the account status page retrieve the saved record across devices. Resolve the account and identity review process before processing real applications.

## 4. Offers, loans and repayments

Record reviewed offers and acceptance, produce repayment schedules and maintain financial records. Connect the borrower overview, loans, repayments, transactions and statements to the API.

## 5. Daraja and notifications

Integrate the approved sandbox payment products. Track final results, reconcile uncertain outcomes and exercise duplicate results. Add scheduled reminders and application updates. Confirm fee timing and refund rules before enabling real collection. Application approval and disbursement remain human-controlled admin actions; no automated approval or payout worker may be added.

## 6. Deployment and launch

Complete staging and production deployment, operational monitoring, recovery checks and end-to-end borrower journeys. Confirm the lending entity, pricing disclosures and applicable business approvals before accepting real applications.

## Later administration phase

Build staff review, offer preparation, reporting, reconciliation and complaint management routes and screens in a later phase. Staff review and finance-controlled manual disbursement are the required control plane. Until then, document how the business will carry out decisions and operational review. Production lending depends on an approved review process being available.
