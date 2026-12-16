# Stitchify Backend

Flask backend API for Stitchify pattern and cross-stitch progress tracking.

## Setup

1. Clone the repository and move into the backend directory:

```powershell
git clone https://github.com/thurmaxius3-dev/stitchify.git
cd stitchify/backend
```

2. Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

4. Run the Flask development server:

```powershell
flask --app app run --debug
```

## Environment Variables

A template file named `.env.example` lives in the `backend` root directory. Copy it to a local `.env` file before running the server:

```powershell
Copy-Item .env.example .env
```

Update the values in `.env` as needed:

- `APP_ENV`: Sets the active configuration mode (`development`, `testing`, or `production`).
- `JWT_SECRET`: Secret key used for signing authentication tokens (replace `change-me` in production).
- `DATABASE_URL`: Database connection string used by SQLAlchemy (defaults to `sqlite:///dev.db` for local development).

## Migrations

Flask-Migrate is wired into the application extensions, but this project does not use database migrations yet. In development, the local SQLite database (`sqlite:///dev.db`) is created automatically inside `instance/` when the app runs.
