# DEFIANT — Healthcare Management Platform

*Healthcare intelligence. Connected care.*

A full-stack healthcare web application: **React** (Vite) frontend, **FastAPI** (Python) backend, **PostgreSQL** database.

> **Synthetic data only.** DEFIANT ships with generated demo data. Do not load real patient information. The app is designed with HIPAA-aligned safeguards in mind but is **not HIPAA compliant** or certified; that requires organizational, administrative and infrastructure controls beyond this codebase.

## Features

| Area | Highlights |
|---|---|
| Auth & users | Registration, JWT login/logout (server-side token revocation), account lockout, password policy, profile & password change, admin user/role management |
| Roles | `admin` (everything + user admin + audit log), `provider` (manage patients/records, reports), `user` (read-only access to patients/records/dashboard) |
| Dashboard | Metric cards, 6-month trend chart, recent activity, notifications (critical records notify clinicians) |
| Patients | CRUD, search by name/MRN, status/gender filters, pagination |
| Records | Categorized, prioritized records per patient; attachments (PDF/PNG/JPG/TXT, 5 MB, content-sniffed) |
| Reports | Analytics charts (category, priority, age, gender, volume) and CSV export (formula-injection safe) |
| Security | Fernet encryption at rest for address/history/record content, audit log of sensitive operations, security headers, strict validation, CORS allow-list |

## Project structure

```
defiant/
├── backend/            FastAPI app (api/, models/, schemas/, services/, security/), Alembic migrations, tests
├── frontend/           React app (components/, pages/, services/, hooks/, styles/), Vitest tests
├── database/           Database notes
├── tests/              End-to-end workflow test (runs against a live API)
├── docker-compose.yml  db + backend + frontend
└── .env.example
```

## Quick start (Docker)

```bash
cp .env.example .env
# edit .env: set POSTGRES_PASSWORD, SECRET_KEY, DATA_ENCRYPTION_KEY (see comments in the file)
docker compose up --build
```

Open <http://localhost:8080>. API docs (development only): <http://localhost:8000/docs>.
With `SEED_DEMO_DATA=true` these synthetic accounts exist (password taken from the `DEMO_PASSWORD` env var; random if unset):

| Email | Role |
|---|---|
| admin@example.com | admin |
| provider@example.com | provider |
| user@example.com | user |

Change or remove them for anything other than local demos.

## Local development

**Backend** (Python 3.12+; uses SQLite by default, PostgreSQL via `DATABASE_URL`):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env        # set DATABASE_URL, SECRET_KEY, ...
alembic upgrade head           # create / migrate the schema
SEED_DEMO_DATA=true uvicorn app.main:app --reload
```

**Frontend** (Node 20+):

```bash
cd frontend
npm install
npm run dev                    # http://localhost:5173, proxies /api to :8000
```

## Database & migrations

Schema is managed with Alembic (`backend/migrations`). In `production`, tables are **only** created through migrations.

```bash
cd backend
alembic upgrade head                                   # apply
alembic revision --autogenerate -m "describe change"   # after editing models
alembic downgrade -1                                   # roll back one step
```

In development the app also calls `create_all` on startup for convenience.

## Tests

```bash
# Backend unit + API integration + authn/authz (SQLite, isolated per test)
cd backend && pytest

# Frontend component + form validation tests
cd frontend && npm test

# End-to-end workflow against a running API with demo data
cd backend && SEED_DEMO_DATA=true uvicorn app.main:app &
pytest tests                    # from the repository root
```

CI (`.github/workflows/ci.yml`) runs all three suites.

## Configuration

All configuration comes from environment variables (see `.env.example`). Never commit `.env`.

| Variable | Purpose |
|---|---|
| `ENVIRONMENT` | `development` or `production` (production disables API docs/`create_all` and **requires** `SECRET_KEY` and `DATA_ENCRYPTION_KEY`) |
| `DATABASE_URL` | SQLAlchemy URL, e.g. `postgresql+psycopg://user:pass@host:5432/defiant` |
| `SECRET_KEY` | JWT signing key |
| `DATA_ENCRYPTION_KEY` | Fernet key for encrypting sensitive columns. **Losing it makes encrypted data unrecoverable.** |
| `CORS_ORIGINS` | Comma-separated allowed origins |
| `UPLOAD_DIR`, `ACCESS_TOKEN_MINUTES`, `SEED_DEMO_DATA` | Upload path, token lifetime, demo seeding |

## Production notes

- Terminate TLS in front of the stack (load balancer / reverse proxy) so all traffic is encrypted in transit; HSTS is sent in production.
- Use managed PostgreSQL with encryption at rest, backups, and restricted network access; store secrets in a secrets manager.
- Uploaded files live in `UPLOAD_DIR` unencrypted — use an encrypted volume or object storage.
- Login rate limiting is per account (lockout); add IP-based throttling at the proxy.
- The access token is kept in `sessionStorage`; consider httpOnly cookies with CSRF protection for stricter deployments.
- Review audit-log retention, BAAs, and access policies before handling any regulated data.

## API overview

Interactive docs at `/docs` in development. Main groups: `/api/auth/*`, `/api/users`, `/api/patients`, `/api/patients/{id}/records`, `/api/records/{id}`, `/api/attachments/{id}`, `/api/dashboard`, `/api/notifications`, `/api/reports/*`, `/api/audit-logs`.
