# Hustler Loans

Hustler Loans is a Kenyan lending platform with an existing React website and a planned Python API, Supabase database and M-Pesa integration.

## Current application

The active website runs from the repository root. Use `npm install` and `npm run dev` for local development, or `npm run build` for the current production build. The website includes loan cards, a calculator, a six-step application preview and a simulated activity feed. Applications and payments are not persisted yet.

## Project areas

| Directory | Purpose |
| --- | --- |
| `src/` and `public/` | Current working React/Vite frontend and assets |
| `frontend/` | Reserved Next.js migration of the current interface |
| `backend/` | Python API modules and local settings |
| `supabase/` | Planned SQL migrations and development seed data |
| `docs/` | Architecture, business rules and delivery documentation |
| `tests/` | Reserved test areas for future implementations |

The new frontend and most backend modules are placeholders. Staff and administrator routes are deferred. The root website remains the active application during development.

## Architecture documents

- [System architecture](docs/architecture.md)
- [Frontend architecture](docs/frontend-architecture.md)
- [Backend architecture](docs/backend-architecture.md)
- [Database design](docs/database.md)
- [API contract](docs/api.md)
- [Loan business rules](docs/business-rules.md)
- [Daraja and payment workflow](docs/payments.md)
- [Deployment and local setup](docs/deployment.md)
- [Delivery roadmap](docs/roadmap.md)
- [Architecture decisions](docs/decisions.md)

## Local Python settings

See [deployment and local setup](docs/deployment.md) for the virtual environment and local configuration files. Supabase and Daraja values must be supplied for the corresponding development services before those integrations can run.
