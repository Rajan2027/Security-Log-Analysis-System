# Security Log Analysis System

A learning-grade and small-scale security log analysis and investigation workspace.
**Status: milestone M4 (event search). You can sign in, upload a Linux `auth.log`, watch it being parsed, and search the events; detection and alerts do not exist yet.**
It is not a production SIEM. See `docs/` for the full planning documentation
(requirements, architecture, security, roadmap) and `docs/07_DEVELOPMENT/CHANGELOG.md`
for what has actually been verified.

## Layout
- `backend/`: Django 5.2 LTS + Django REST framework (JSON API only)
- `frontend/`: React + TypeScript + Vite single-page app
- `docs/`: project documentation
- `sample-logs/`: synthetic logs for demonstrations (see its README)
- `docker-compose.yml`: integration environment (db, app, web)

## Backend (development)
```bash
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
ruff check . && ruff format --check .
pytest -q                      # SQLite unless SLA_DB_HOST is set; set it to run the PostgreSQL-only tests too
```
Running the development server needs PostgreSQL:
```bash
cp ../.env.example ../.env     # then fill in SLA_SECRET_KEY and SLA_DB_PASSWORD
docker compose -f ../docker-compose.yml -f ../docker-compose.dev.yml up -d db
export $(grep -v '^#' ../.env | xargs) && python manage.py migrate && python manage.py runserver
```

## Frontend (development)
```bash
cd frontend
npm ci
npm run lint && npm run typecheck && npm run format:check && npm test && npm run build
npm run dev                    # proxies /api to http://localhost:8000
```

## Integration environment (Docker)
```bash
cp .env.example .env           # fill in SLA_SECRET_KEY, SLA_DB_PASSWORD, SLA_DB_RUNTIME_PASSWORD
docker compose config          # validates the file
docker compose up --build      # then open http://localhost:8080
```
- If port 8080 is already in use on your machine, set `SLA_WEB_PORT=8081` in `.env` **and** change
  `SLA_CSRF_TRUSTED_ORIGINS` to `http://localhost:8081`, then restart.
- In Windows PowerShell, write real values in commands (do not type `<placeholder>` brackets: `<` is a reserved operator).
- Inspect the database. The SQL is piped in, so Windows PowerShell cannot mangle quotes, and the user and
  database names are read inside the container (they come from your `.env`):
```powershell
"select version();" | docker compose exec -T db sh -c 'psql -U $POSTGRES_USER -d $POSTGRES_DB -tA -F ,'
"select rolname, rolsuper from pg_roles where oid >= 16384;" | docker compose exec -T db sh -c 'psql -U $POSTGRES_USER -d $POSTGRES_DB -tA -F ,'
"select usename, count(*) from pg_stat_activity where datname = current_database() group by 1;" | docker compose exec -T db sh -c 'psql -U $POSTGRES_USER -d $POSTGRES_DB -tA -F ,'
```
- Run the PostgreSQL-only backend tests against the Docker database (uses a separate `test_` database, never your data).
  Port 55432 avoids a PostgreSQL already installed on your PC:
```powershell
$env:SLA_DB_DEV_PORT = "55432"
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d db
cd backend
.\.venv\Scripts\Activate.ps1
Get-Content ..\.env | ForEach-Object { if ($_ -match '^(SLA_DB_USER|SLA_DB_PASSWORD|SLA_DB_NAME)=(.*)$') { Set-Item -Path "Env:$($Matches[1])" -Value $Matches[2] } }
$env:SLA_DB_HOST = "localhost"; $env:SLA_DB_PORT = "55432"
pytest -q
cd ..; Remove-Item Env:SLA_DB_DEV_PORT; docker compose up -d     # restore the normal (unpublished) database
```

## Using it
1. Sign in, then choose **Upload log**.
2. Pick a file (try `sample-logs/bruteforce.log`), name the source (for example `web01`), keep the time zone `UTC` and the year `2026` for the samples.
3. The status page updates until the background worker finishes. A file that stays **Queued** means the worker is not running: check `docker compose ps` and `docker compose logs worker`.
4. Lines that could not be parsed are listed under **View the failed lines**.

## Searching events
Open **Events**. Filters: time range (UTC), severity, source IP or network (for example `203.0.113.0/24`),
username, host, event type, log source and a keyword in the message (3+ characters, not case-sensitive).
Click a column heading to sort; click a time to open the event with its raw log line and links to related
events. The address bar holds the whole search, so you can bookmark or share it. A search pages through the
first 10,000 results; narrow the filters to go deeper. Slow searches are cancelled after 30 seconds.

## First administrator
```bash
docker compose exec app python manage.py create_first_admin --username <name> --email <email>
```
The command prompts for the password (it refuses weak passwords) and refuses to run if an Admin already exists.

## Database roles
Migrations and one-off commands use the owner role (`SLA_DB_USER`). The running web process uses a
separate least-privilege role (`SLA_DB_RUNTIME_USER`): it cannot change the schema, rewrite
migration history, or modify/delete audit records. `python manage.py apply_db_grants` creates and
refreshes it (the Compose start-up does this automatically).

## Security notes
- Secrets only via environment variables; `.env` is git-ignored.
- Production settings refuse to start without a strong `SLA_SECRET_KEY` and `SLA_ALLOWED_HOSTS`.
- Use only logs you are authorised to analyse. Do not commit real logs.
