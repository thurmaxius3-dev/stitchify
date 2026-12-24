## Run with Docker Compose + Postgres
...paste your markdown here...
## Run with Docker Compose + Postgres

Run the Flask/Gunicorn backend alongside a PostgreSQL 16 database using Docker Compose.

### 1. Clone and enter the backend directory
```bash
git clone <your-repo-url>
cd stitchify/backend
```

### 2. Configure environment variables
Copy the example environment file and fill in real values:
- **PowerShell:** `Copy-Item .env.example .env`
- **macOS/Linux/Git Bash:** `cp .env.example .env`

Set values for:
- `JWT_SECRET`
- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`

> **Note:** Never commit `.env` to Git (it is ignored by `.gitignore`). Compose automatically overrides `DATABASE_URL` inside the `web` container to connect to the `db` service.

### 3. Build and start the services
```bash
docker compose up --build -d
```
Wait a few seconds for `db` (Postgres) to report healthy and `web` (Gunicorn) to start listening on port `8000`.

### 4. Run database migrations
Once both containers are running, apply the Alembic migrations inside the `web` container:
```bash
docker compose exec web flask db upgrade
```

### 5. Verify the API
Check the health endpoint:
- **PowerShell:** `curl.exe -i http://localhost:8000/health`
- **macOS/Linux:** `curl -i http://localhost:8000/health`

Expected response: `200 OK` with `{"status": "ok"}`.

You can also test auth and persistence by registering and logging in a user via `POST /auth/register` and `POST /auth/login`.

### 6. Stopping the stack
- Stop containers and **keep** database data (named volume `postgres_data` is preserved):
  ```bash
  docker compose down
  ```
- Stop containers and **wipe** all database data:
  ```bash
  docker compose down -v
  ```
