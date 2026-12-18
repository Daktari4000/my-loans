# Deployment and local setup

## Current website

From the repository root, run `npm install` followed by `npm run dev` for the active React/Vite site. Run `npm run build` to produce its current build. The root `package.json` and `vite.config.js` describe this application.

The files in `frontend/` are placeholders for the planned Next.js migration. The new Python API is also incomplete. Neither can replace the current deployment yet.

## Python environment

On Windows, create the local environment with `python -m venv backend/.venv`. Install the Python project with `backend/.venv/Scripts/python.exe -m pip install -e ./backend`.

Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env.local` if the local files do not already exist. The Python settings loader reads the backend file. Process environment variables take precedence. The frontend example points to `http://127.0.0.1:8000/api/v1` for the planned local API.

Supabase and Daraja values are blank until the corresponding project and business accounts are configured. Local environment files are excluded from Git. No Python API is currently started by the existing entry point.

## Planned hosting

Use Vercel for the web application and Python API, and Supabase for PostgreSQL and file storage. The Vercel Python runtime has execution limits and its documentation describes it as beta. Confirm current runtime support and plan limits before deployment. Use bounded scheduled jobs for work that cannot finish in a request.

Create separate development, staging and production environments. Apply reviewed database migrations in order. Use fictional data for development and the Daraja sandbox for integration work. Prepare the required provider onboarding and callback addresses before enabling production payments.

Configure the frontend and backend deployment projects once their entry points are functional. Confirm which repository directory each deployment uses so the existing site remains available during migration. Document recovery procedures for both database records and stored files, and verify restoration before launch.

## References

- [Vercel Python runtime](https://vercel.com/docs/functions/runtimes/python)
- [Vercel Next.js deployment](https://vercel.com/docs/frameworks/full-stack/nextjs)
- [Supabase database documentation](https://supabase.com/docs/guides/database/overview)
- [Supabase Cron](https://supabase.com/docs/guides/cron)
