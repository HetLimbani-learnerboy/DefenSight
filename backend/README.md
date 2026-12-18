# DefenSight backend

FastAPI with SQLAlchemy 2, PostgreSQL, psycopg 3 and Alembic. PostgreSQL is the persistent source of truth. In-memory storage is only for explicit local demonstrations and isolated API tests; PostgreSQL errors never fall back to memory.

## Architecture

- `app/main.py` creates FastAPI, checks PostgreSQL connectivity at startup when `STORAGE_MODE=postgres`, registers the `/api` routes and provides the Lambda handler.
- `app/api/routes/` contains the incident, equipment, inventory, prediction, optimization, report, audit, warehouse, transfer and attachment endpoints.
- `app/core/config.py` loads and validates `backend/.env` plus process environment variables. `app/core/security.py` verifies Cognito JWTs and performs role checks. `app/core/aws.py` creates an S3 client from the standard AWS credential chain.
- `app/db/` defines SQLAlchemy models, engine/session lifecycle and the request session dependency.
- `app/repositories/store.py` keeps the existing API-compatible memory/PostgreSQL adapter. `app/services/` contains calculation, inventory, transfer and attachment behavior.
- `alembic/versions/` contains the relational schema migrations. `app/seed.py` loads fictional development data idempotently.

PostgreSQL tables are UUID based and use JSONB, NUMERIC and PostGIS geography types. Audit events and stock movements are append-only at the database layer. Transfer proposals do not move stock. Dispatch decrements source stock into transit; receipt increments the destination by the actually received quantity. Transfer line dispatch lot details preserve FEFO expiry through partial receipt.

## Prerequisites and setup (macOS)

Use Python 3.11 or newer, PostgreSQL 14 or newer for local development, and PostGIS 3. RDS must support PostGIS. The database role needs permission to use or enable `postgis` and `pgcrypto` for the initial migration.

```sh
cd backend
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements-dev.txt
./.venv/bin/python -c "import geoalchemy2, alembic; print('Backend dependencies OK')"
```

Run backend tools through `.venv/bin/python -m ...` so they use the same interpreter and installed dependencies, even when Conda is active in the shell.

Create or edit `backend/.env` yourself. Do not copy over an existing file with credentials. `.env` is git-ignored; `.env.example` contains placeholders only.

```dotenv
APP_NAME=DefenSight
APP_ENV=development
DEBUG=true
API_V1_PREFIX=/api

STORAGE_MODE=postgres
DATABASE_URL=postgresql+psycopg://DB_USER:DB_PASSWORD@DB_HOST:5432/defensight_db?sslmode=require
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=5
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=1800

AWS_REGION=ap-south-1
S3_BUCKET_NAME=
COGNITO_REGION=ap-south-1
COGNITO_USER_POOL_ID=
COGNITO_CLIENT_ID=
JWT_ISSUER=
JWT_AUDIENCE=
CORS_ORIGINS=http://localhost:5173
LOCAL_AUTH_ENABLED=true
AUTH_REQUIRED=false
```

Use URL-encoded credentials if the database username or password contains URL-reserved characters. Alternatively, omit `DATABASE_URL` and set `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD`; remote hosts receive `sslmode=require`. The older names `ENVIRONMENT`, `ATTACHMENTS_BUCKET`, `COGNITO_APP_CLIENT_ID`, and `FRONTEND_ORIGIN` remain supported. Do not put database or AWS credentials in frontend environment variables.

Outside local/development/test, configuration rejects memory mode, local development authentication and disabled authentication. If Cognito is enabled, provide the pool, region and client settings. Database URLs are excluded from settings representations and connection errors do not include driver URL details.

## Safely check an RDS target and migrate

The application does not create tables automatically at startup. Before migrating an AWS database, confirm in AWS that the configured target is the intended DefenSight development instance, not production, and take an RDS snapshot.
Use the virtual environment's Python explicitly for Alembic commands; a globally installed executable can bypass `.venv` even when the shell prompt appears activated.

```sh
cd backend
./.venv/bin/python -m app.db.check_connection
```

The check uses a read-only transaction. It reports the count and names of existing DefenSight tables, other schema tables it ignores, PostGIS and pgcrypto status, and the Alembic revision. The initial migration preflight checks only the 24 DefenSight table names; PostGIS system tables such as `spatial_ref_sys` are preserved. Alembic autogeneration is likewise filtered to application metadata. The initial migration uses `CREATE EXTENSION IF NOT EXISTS` for PostGIS and pgcrypto, so an already-installed extension is left in place.

The current RDS preflight found 0 of 24 DefenSight tables, one other schema table (`spatial_ref_sys`), PostGIS enabled, pgcrypto not yet installed but available, database `CREATE` privilege present, and no Alembic revision. No migration has been run. If a preflight instead finds any DefenSight application tables without a valid migration history, stop and inspect the target; do not stamp, drop, truncate or recreate it to bypass the mismatch. Ensure the database role can use the existing PostGIS extension and can create pgcrypto only if it is not already installed.

After explicit approval, and only after confirming the target and snapshot, apply and verify the full migration chain:

```sh
cd backend
./.venv/bin/python -m app.db.check_connection
./.venv/bin/python -m alembic upgrade head
./.venv/bin/python -m app.db.check_connection
```

The chain creates the 24 application tables, then adds transfer dispatch/transit accounting, the Reviewer role and separate damaged-receipt quantities. The preflight after migration should report all 24 application tables and the head revision. Do not seed until that verification succeeds.

## Seed fictional data

Only run after confirming the target database is a development database and migrations are current:

```sh
./.venv/bin/python -m app.seed
```

The idempotent seed provides WH-A/WH-B/WH-C, Medical Kit balances 20/150/90 and reserves 50/40/30, plus fictional blankets, food packages, water and first-aid stock. It creates FEFO batches, sample incident history, equipment and maintenance records, consumption history, roles, passwordless local development identities and audit events. The identities have no production credentials or Cognito subject; they are only for local header-based development authentication when `LOCAL_AUTH_ENABLED=true`.

For the Medical Kit scenario, target stock is `50 + 10 × 3 = 80`, shortage is 60, and a 45-unit capacity projection leaves 15. A proposal does not change stock. At dispatch, balances decrease at source and are held in the transfer ledger; receipt adds only the actually received quantity at destination.

## Run the backend

```sh
uvicorn app.main:app --reload
```

Open Swagger at <http://127.0.0.1:8000/docs>, ReDoc at <http://127.0.0.1:8000/redoc>, and health at <http://127.0.0.1:8000/health>. PostgreSQL mode checks connectivity during startup and on `/health`; an unreachable database causes a clear startup/503 error without switching stores.

## Routes

The existing route paths remain under `/api`: incidents and assessments; equipment list/create/detail and maintenance history; inventory list/create/consume, consumption history and stock movement history; maintenance and shortage predictions; optimization recommendations; warehouse list/create; transfer proposal, submit, approve, reject, dispatch, receive, list and detail; report summary, CSV export and report metadata; audit listing; and incident attachment upload. OpenAPI documents the active request/response models at `/docs`.

Optimization recommendations are stateless and record an audit event only when explicitly requested. Transfer lifecycle endpoints persist proposals and events. The recommendation endpoint does not update stock. Transfer approval also leaves stock unchanged. Dispatch checks current reserves and eligible batches under row locks, decrements source stock once and records an append-only movement. Receipt records are idempotent and can be partial; damaged quantities and notes are recorded separately, and destination stock changes only by usable quantities. The line response reports dispatched, received, damaged and in-transit quantities.

## Authentication

In production set `AUTH_REQUIRED=true`, configure `COGNITO_REGION`, `COGNITO_USER_POOL_ID` and `COGNITO_CLIENT_ID`, and provision each user’s Cognito subject and roles through the controlled admin process. JWT signature, issuer, expiry, token type and client audience are checked. User email claims do not create accounts automatically. For a local PostgreSQL development environment, `LOCAL_AUTH_ENABLED=true` permits `X-Dev-User-Email` for a seeded, active user. The memory demo is unauthenticated only when auth is explicitly disabled in local/development/test settings.

## S3 attachments

Set `AWS_REGION` and `S3_BUCKET_NAME` to enable attachments and report exports. boto3 uses the default AWS credential chain (local profile or workload IAM role); do not add access keys to source. Uploads allow PDF, JPEG, PNG, WebP, plain text and CSV up to 20 MB, with basic MIME and file-signature checks. S3 stores bytes under generated object keys; PostgreSQL stores metadata and a checksum. CSV report export is explicit, limits each report to 5,000 rows, stores a `report_records` row and an audit event, and mitigates spreadsheet formula injection. Missing bucket settings return 503. Failed metadata transactions attempt to remove the uploaded S3 object. Configure least-privilege bucket permissions for `PutObject` and compensating `DeleteObject` on the attachment and report prefixes.

## Tests

Run isolated unit/API checks without connecting to a database:

```sh
STORAGE_MODE=memory ENVIRONMENT=test AUTH_REQUIRED=false ./.venv/bin/python -m pytest -q
```

The PostgreSQL connection and transfer integration tests are opt-in and require a separate `TEST_DATABASE_URL` pointing to a disposable database whose name includes `test`; set `DATABASE_URL` separately as a safety check. They create a uniquely named schema in that test database and remove only that schema. Never point test variables at production or the AWS development database. Cognito/JWKS and S3 require their own configured integration environment. PostgreSQL migrations, PostGIS behavior and transfer transactions were not verified against RDS in this implementation.

## Troubleshooting

- `DATABASE_URL is required`: set it, or supply all five supported `DB_*` connection fields.
- Startup reports PostgreSQL unavailable: verify the RDS endpoint/database, security group ingress from the client, routing, credentials, and required TLS configuration. The error intentionally omits the connection URL.
- Migration reports PostGIS or pgcrypto permission errors: ask the database administrator to enable the required extensions or grant extension creation rights, then rerun only after checking current revision and schema state.
- `AUTH_REQUIRED` validation fails: configure Cognito pool, region and client values; production cannot disable authentication.
- Attachment upload returns 503: configure `S3_BUCKET_NAME`, region and IAM permission through the normal AWS credential chain.
- PostgreSQL integration tests skip: configure the isolated `TEST_DATABASE_URL`; no configured test database means those behaviors remain unverified.

### Optional local RDS profile

For a workstation with a separately provisioned `backend/.venv/rohan.env`, run the following from `backend` in PowerShell. The profile contains a restricted application URL with `sslmode=verify-full` and an absolute RDS CA bundle path. Keep it private. Recreating the virtual environment removes this profile and certificate. A pre-existing process-level DATABASE_URL or STORAGE_MODE overrides Uvicorn's env file, so use a fresh terminal without those overrides.

```powershell
$env:LOCAL_AUTH_ENABLED = "true"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --env-file .venv/rohan.env --host 127.0.0.1 --port 18054
```

Check http://127.0.0.1:18054/health for PostgreSQL storage. Run `npm run dev -- --mode local-rds --host 127.0.0.1` from frontend with VITE_API_BASE_URL empty. This development mode uses seeded roles for the Stage 1 walkthrough. Keep both servers on loopback. Close the backend terminal after testing to clear the development authentication flag.

Only the current approved network can connect. If your public IP changes, replace the development security group's previous /32 rule. Keep schema migrations separate from the application role.
