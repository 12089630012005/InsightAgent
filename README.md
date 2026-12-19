# InsightAgent | Retail analytics in plain English

Ask a sales question, inspect the numbers behind the answer and download a report. InsightAgent combines a React dashboard with a FastAPI backend, an optional Groq planner and a LangGraph workflow. Analysts can run the entire demo locally without an API key.

[Live demo](https://insightagent-nikita.onrender.com/) · [Quick start](#quick-start) · [Architecture](#architecture) · [Model results](#model-results) · [API](docs/API.md) · [Seven-day technical walkthrough](docs/INTERVIEW.md)

[![InsightAgent retail dashboard showing 9,748 transactions, 240 customers, monthly revenue and category performance](docs/screenshots/dashboard.png)](docs/screenshots/dashboard.png)

### Explore the workspace

These screenshots use the synthetic retail demo on Render. Expand a view and select the image to inspect it at full size.

<details>
<summary>Ask Agent — West revenue ranking, execution trace and SQL evidence</summary>

[![Ask Agent — West revenue ranking, execution trace and SQL evidence](docs/screenshots/analysis.png)](docs/screenshots/analysis.png)

</details>

<details>
<summary>Revenue forecast — 30 daily predictions and holdout error against the baseline</summary>

[![Revenue forecast — 30 daily predictions and holdout error against the baseline](docs/screenshots/forecast.png)](docs/screenshots/forecast.png)

</details>

<details>
<summary>Data workspace — CSV upload, validation counts and sample transactions</summary>

[![Data workspace — CSV upload, validation counts and sample transactions](docs/screenshots/data.png)](docs/screenshots/data.png)

</details>

## A question you can reproduce

> Top 3 categories by revenue in West

On the built-in synthetic dataset, the local planner selects **revenue**, groups by **category**, filters for **West** and returns the three highest totals.

| Rank | Category | Revenue |
|---:|---|---:|
| 1 | Electronics | ₹5,250,268.61 |
| 2 | Home goods | ₹2,765,911.12 |
| 3 | Clothing | ₹1,488,089.94 |

The API returns the plan, parameterized SQL template, chart data and validation checks. Pandas independently recomputes the grouped values and ranking. A mismatch stops report generation. Both calculations use the same plan, so the analyst should still check that the filters match the question.

**Try a follow-up** — “Compare revenue between 2026-10 and 2026-11”. Demo revenue fell by ₹379,980.56. Electronics accounted for ₹323,774.59 of that decline. The comparison identifies where the change occurred. Explaining why requires more evidence.

## Architecture

```mermaid
flowchart TD
    UI[React workspace] --> API[FastAPI authentication and ownership checks]
    API --> S[Supervisor]
    S --> Q[SQL and dataset retrieval]
    Q --> D[Data quality]
    D --> A[Analytics]
    A -->|Forecast, segments or anomalies| M[ML models]
    A -->|Descriptive query| V[Visualization]
    M --> V
    V --> E[Evaluation]
    E -->|Checks pass| R[Report]
    E -->|Mismatch| X[Return 422]
    R --> P[(Saved run and audit event)]
```

| Engineering decision | Implementation |
|---|---|
| Constrain language-model output | [QueryPlan](app/queryplan.py) accepts five metrics, up to two grouping dimensions and at most 100 output rows. The compiler maps fields to fixed SQL expressions and binds values. |
| Keep the workflow usable offline | [Eight workflow stages](app/agents.py) share state. Local rules handle planning when consent or credentials are absent, or the provider fails. A Python runner handles missing LangGraph installations. |
| Check data at ingestion | [CSV processing](app/data.py) validates six required columns, removes exact duplicates and reports excluded rows. Each upload supports up to 8 MB and 50,000 rows. |
| Isolate accounts | [FastAPI routes](app/main.py) check ownership. [Authentication](app/security.py) uses salted scrypt password hashes and one-hour JWTs. The [PostgreSQL migration](migrations/001_rls.sql) adds row-level policies and a separate analytics reader. |
| Preserve evidence | Saved runs include the question, source, trace, routing mode and results. A Markdown download includes recommendations, checks and supporting data. |

## Model results

Measured locally using **9,748 synthetic sales rows** from January 2025 through November 2026, SQLite and the Python workflow fallback. These results describe the seeded demo only.

| Task | Method | Observed result |
|---|---|---|
| Daily revenue forecasting | Ridge regression with a time trend and weekly sine/cosine features | MAE ₹11,747.49 and RMSE ₹14,618.35 over 140 held-out days |
| Customer segmentation | K-Means on standardized recency, frequency and monetary value | 240 customers grouped into 3 clusters |
| Unusual sales days | Isolation Forest on daily revenue, contamination 0.05 | 34 dates flagged for review |

The forecast uses a chronological 80/20 split. Predicting the training-period mean every day gave an MAE of ₹11,919.76. Ridge reduced that error by **1.45%** before refitting on the full history to forecast the next 30 days. Missing calendar days count as zero sales. A seasonal baseline and rolling evaluation would provide a stronger comparison.

<details>
<summary>Reproduce the numbers after installing dependencies</summary>

Run from the repository root in Python.

```python
from app.data import clean, sample
from app.agents import forecast, segments, anomalies

df, quality = clean(sample())
print(quality)
print(df[df.region == "West"].groupby("category").revenue.sum().nlargest(3))
result = forecast(df)
print({k: result[k] for k in ("mae", "rmse", "baseline_mae", "test_days")})
print(segments(df)["clusters"])
print(len(anomalies(df)["rows"]))
```

</details>

## Quick start

Use Python 3.11 or 3.12. The compiled React interface is included.

```bash
git clone https://github.com/12089630012005/InsightAgent.git
cd InsightAgent
python -m venv .venv
```

Activate the environment with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS/Linux.

```bash
python -m pip install -r requirements-advanced.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

1. Open the [workspace](http://127.0.0.1:8000) and register with a password of at least ten characters.
2. Select **Load retail demo** and ask the West revenue question above.
3. Inspect the evidence and download the report. Try “Forecast next 30 days”, “Segment customers” or “Identify unusual sales days”.

### Bring a CSV

```csv
sale_date,category,region,customer_id,quantity,revenue
2026-10-01,Electronics,West,C001,2,8000
2026-10-02,Clothing,South,C002,1,1200
2026-11-01,Electronics,West,C001,1,3600
```

Use pseudonymous IDs, whole nonnegative quantities and finite nonnegative INR amounts. The example supports aggregation. Forecasting needs at least 42 calendar days, segmentation needs six customers and anomaly detection needs 20 distinct dates. Frequency counts rows because the schema has no order ID. Profit and inventory require additional fields.

### Configuration and verification

- **Storage** — SQLite is the local default. For hosted PostgreSQL, follow the [deployment guide](docs/DEPLOYMENT.md) for migrations, database roles and environment variables. SQLite relies on application ownership checks.
- **Optional AI** — Set `GROQ_API_KEY` and optionally `GROQ_MODEL` on the server. With consent, Groq receives the question and planning instructions or schema. Keep sensitive details out of questions.
- **Tests** — Run `python -m unittest discover -s tests -v`. The [v2 release notes](docs/RELEASE-2.0.md) record 14 passing tests. A separate local smoke check reproduced the examples above, rejected a profit query with 422 and returned 404 when a second account requested the first account’s report.
- **Frontend** — To rebuild, run `npm ci` and `npm run build` inside `frontend/`.
- **Deployment** — The [Dockerfile](Dockerfile) runs Uvicorn as a non-root user. Check [local health](http://127.0.0.1:8000/api/health) and [interactive API docs](http://127.0.0.1:8000/docs). Health reports provider configuration. Inspect a real run’s routing field to confirm provider use.

## Further reading

[Architecture notes](docs/ARCHITECTURE.md) · [Security considerations](docs/SECURITY.md) · [Verification notes](docs/VERIFICATION.md) · [Interview exercises](docs/INTERVIEW.md)

Built by [Nikita Rathod](https://github.com/12089630012005).
