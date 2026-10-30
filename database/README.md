# Database

DEFIANT targets PostgreSQL 16 (SQLite is supported for local development and tests).

- Schema lives in SQLAlchemy models: `backend/app/models/models.py`
- Versioned migrations: `backend/migrations/versions/` (Alembic)
- Sensitive columns (`patients.address`, `patients.medical_history`, `medical_records.content`) are Fernet-encrypted at the application layer and stored as text.

Apply migrations with `cd backend && alembic upgrade head`. The Docker image does this automatically on start.
