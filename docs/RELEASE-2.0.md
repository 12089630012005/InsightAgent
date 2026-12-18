# InsightAgent v2.0 — Engineering handover

## Business value
A retail manager can investigate a question in plain language, see an auditable
answer with charts and evidence, and download a report for a decision meeting.
The product accelerates exploration, not autonomous business decisions. Revenue
does not establish causes and predictive models are not guarantees.

## Architecture
React (Vite) → FastAPI (JWT authentication, request validation) → LangGraph
supervisor → SQL agent → data quality → analytics → optional ML → visualization
→ evaluation → report; the result and audit event are saved. PostgreSQL separates
the runtime writer from the analytics reader. SQLite is supported for local use.

### Query planning
The typed QueryPlan supports sum revenue, sum units, row count, distinct customers,
average revenue per transaction row, two grouping dimensions (category, region,
month, day), category/region equality filters, ISO-date inclusively bounded
intervals, ranking and a maximum of 100 groups. The offline grammar understands
common example phrases; it is not general English. Queries with "top", "bottom",
metric words, ISO dates, or category+region use the structured route. Comparisons,
forecasts, RFM segmentation and anomalies use dedicated bounded implementations.

For external AI, the supervisor can classify consented questions; the structured
route asks Groq for JSON matching a Pydantic schema. The provider receives the
question and public schema (not rows, customer IDs from the dataset, or secrets).
The user can still type sensitive information into a question; don't do that.
Unknown fields, unsupported metrics and over-limit plans are rejected. On a
provider error, the offline planner is used. No raw model SQL is executed.
A compiler uses fixed expressions and bound values; datasets are explicitly
filtered by owner. An independent Pandas computation verifies returned SQL groups,
including rank and totals, before a report is saved.

### Security design
- Scrypt password hashes; signed one-hour JWT, in-memory browser token.
- Owner-based endpoint access; PostgreSQL FORCE RLS policies for datasets, sales,
  runs, audit; transaction-local owner context, no session persistence.
- Dedicated non-superuser roles. Analytics role SELECT on datasets/sales only;
  read transactions explicitly read-only. Runtime role cannot create tables.
- Ten-second SQL statement timeout; bounded CSV size and result count.
- Content Security Policy, no-store API responses, no cross-origin API enabled.
- SQLite query-only analytics connections; no row-level security.
- Runtime data, .env and generated secrets excluded from source.
- Auth user table requires app-role access for login; it is NOT RLS-protected.
  The application is trusted to assert the owner identity. This is defense in
  depth, not protection against compromised app credentials or code.
- Single-process throttling, token expiry and logical tenant isolation are local
  MVP controls. Production should add centralized rate limiting, HTTPS, backups,
  monitoring, dependency audit, email verification, password reset/MFA, and an
  independent review. No security certification is claimed.

## Test evidence
- 14 Python integration/unit tests passed using real LangGraph.
- Mocked external provider HTTP call, valid JSON, invalid JSON/model fallback,
  no-consent behavior; no live Groq call was made (no key configured).
- PostgreSQL embedded 19.0 beta binary: migration executed, direct cross-tenant
  query returned zero rows, reader DELETE denied, API query and deletion/login
  passed. Production Compose configuration targets 16; test that exact version
  before real deployment.
- React production build passed. Chromium desktop 1440×900 and mobile 390×844:
  registration, demo, dashboard, structured analysis, validation, sign-out;
  no page errors or mobile root overflow. Screenshots in artifacts/.
- CI templates supplied; remote runs are not yet verified.

## Scope and next steps
Local functionality is working and tested; a live LLM account and production
hosting are not configured. An internet deployment requires a dedicated repo,
managed PostgreSQL, secure secret storage, HTTPS, and deployment verification.
No public URL is claimed. The supplied SQL grammar has a limited retail schema
and cannot answer profit/stock/churn absent the necessary fields. Decimal
currency storage and richer business semantics should be added before financial
use. Current revenue uses double precision; synthetic analysis only.
