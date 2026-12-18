# Architecture and design decisions

## Business objective
Reduce repetitive retail analyst work by providing data-backed answers to approved questions, transparent evidence, and actionable hypotheses. Target persona: manager who can interpret metrics but cannot write SQL. Secondary persona: analyst validating evidence and models. The output is decision support, not autonomous business decision-making.

## Runtime
```mermaid
flowchart TD
  U[Browser dashboard] --> A[FastAPI: authentication and authorization]
  A --> D[Data source and quality services]
  A --> S[Supervisor / intent router]
  S --> Q[SQL agent: reviewed SELECT template]
  Q --> V[Data quality agent]
  D --> DB[(SQLite default or PostgreSQL)]
  Q --> DB
  V --> ANALYTICS[Analytics agent: Pandas]
  ANALYTICS --> X{Predictive intent?}
  X -->|Yes| ML[ML agent: scikit-learn]
  X -->|No| CH[Visualization agent]
  ML --> CH
  CH --> E[Evaluation agent]
  E --> B[Business insight agent]
  B --> R[Persist report and audit]
  R --> U
```
The optional Groq classifier obtains only the text question with explicit consent. It returns an enumerated intent, which is independently constrained; it never receives data rows or executes tools. LangGraph nodes share typed state; graph execution is synchronous with a bounded DAG. No unbounded loops or dynamic code evaluation.

## Domains and modules
1. Identity: registration, login, JWT validation and account deletion.
2. Dataset management: owner-scoped import, demo generation, metadata, preview, delete.
3. ETL: validate standardized column type, parse date, normalize text, reject invalid rows and exact duplicates; store normalized rows.
4. Dashboard: total revenue, transaction rows, distinct customers, units, monthly and category totals.
5. Agent workspace: question, intent, evidence, recommendations, execution trace.
6. Orchestration: Supervisor, SQL, Data Quality, Analytics, ML, Visualization, Evaluation, Business Insight.
7. ML: Ridge forecasting with chronological holdout and mean baseline; KMeans standardized recency/frequency/monetary; Isolation Forest daily anomaly flags.
8. Visualization: dynamic browser charts and tables.
9. Reporting: persisted result/history and Markdown export.
10. Audit/privacy: owner scope, activity logs and deletion.

## Data model
```mermaid
erDiagram
 USERS ||--o{ DATASETS : owns
 USERS ||--o{ RUNS : asks
 USERS ||--o{ AUDIT : records
 DATASETS ||--o{ SALES : contains
 DATASETS ||--o{ RUNS : grounds
```
- users(id, email unique, password digest, created_at)
- datasets(id, owner FK, name, source, quality JSON, created_at)
- sales(id, dataset_id FK, sale_date, category, region, customer_id, quantity, revenue)
- runs(id, owner FK, dataset_id FK, question, result JSON, created_at)
- audit(id, owner FK, action, detail, created_at)
All primary IDs are random hex identifiers; referential cascades remove children on dataset/account deletion. Dataset+date index supports filtering. The relational model intentionally uses a standardized denormalized transaction table for ingestion simplicity; a later dimensional warehouse can split products, customers, regions and dates. Monetary values are floating point for the demo; use decimal / integer paise in financial-grade ledgers.

## Representative execution
Question: Compare revenue between 2026-10 and 2026-11.
- Authenticate and verify dataset ownership; bounded router chooses comparison.
- Load only authorized rows using a parameterized static SELECT.
- Read quality counts, produce category-month pivot and changes.
- Generate labeled chart series; validate finite values and source aggregate.
- Write data-based summary plus hypotheses; save report and audit.
- Return trace and evidence. UI renders values; no invented model answers.

## Model methodology
Ridge linear trend and weekly cyclic features. Aggregate daily revenue, treating absent days as zero; train on first 80%, test on last 20%, compare MAE/RMSE with training mean baseline, then refit on full data and forecast 30 days. Not a causal model or probabilistic interval. Customer segmentation standardizes recency, frequency (row count) and spend and runs K-Means (k=3). Anomalies use Isolation Forest on daily aggregate; contamination .05. Demonstration metrics depend on generated data. Do not claim savings/accuracy on client data.
