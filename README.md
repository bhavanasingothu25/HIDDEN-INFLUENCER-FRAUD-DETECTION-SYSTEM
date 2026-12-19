# AI-Powered Marketing & Content Intelligence Platform

Phase 1 is a full-stack Next.js and FastAPI application. It includes a premium responsive dashboard, all requested navigation destinations, authentication screens, profile management, influencer/dataset workflows, RBAC-ready backend models, CSV/JSON validation, and PostgreSQL configuration.

Dashboard values and profiles are clearly labeled sample preview data. The application does not fabricate AI, fraud, or audience-analysis results.

## Prerequisites
- Node.js 20+
- Python 3.11+
- Docker (optional, for PostgreSQL)

## Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open http://localhost:3000.

## Backend
```powershell
cd backend
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
py -m pip install -r requirements.txt
py -m uvicorn main:app --reload --port 8000
```
API docs: http://localhost:8000/docs. By default the backend uses a local SQLite database so it can run without PostgreSQL. Set `DATABASE_URL` to a PostgreSQL URL for production or PostgreSQL development:

```powershell
$env:DATABASE_URL="postgresql+psycopg://nexus:nexus@localhost:5432/nexus"
$env:JWT_SECRET="replace-with-a-long-random-secret"
```

## PostgreSQL
```powershell
docker compose up -d postgres
```
The SQLAlchemy backend creates the application tables automatically. `backend/schema.sql` is also provided as PostgreSQL reference DDL.

## AI modules

The backend exposes evidence-based FastAPI endpoints under `/ai`:

- `/ai/fake-followers`
- `/ai/audience-interests`
- `/ai/locations`
- `/ai/campaigns`
- `/ai/conversations`
- `/ai/promotions`
- `/ai/account-classification`
- `/ai/multi-signal`
- `/ai/explain`
- `/ai/evaluation`

Run module tests with `py -m pytest -q` from `backend`. Results are predictions or analyses of authorized supplied data, not verified facts. Missing required data is returned as `insufficient_data`; it is never converted to a fraud label. AI module pages accept JSON payloads and call these endpoints.

The implemented baseline uses Pandas, NumPy, scikit-learn TF-IDF/similarity and SHAP. Optional heavyweight NLP, XGBoost, geospatial, OCR and computer-vision integrations are declared in `requirements.txt` and should be enabled/configured only where their licensed models and system dependencies are approved. OCR, geospatial and pretrained-model features must not be represented as active unless their runtimes are installed and configured.

## Phase 3 workflows

- `/phase3/compare` compares supplied authorized/test influencer dimensions and returns chart-ready values and limitations.
- `/phase3/recommend` ranks supplied influencers and explains the evidence used.
- `/phase3/campaign-analytics` calculates delivery/compliance indicators from supplied campaign records.
- `/phase3/monitoring/snapshot` records authorized metric snapshots and returns change alerts.
- `/phase3/monitoring/{influencer}` returns stored in-memory history for the running process.
- `/phase3/report/pdf` generates a downloadable PDF report.
- `/datasets/upload-and-analyze` routes an authenticated CSV/JSON upload to a supported AI module.

Monitoring history is process-local in this version; use a durable queue/database and deployment scheduler for cross-restart continuous monitoring.

## Environment variables

Backend:

- `DATABASE_URL`: PostgreSQL URL in production, for example `postgresql+psycopg://user:password@host/database`
- `JWT_SECRET`: unique long random production secret
- `CORS_ORIGINS`: comma-separated frontend origins, for example `https://project.vercel.app`

Frontend:

- `NEXT_PUBLIC_API_URL`: deployed FastAPI base URL

## Deployment

### PostgreSQL

Create a managed PostgreSQL database and set `DATABASE_URL`. SQLAlchemy creates missing tables, and `backend/schema.sql` provides PostgreSQL reference DDL.

### Render backend

Create a Render Web Service from `render.yaml` or use the repository root and set:

```text
Runtime: Docker
Dockerfile: backend/Dockerfile
DATABASE_URL: managed PostgreSQL URL
JWT_SECRET: random secret
CORS_ORIGINS: Vercel frontend URL
```

Render's Docker build should use repository-root context; if configuring manually, set root directory to `backend`.

### Vercel frontend

Import `frontend` as the project root (or set root directory to `frontend`) and set `NEXT_PUBLIC_API_URL` to the Render API URL.

## Production verification

1. `cd frontend && npm run build`
2. `cd backend && python -m pytest -q`
3. Start the backend and verify `/health`, `/openapi.json`, an authenticated protected route, and `/phase3/report/pdf`.
4. Configure PostgreSQL and verify registration/login/database writes.
5. Upload an authorized test CSV/JSON as an authenticated user and verify the selected module result.
6. Verify CORS, frontend API calls, PDF download and missing-data behavior.

## Verification
```powershell
cd frontend
npm run build
cd ..\backend
py -m uvicorn main:app --port 8000
```
