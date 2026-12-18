# Python backend

Reserved for the FastAPI application and lending services. No API is running from this folder yet.

## Local configuration

Copy `.env.example` to `.env` in this directory and fill in the values for your own Supabase project and Daraja sandbox when they are available. `app/config.py` loads this file. Process environment variables take precedence over file values.

From the repository root on Windows, install the Python project into a virtual environment with `python -m venv backend/.venv` and `backend/.venv/Scripts/python.exe -m pip install -e ./backend`.

The Supabase and Daraja fields are intentionally empty until the corresponding project and business accounts are configured. Daraja callback URLs need a publicly reachable address when the integration is implemented. The local file is excluded from Git.
