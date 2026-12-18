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

The pricing module calculates indicative quotes for the eight supplied packages over 12 months. It keeps the withdrawal fee separate and assumes it is paid separately. The final instalment absorbs rounding differences. Business approval of fee treatment and loan agreements is still required.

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

The frontend currently includes preview-only application interactions. The API entry point is a placeholder. Registration, persistent applications, payments, loan disbursement and repayments are unavailable. Staff and admin routes are deferred.
