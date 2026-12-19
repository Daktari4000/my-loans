# Deployment and local setup

> Current status: deployment foundation only. The full borrower application,
> tracking, loan, repayment and trusted payment-confirmation workflows remain
> incomplete. The Supabase migration in `supabase/migrations/` must be reconciled
> against the target project and tested before application.

## Local frontend

From the repository root, run `Set-Location frontend`, `npm ci`, and `npm run dev`. For a production build, run `npm run build`. Vite writes the output to `frontend/dist/`.

## Python

From the repository root, run `python -m venv backend/.venv`. Install the current project with `backend/.venv/Scripts/python.exe -m pip install -e ./backend`. Run the available pricing tests from `backend/` with `python -m unittest discover -s tests/unit -v`.

The API entry point is currently a placeholder and cannot serve HTTP requests. Copy `backend/.env.example` to `backend/.env` only if the local file does not already exist. The settings module reads that file.

## Environment values

| Variable | Source |
| --- | --- |
| DATABASE_URL | Supabase project Connect dialog, PostgreSQL connection string |
| SUPABASE_URL | Supabase project settings, project URL |
| SUPABASE_PUBLISHABLE_KEY | Supabase project API keys |
| SUPABASE_SECRET_KEY | Supabase project API keys, backend only |
| SUPABASE_SERVICE_ROLE_KEY | Supabase service-role key, backend only; never expose it |
| SUPABASE_JWT_ISSUER | Supabase project's JWT issuer, for example `https://<project-ref>.supabase.co/auth/v1` |
| SUPABASE_JWT_AUDIENCE | Usually `authenticated` |
| ID_LAST4_HMAC_KEY | Random 32-byte-or-more server secret used for the supplementary last-four check |
| CORS_ORIGINS | Exact comma-separated frontend origins |
| DARAJA_ENVIRONMENT | Sandbox or production environment selection |
| DARAJA_CONSUMER_KEY / DARAJA_CONSUMER_SECRET | Daraja developer application |
| DARAJA_SHORTCODE / DARAJA_PASSKEY | Safaricom business integration details |
| DARAJA_INITIATOR_NAME / DARAJA_SECURITY_CREDENTIAL | Business integration configuration |
| DARAJA_STK_CALLBACK_URL / DARAJA_B2C_RESULT_URL / DARAJA_B2C_TIMEOUT_URL | Public addresses of the deployed callback handlers |

These settings describe intended integrations. The application does not currently use them to process payments.

## Hosting plan

For Vercel, select `frontend` as the project root, use the Vite preset and set the output directory to `dist`. Verify the generated site before publishing.

A Python hosting deployment requires a working ASGI application and installed FastAPI server dependencies. These are still outstanding. Refer to the [Vercel Python runtime](https://vercel.com/docs/functions/runtimes/python) for current deployment requirements.

Supabase is the planned PostgreSQL host. Database migrations have not been implemented or applied by this refactor. Use a development project for migration work and review the schema before applying changes to production. See [Supabase database documentation](https://supabase.com/docs/guides/database/overview).

## Git Bash commands

```bash
cd frontend
npm ci
npm run build

cd ../backend
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -e ".[dev]"
pytest
uvicorn app.main:app --reload
```

Copy `backend/.env.example` and `frontend/.env.example` to local untracked env
files and fill only deployment-authorized values. Do not commit secrets.
