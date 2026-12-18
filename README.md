# InsightAgent | Agentic AI Decision Intelligence

**Turn retail data into explainable, evidence-backed business insights using natural language.**

InsightAgent is a full-stack analytics application that combines agent orchestration, constrained query planning, deterministic analytics and machine learning. It is designed to help business analysts explore data without writing SQL, while retaining visibility into the evidence behind each answer.

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688)
![React](https://img.shields.io/badge/React-Vite-61DAFB)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1)
![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-333333)

## Capabilities

| Module | Function |
|---|---|
| Data workspace | CSV ingestion, validation, duplicate detection and synthetic retail demo |
| AI analyst | Natural-language questions, typed query plans and constrained SQL |
| Dashboard | Revenue, units, category and regional analysis |
| Predictive analytics | Ridge regression forecasting, RFM/K-Means segmentation and Isolation Forest anomaly detection |
| Explainability | Source query templates, evidence, charts, validation and agent traces |
| Reporting | Downloadable Markdown reports and persisted analysis history |
| Security | JWT authentication, scrypt password hashing, owner-scoped data and audit events |

## Architecture

```mermaid
flowchart TD
    A[React / Vite workspace] --> B[FastAPI and JWT]
    B --> C[LangGraph supervisor]
    C --> D[Typed query planner]
    C --> E[Predictive analytics]
    G[Optional Groq provider] -. Consented planning .-> D
    D --> F[Parameterized SQL compiler]
    F --> H[(PostgreSQL or SQLite)]
    H --> I[Independent data validation]
    E --> I
    I --> J[Charts and evaluation]
    J --> K[Reports and audit history]
    K --> A
```

The language model does not execute arbitrary SQL. A bounded planner selects supported metrics, dimensions and filters; the compiler uses fixed expressions and bound parameters. Independent Pandas calculations verify analytical results. Local routing remains available without an API key.

## Technology stack

- **Frontend:** React, Vite; legacy HTML/CSS/JavaScript fallback
- **Backend:** Python, FastAPI, Pydantic
- **Agent orchestration:** LangGraph with local fallback
- **AI provider:** optional Groq
- **Data:** PostgreSQL, SQLite, Pandas, NumPy
- **ML:** scikit-learn
- **Infrastructure:** Docker, Render

## Try these questions

- Top 5 categories by revenue in West
- Total units by region from 2026-10-01 to 2026-10-31
- Compare revenue between 2026-10 and 2026-11
- Forecast next 30 days
- Segment customers
- Identify unusual sales days

## Local setup

Install Python 3.11 or 3.12, then run:

```bash
git clone https://github.com/12089630012005/InsightAgent.git
cd InsightAgent
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` on Windows PowerShell or `source .venv/bin/activate` on macOS/Linux.

```bash
python -m pip install -r requirements-advanced.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [the local workspace](http://127.0.0.1:8000) or [interactive API docs](http://127.0.0.1:8000/docs). Register with a password of at least ten characters and select **Load retail demo**. No paid API is required.

To rebuild the bundled frontend:

```bash
cd frontend
npm ci
npm run build
```

### CSV input

```csv
sale_date,category,region,customer_id,quantity,revenue
2026-10-01,Electronics,West,C001,2,8000
2026-10-02,Clothing,South,C002,1,1200
2026-11-01,Electronics,West,C001,1,3600
```

Maximum 8 MB / 50,000 rows. Use ISO dates, nonnegative integral quantities, finite nonnegative INR revenue and pseudonymous customer IDs. Exact duplicates and invalid rows are excluded and counted. Revenue is not profit.

## Configuration and deployment

For local PostgreSQL, copy `.env.example` to `.env`, populate independent random secrets and use `docker compose up --build`. Review migrations and back up existing databases first.

For hosted PostgreSQL, follow the [deployment guide](docs/DEPLOYMENT.md), including separate migration, application and read-only analytics roles where supported. Configure secrets through the hosting provider, never in source control.

Optional Groq routing uses `GROQ_API_KEY` and `GROQ_MODEL`. External AI calls require request-specific consent. Do not enter sensitive information in questions.

**Deployment status:** Render reported a live deployment on December 19, 2026 (IST). End-to-end hosted database persistence and live Groq inference require separate verification; a successful deployment alone does not prove either.

## Testing and security

```bash
python -m unittest discover -s tests -v
node --check static/app.js
```

The documented v2 release reports 14 passing Python tests, mocked provider tests, PostgreSQL isolation checks, a successful React build and desktop/mobile browser checks. These are historical release results, not a fresh verification of the hosted deployment.

Security design includes owner-scoped queries, parameter binding, PostgreSQL row-level security and restricted analytics roles in the managed-schema configuration, bounded imports and token expiry. SQLite uses application-level ownership checks. Production use requires independent security review, backups, centralized rate limiting and monitoring.

## Engineering documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API reference](docs/API.md)
- [Security](docs/SECURITY.md)
- [Release 2.0 engineering notes](docs/RELEASE-2.0.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Verification](docs/VERIFICATION.md)
- [Interview guide](docs/INTERVIEW.md)

## Scope and limitations

InsightAgent is a portfolio MVP for a bounded retail schema, not a general-purpose enterprise BI platform. Forecasts are estimates, not guarantees. It does not establish causality, execute arbitrary model-generated SQL or support metrics absent from the input schema. Use synthetic or permitted non-confidential data.

## Author

**Nikita Rathod** — [GitHub](https://github.com/12089630012005)
