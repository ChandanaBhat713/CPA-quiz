CPA Quiz Application - Backend

Quick start (Windows):

1. Create a virtualenv and activate it:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Run the app:

```powershell
alembic upgrade head
python scripts/create_admin.py --username admin
uvicorn app.main:app --reload --port 8000
```

If no password is supplied, `create_admin.py` generates a strong one and prints it once. New accounts can be created from the frontend signup page and always start with the Student role. Sign in as an administrator and open Manage users to promote an account to Teacher.

3. Open http://localhost:8000/docs for the OpenAPI UI.

For local frontend development, run the frontend in a second terminal:

```powershell
cd ..\frontend
npm install
npm run dev
```

To run both servers together from the project root using Bash, first install backend dependencies in `backend/.venv` and frontend dependencies with `npm install` in `frontend`. The virtual environment must match the Bash environment (for example, use Git Bash with a Windows venv, or WSL with a Linux venv). Then run:

```bash
bash run.sh
```

The script activates the backend virtual environment, applies database migrations, and starts the backend and frontend. Press Ctrl+C to stop both servers.

The Vite development server proxies `/api` and `/health` to `http://127.0.0.1:8000` by default. Set `VITE_API_URL` in `frontend/.env` when the backend is hosted elsewhere. Set explicit `CORS_ORIGINS` and `APP_ENV=production` in production; wildcard CORS is rejected there.

The PDF import pipeline is heuristic-based. Valid imported questions are auto-approved, and importing the exact same PDF content twice is rejected using its SHA-256 source hash.

Learning data is scoped to the signed-in user. Teachers and administrators can review import history and invalid extracted questions from the Import PDF page. Password reset and email-verification tokens are returned only in development for local testing; connect an email provider before enabling those flows in production, where the API intentionally returns generic responses.
