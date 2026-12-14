# Inclusion Analytics Platform — Backend

Async RESTful API service built with **FastAPI 0.111**, **SQLAlchemy 2.x**, **PostgreSQL 15**, and **Redis 7**.

---

## Architecture Overview

- **Multi-Tenant Partitioning**: Strict isolation via `tenant_id` foreign keys on all domain tables.
- **Role-Based Access Control (RBAC)**: Gated dependencies (`require_admin`, `require_role`, `require_permission`).
- **Statistical Disclosure Control**: Automatic privacy suppression for metric groups with headcount < 5, with complementary suppression to prevent subtraction derivation.
- **Dataset Ingestion Pipeline**: Validates CSV and Excel (.xlsx) files with comprehensive row-level error reporting before committing to the database.
- **Audit Logging**: Immutable audit trail for all authentication and dataset operations.
- **Rate Limiting**: IP-based rate limiting via SlowAPI on sensitive endpoints.

---

## Environment Variables Reference

Copy `.env.example` to `.env` in the `backend/` directory:

```bash
cp .env.example .env
```

| Variable | Default / Example | Description |
|---|---|---|
| `POSTGRES_DB` | `inclusion_db` | PostgreSQL database name |
| `POSTGRES_USER` | `inclusion_user` | PostgreSQL username |
| `POSTGRES_PASSWORD` | `changeme_before_running` | PostgreSQL password |
| `DATABASE_URL` | `postgresql+asyncpg://...` | Full async database connection DSN |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis caching and session URL |
| `ENVIRONMENT` | `development` | Deployment environment (`development` / `production`) |
| `DEBUG` | `true` | Enables FastAPI debug logs and SQLAlchemy echo |
| `SECRET_KEY` | `CHANGE_ME_...` | HMAC-SHA256 signing secret for JWT access tokens |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `15` | Access token lifespan in minutes |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifespan in days |
| `ALLOWED_ORIGINS` | `http://localhost:3000` | Comma-separated list of CORS allowed origins |
| `PRIVACY_SUPPRESSION_THRESHOLD` | `5` | Headcount threshold for privacy suppression |
| `FIRST_ADMIN_EMAIL` | `admin@example.com` | Initial super-admin email |
| `FIRST_ADMIN_PASSWORD` | `changeme_admin_password` | Initial super-admin password |

---

## Quick Start with Docker (Recommended)

### 1. Start Containers
```bash
# From repository root:
docker-compose up --build -d
```

### 2. Apply Database Migrations
```bash
docker-compose exec backend alembic upgrade head
```

### 3. Seed Demo Data
```bash
docker-compose exec backend python scripts/seed.py
```

### 4. Verify Health Check
```bash
curl http://localhost:8000/health
```

---

## Seed Demo Credentials

The seed script provisions two tenants to demonstrate multi-tenant isolation:

### 1. Demo University (Primary Tenant)
- **Institution Name**: Demo University
- **Domain**: `demo.com`
- **Admin**: `admin@demo.com` / `DemoAdmin123!` (Full upload, manage, and view access)
- **Viewer**: `viewer@demo.com` / `DemoViewer123!` (Read-only analytics access)
- **Data**: ~1,500 synthetic employees across 6 departments with realistic demographic distributions, seeded pay/promotion disparities, and suppression samples (< 5 count).

### 2. Other Institute (Tenant Isolation Verification)
- **Institution Name**: Other Institute
- **Domain**: `other.edu`
- **Admin**: `admin@other.edu` / `OtherAdmin123!`

---

## Local Development (Without Docker)

### Requirements
- Python 3.11+
- Local PostgreSQL 15 running on port 5432
- Local Redis running on port 6379

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\Activate.ps1

pip install -r requirements.txt
alembic upgrade head
python scripts/seed.py
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## Interactive API Documentation

When the backend is running, explore and test the endpoints interactively:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **OpenAPI JSON**: [http://localhost:8000/openapi.json](http://localhost:8000/openapi.json)

---

## Running the Test Suite & Coverage

Execute the complete pytest test suite:

```bash
# Inside docker container:
docker-compose exec backend pytest tests/ -v --cov=app --cov-report=term-missing

# Or locally:
pytest tests/ -v --cov=app --cov-report=term-missing
```

---

## Code Quality & Formatting

```bash
# Format code:
make format
# or:
black app/ tests/
ruff check --fix app/ tests/

# Check linting:
make lint
# or:
flake8 app/ tests/
black --check app/ tests/
ruff check app/ tests/
```

