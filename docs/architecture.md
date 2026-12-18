# Architecture

The existing React/Vite site remains at the repository root during migration.

The planned `frontend/` application will contain the public website, borrower portal and staff dashboard. The Python API in `backend/` will own application, pricing, loan and payment workflows. Supabase PostgreSQL will hold persistent records, with Supabase Storage for files when needed. Daraja will provide the approved M-Pesa payment integrations. Vercel is the planned web and API host.

The frontend and backend folders are not connected yet. Their files reserve the locations for the migration.
