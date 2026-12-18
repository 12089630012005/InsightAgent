# InsightAgent — Agentic AI Decision Intelligence

A local-first, full-stack portfolio application that turns permitted retail data into transparent, evidence-backed analytics. Built for analysts and business managers, with a clear separation between language interpretation and deterministic calculations.

**Status:** runnable MVP. Core features have been integration-tested with SQLite and local routing. Optional PostgreSQL, LangGraph and Groq paths are implemented/configurable but not exercised in the build environment. The frontend is a dependency-free HTML/CSS/JavaScript implementation, not the initially proposed React/TypeScript stack. It does not claim production certification.

## Quick start (Windows PowerShell)
Install Python 3.11 or 3.12, extract the ZIP, open the InsightAgent folder in VS Code and run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

If PowerShell activation is restricted, use ` .\.venv\Scripts\python.exe -m pip install -r requirements.txt ` and ` .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 `.

macOS/Linux: `python3 -m venv .venv && source .venv/bin/activate`, then install dependencies and run Uvicorn as above.

Open **http://127.0.0.1:8000**. Open **http://127.0.0.1:8000/docs** for interactive OpenAPI documentation. Create an account with a password of at least ten characters. Select **Load retail demo**. No API key, paid account, or real company data is necessary.

## Try the end-to-end demo
1. Create an account, load the synthetic dataset and view dashboard metrics.
2. Open Ask Agent and enter: `Compare revenue between 2026-10 and 2026-11`.
3. Review the actual evidence, chart, source SQL template, validation and agent trace.
4. Open Predictive analytics; run forecast, customer segmentation and anomalies.
5. Open Reports and download a report; open Activity & security for the audit trail.
6. Open Data workspace and upload your own CSV using the template below. Use a second account to demonstrate data isolation.

### CSV contract
```csv
sale_date,category,region,customer_id,quantity,revenue
2026-10-01,Electronics,West,C001,2,8000
2026-10-02,Clothing,South,C002,1,1200
2026-11-01,Electronics,West,C001,1,3600
```
Dates are normalized to UTC calendar dates; nonnegative integral quantity and finite nonnegative INR revenue are required. File limit: 8 MB / 50,000 rows. Extra columns are ignored, invalid rows and exact duplicates excluded and counted. This assumes each unique row is a distinct transaction line; provide de-duplicated source data where identical legitimate transactions exist. Revenue, not profit, is modeled. Use pseudonymous customer IDs. Legacy Excel files must be exported to CSV.

## Optional advanced setup
```powershell
python -m pip install -r requirements-advanced.txt
```
This installs LangGraph, which runs the same registered nodes with conditional graph routing. Without it, the bounded Python graph executes the nodes directly. The result labels which engine was used.

For PostgreSQL + LangGraph via Docker: copy `.env.example` to `.env`, fill POSTGRES_PASSWORD and JWT_SECRET with separate random hex strings (at least 32 chars each), and run `docker compose up --build`. The PostgreSQL URL is constructed using the hex password; don't use URL-reserved characters. The app listens locally on port 8000. Docker requires internet to fetch packages/images; the optional path needs independent verification.

For optional Groq-powered routing, configure environment variables `GROQ_API_KEY` and `GROQ_MODEL` on the server (the example model identifier is configurable; consult your provider's available models). In PowerShell: `$env:GROQ_API_KEY="your-key"`. The request-specific consent checkbox must be enabled. Only the question and generic intent choices are sent; never upload raw business data to the LLM. Avoid placing sensitive information in questions. Errors/invalid structured responses fall back to the local router. The provider can select only predefined intents, never generate executable SQL or Python. No key is required for core functionality.

## Architecture
- FastAPI API + same-origin browser workspace; no build step.
- JWT HS256 session token in memory (one-hour expiration); scrypt password hashing.
- PostgreSQL-compatible parameterized data adapter; SQLite default for easy setup.
- Pandas and NumPy for data cleaning, aggregation and feature preparation.
- Scikit-learn Ridge regression, K-Means and Isolation Forest.
- Optional LangGraph orchestration and optional Groq classification.
- 8 named agent responsibilities; conditional path avoids ML for ordinary aggregation.
- Persisted data, runs and audit records per owner. Markdown reports show evidence.

See [Architecture](docs/ARCHITECTURE.md), [API reference](docs/API.md), [Security](docs/SECURITY.md), [Interview guide](docs/INTERVIEW.md), [verification](docs/VERIFICATION.md).

## Testing
```shell
python -m unittest discover -s tests -v
node --check static/app.js
```
Tests use a temporary SQLite store and no live credentials. The smoke tests cover ownership isolation, auth, invalid imports, analytical workflows, destructive request rejection and report download.

## Roadmap / limitations
This is a functioning first release, not every proposed feature. No arbitrary NL-to-SQL execution, general-purpose BI schema discovery, live external DB connector, role administration, refresh/revocation sessions, concurrent streaming, PDF output, PySpark, TensorFlow, or production deployment. SQL is deliberately generated from reviewed read-only templates; the system's language router supports only the documented retail intents and an explicit two-month YYYY-MM comparison. It cannot establish causality. The UI uses interactive controls and native charts rather than Plotly and React to avoid unavailable build dependencies. The agent trace is returned after execution, not streamed. Local rate limiting is in-memory and single process. Use a secret manager, trusted reverse proxy with TLS, backups, separate DB roles, shared rate limiter and independent security review before external exposure. Do not treat forecasts as guarantees or use real confidential enterprise records in a demo.

## Release 2.0 — React + LangGraph + constrained SQL

This release includes a bundled React/Vite interface (served at /), the original
static interface as fallback, an optional Groq typed-plan integration, stronger
database isolation, and reproducible integration tests. No API key is required
for local analytics. Only synthetic retail data or your explicitly uploaded
six-column CSV is supported. It is not an arbitrary enterprise database connector.

### Quick start (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-advanced.txt
python -m uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000, create a local test account, and load the demo.
The compiled frontend is already included; Node is required only to modify it.
To rebuild: `cd frontend; npm ci; npm run build; cd ..`.

### PostgreSQL with dedicated runtime roles

Copy .env.example to .env and populate four independent secrets with
`python -c "import secrets; print(secrets.token_hex(32))"` (run separately for
each secret). Optional GROQ_API_KEY belongs in the local .env file, never Git.
Docker Compose loads environment variables automatically. Run
`docker compose up --build`; the migration service creates the schema and
restricted roles, then starts the app. Existing databases need backup and
migration review before running this; the supplied compose is intended for a
fresh development database.

### Example questions

- Top 5 categories by revenue in West
- Total units by region from 2026-10-01 to 2026-10-31
- Top 10 categories by region
- Compare revenue between 2026-10 and 2026-11
- Forecast next 30 days
- Segment customers
- Identify unusual sales days

See docs/RELEASE-2.0.md for architecture, threat assumptions, tests, deployment
and limitations. See docs/DEPLOYMENT.md for publishing and infrastructure setup.
