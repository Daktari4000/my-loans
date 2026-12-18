# Local API connection

## Start the API

From the repository root, run `python -m venv backend/.venv` if the environment does not exist. Install with `backend/.venv/Scripts/python.exe -m pip install -e ./backend`.

Then run

```powershell
Set-Location backend
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

## Start the frontend

In a second terminal, from the repository root, run

```powershell
Set-Location frontend
npm ci
npm run dev
```

The development server forwards `/api` requests to `http://127.0.0.1:8000`. Set the `API_PROXY_TARGET` process environment variable before starting Vite to use another local API address. The browser API client defaults to `/api/v1`. Set `VITE_API_BASE_URL` when building for a deployment with a different API base.

## Available routes

| Method and path | Status |
| --- | --- |
| GET /health | Available |
| GET /api/v1/pricing/packages | Available |
| GET /api/v1/pricing/quote?amount=20000 | Available for the eight supplied packages and 12 months |
| Application, account, loan, repayment and payment routes | Not implemented |

The calculator and application review request quotes from the API. Application submission remains unavailable and retains the entered values on the page. The quote assumes the withdrawal fee is paid separately and uses indicative terms.

No database migrations were created or run for this connection. Pricing currently comes from the Python package table. A deployment needs a separately hosted API and a configured browser API base or same-origin routing.
