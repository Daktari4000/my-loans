# Hustler Loans

Hustler Loans is a Kenyan lending platform. The active customer interface is the existing React/Vite site in `frontend/`. The Python backend and Supabase integration are still under development.

## Run the frontend

Install Node.js and npm, then run from the repository root.

```powershell
Set-Location frontend
npm ci
npm run dev
```

Open the local address printed by Vite. To build the site, run `npm run build` from `frontend/`. The output is in `frontend/dist/`.

## Run the pricing tests

Install Python 3.11 or later, then run from the repository root.

```powershell
Set-Location backend
python -m unittest discover -s tests/unit -v
```

The pricing module calculates indicative quotes for the eight supplied packages and any whole-KSh amount from KSh 1,000 through KSh 2,000,000 over 12 months. Exact package fees remain fixed; intermediate amounts use the next package tier and larger amounts use the highest published package fee rate. The approved generalized policy is also stored in Supabase, and submitted applications record the policy and pricing basis used. The withdrawal fee remains separate, and the final instalment absorbs rounding differences. A quote is not an approval or a disbursement instruction.

## Project layout

| Location | Purpose |
| --- | --- |
| `frontend/` | Active React/Vite customer site |
| `backend/app/` | Python modules, mostly awaiting implementation |
| `backend/tests/` | Python unit tests |
| `supabase/` | Database work and seed resources |
| `docs/` | Architecture, rules, deployment and delivery records |
| `archive/next-frontend/` | Preserved earlier Next.js tree, inactive |

See [the refactoring report](docs/refactoring-report.md), [test results](docs/testing-report.md), [directory tree](docs/project-tree.md), and [deployment notes](docs/deployment.md).

The frontend currently includes preview-oriented application interactions while the backend exposes the lending workflow behind authenticated server context. Pricing, application persistence, manual staff review, offers, payment records and repayment/disbursement lifecycle modules are implemented in the backend; automatic approval and automatic disbursement are intentionally not part of the product.
