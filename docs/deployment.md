# Deployment and local setup

> Current status: application code is ready for controlled deployment. The
> linked Supabase production project has the lending, financial-integrity and
> Safaricom B2C attempt migrations applied. Safaricom STK/B2C callback smoke
> tests, public HTTPS callbacks, provider approval and the backend hosting
> target remain release gates.

## Local frontend

From the repository root, run `Set-Location frontend`, `npm ci`, and `npm run dev`. For a production build, run `npm run build`. Vite writes the output to `frontend/dist/`.

## Python

From the repository root, run `python -m venv backend/.venv`. Install the current project with `backend/.venv/Scripts/python.exe -m pip install -e ./backend`. Run the available pricing tests from `backend/` with `python -m unittest discover -s tests/unit -v`.

The API entry point is a FastAPI application. Copy `backend/.env.example` to `backend/.env` only if the local file does not already exist. The settings module reads that file.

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
| DARAJA_CALLBACK_IP_ALLOWLIST | Provider callback source IPs enforced at the edge/application boundary |
| DARAJA_B2C_ADMIN_ENABLED | Defaults to `false`; permits only an explicit authorized finance/admin action after staging approval |

The backend uses these settings for STK collection, STK status queries, and the manually initiated B2C disbursement workflow. A provider acknowledgment is never treated as settlement; callbacks remain authoritative. No automated approval or disbursement worker is permitted.

## Hosting plan

For Vercel, select `frontend` as the project root, use the Vite preset and set the output directory to `dist`. Verify the generated site before publishing.

A Python hosting deployment requires a working ASGI application and installed FastAPI server dependencies. These are still outstanding. Refer to the [Vercel Python runtime](https://vercel.com/docs/functions/runtimes/python) for current deployment requirements.

Supabase is the PostgreSQL host. The linked project `ufehwksvcqvuckegxstw`
has the financial-integrity migration `20261219000500` and the Safaricom B2C
provider-attempt migration `20261219000600` applied and verified. The earlier
hosted migrations use different timestamps/names from the local historical
copies and were not replayed. Keep `DARAJA_B2C_ADMIN_ENABLED=false` until the
callback smoke matrix, HTTPS callback routing, IP allowlist and provider
approval are complete. See [Supabase database documentation](https://supabase.com/docs/guides/database/overview).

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
