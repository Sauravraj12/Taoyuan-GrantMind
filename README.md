# Taoyuan GrantMind

A research prototype for matching startup and SME profiles with publicly available Taoyuan and government grant opportunities.

> The application does not invent government data or approval outcomes. Government data must be uploaded or ingested from official public sources. No live tender source is claimed as operational in the base prototype.

## Implemented

- FastAPI backend with SQLite development database
- SQLAlchemy models for documents, grants, extraction results, profiles, matching results, tenders, and processing logs
- PDF upload, SHA-256 duplicate detection, text extraction with PyMuPDF, and processing status
- 15-field Pydantic extraction schema
- Human-verification endpoints
- Hybrid rule-based and semantic-keyword matching
- Database-derived dashboard and extraction evaluation metrics
- Three simulated research profile creation controls
- MCP server backed by real FastAPI calls
- Responsive Next.js research workspace with shared navigation, persisted Traditional Chinese/English switching, searchable grant filters, profile forms, extraction review, and live database-backed charts
- Research metrics show unavailable values as unavailable until annotated references or expert-reviewed labels exist
- MCP/API reference page with a live health-check control and copyable MCP configuration
- Docker Compose configuration

## Setup

Backend:

```powershell
cd "G:\Teep Project\Taoyuan GrantMind"
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r backend\requirements.txt
$env:PYTHONPATH="backend"
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Frontend:

```powershell
cd "G:\Teep Project\Taoyuan GrantMind\frontend"
npm install
npm run dev
```

Open:

- Frontend: http://localhost:3000
- API: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs

## Environment

Copy `.env.example` to `.env`. API keys are optional. The base extraction fallback does not call an external LLM and clearly records itself as `rule-based-fallback`.

## Tests

```powershell
cd "G:\Teep Project\Taoyuan GrantMind"
$env:PYTHONPATH="backend"
.\\.venv\\Scripts\\python.exe -m pytest backend\tests -q
```

## Docker

```powershell
docker compose up --build
```

## MCP

Start the backend, then:

```powershell
set GRANTMIND_BACKEND_URL=http://127.0.0.1:8000
python mcp_server/server.py
```

## Matching Formula

The prototype score is:

`100 × (55% eligibility compatibility + 30% semantic coverage + 15% base availability)`

A mandatory Not Eligible result is capped at 39. Missing requirements produce Potentially Eligible or Requires Manual Review instead of being treated as satisfied.
