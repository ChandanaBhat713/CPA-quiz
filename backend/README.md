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
uvicorn app.main:app --reload --port 8000
```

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

The PDF import pipeline is heuristic-based. Imported questions remain pending until an administrator reviews and approves them.
