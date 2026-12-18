# System architecture

## Current structure

The active React/Vite application lives in `frontend/`. The earlier Next.js tree is preserved in `archive/next-frontend/` and is inactive. The Python API and database integration remain planned work. See [the refactoring record](refactoring-report.md) for the implemented scope.


## Scope

The existing Hustler Loans website is the frontend we will use. Its visual design, content structure, calculator, six-step application and responsive layouts remain the starting point. The immediate work is connecting those features to persistent services. Staff and administrator routes are reserved for a later phase.

## Current and planned systems

The active website runs from the repository root with React and Vite. The `frontend/` Next.js files and most of `backend/` are placeholders. The Python settings loader exists. Supabase migrations, live API routes, account persistence and Daraja processing have not been implemented.

Next.js remains the previously selected migration target. Any migration must carry the current interface forward. The current website remains usable while that work is planned and completed.

## Target architecture

```text
Borrower browser
  -> Existing Hustler Loans web interface
  -> Python API on Vercel
       -> Pricing and application services
       -> Loan, repayment and ledger services
       -> Supabase PostgreSQL
       -> Daraja integration -> Safaricom M-Pesa
       -> Supabase Storage for approved files and statements

Daraja transaction results -> Python API -> payment records and ledger
Scheduled work -> bounded processing jobs -> database and notifications
```

The browser displays quotes and statuses returned by the API. PostgreSQL holds the durable records. Python owns the business calculations and state transitions. The website may preview values while a request is pending, but a persisted quote or application response is the source of the final result.

## Boundaries

Keep one Python application organized by business responsibility. Separate pricing, applications, loans, payments and ledger logic into modules. Add a separate processing service only if scheduled work cannot fit the chosen hosting limits.

Use Vercel for the web and Python deployment and Supabase for PostgreSQL and file storage. Validate the selected Vercel runtime and execution limits during deployment preparation. The local project does not currently connect to live services.

## Documentation

- [Frontend architecture](frontend-architecture.md)
- [Backend architecture](backend-architecture.md)
- [Database design](database.md)
- [API contract](api.md)
- [Business rules and package values](business-rules.md)
- [Daraja and payment workflow](payments.md)
- [Deployment and local setup](deployment.md)
- [Delivery roadmap](roadmap.md)
- [Architecture decisions](decisions.md)
