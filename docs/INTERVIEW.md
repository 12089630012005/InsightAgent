# InsightAgent | Seven days of interview preparation

[Project overview](../README.md) · [API](API.md) · [Deployment](DEPLOYMENT.md)

**Goal** — Explain one retail question from the React screen to the stored report, defend each design choice and reproduce the most important numbers from the demo. This plan covers software engineering, AI analyst and applied AI interviews.

Budget **three hours a day**. Spend 45 minutes learning, 60 tracing code, 45 doing the exercise and 30 answering aloud without notes. If you have one hour, do the exercise and the oral check. Use a local test account and synthetic data throughout.

## Day 1 — Product, architecture and Python

Read [main.py](../app/main.py) and [agents.py](../app/agents.py). Find `query`, `workflow` and `evaluate`.

**Practice pitch**

> A retail analyst can ask which categories led sales in the West and see the figures behind the answer. InsightAgent turns the question into a restricted query plan. The backend compiles SQL, runs it on the analyst’s dataset and checks the ranking independently in Pandas. The analyst can inspect the chart and download a report. A separate ML branch handles forecasts, customer segments and unusual sales days. The main trade-off is that the app understands a defined sales schema and a limited set of questions.

- Trace a request through React, FastAPI, the workflow, storage and back to the browser. Explain why an ordinary ranking skips ML.
- Review Python dictionaries, comprehensions, type hints, exceptions, context managers and DataFrames. A `TypedDict` describes workflow state for type checkers. Pydantic validates incoming data at runtime.
- Distinguish a business metric, a dimension and a filter. Revenue is the metric, category the grouping and West the filter.

**Exercise** — Load the demo. Ask “Top 3 categories by revenue in West”. Draw the request path from memory. Explain where the owner ID, dataset ID and question come from. Find the returned SQL, routing mode, engine, trace and validation checks.

**Oral check** — Why use an LLM here? What still works without it? How would you explain a wrong answer to a nontechnical analyst? Name one contribution you personally made and one decision you would change.

**Finish with** a 60-second recording and a diagram you can redraw in two minutes.

## Day 2 — FastAPI, React and HTTP

Read [main.py](../app/main.py). Open the local [OpenAPI interface](http://127.0.0.1:8000/docs).

- Trace registration, login, bearer token, dataset selection, query submission and report download. Explain GET versus POST, request bodies versus path parameters, JSON versus multipart uploads and dependency injection with `Depends(user)`.
- The request accepts a 32-character dataset ID, a 3–1,000 character question and an optional consent flag that defaults to false. An ID of the correct length still needs an ownership check.
- Review React components, props, state, event handlers and asynchronous requests. Sketch loading, success, empty-result and error states. Explain why a disabled button alone cannot prevent duplicate server requests.
- Distinguish I/O waits from CPU work. Reading an upload asynchronously does not make Pandas or model fitting nonblocking.

**Exercise** — Use two local accounts. Register, load demo data and submit a query. Retrieve the saved run and download it. Try reading the same report as the other account. Record expected and actual status codes.

| Scenario | Expected response |
|---|---|
| New registration or demo dataset | 201 |
| Successful query or own report | 200 |
| Missing or invalid authentication | 401 |
| Another owner’s report | 404 |
| Duplicate registration | 409 |
| Oversized CSV | 413 |
| Missing fields or unsupported profit question | 422 |
| Analysis throttle exceeded | 429 |

**Oral check** — Why hide a private report behind a 404? What happens if the request succeeds but the connection drops before the response? A retry can create a second run. Propose an idempotency key scoped to the owner.

**Finish with** a request/response example with tokens removed and a two-minute API walkthrough.

## Day 3 — Data cleaning, Pandas and business analysis

Read [data.py](../app/data.py) and the comparison logic in [agents.py](../app/agents.py).

- Follow `sample → clean → ingest → load`. Review CSV parsing, required columns, duplicate removal, missing values, UTC dates, finite numbers, integer quantities and the quality report. The upload limit is 8 MB and 50,000 rows.
- Practice filtering, `groupby`, `sum`, `nunique`, sorting and date grouping. Explain why counting rows differs from counting unique orders when no order ID exists.
- Review revenue versus profit, absolute versus percentage change, mean versus median, outliers, correlation versus causation and a zero denominator.

**Exercise** — Add an exact duplicate, a blank customer ID and a negative quantity to the README sample. Predict the quality counts before uploading. Then use the full demo to compare October and November 2026.

| Measure | Demo result |
|---|---:|
| October revenue | ₹1,841,899.71 |
| November revenue | ₹1,461,919.15 |
| Change | −₹379,980.56 |
| Electronics contribution | −₹323,774.59 |

Calculate the percentage decline using October as the denominator. Electronics accounts for about 85% of the net decline. Check daily averages because the months have different lengths. Investigate units and revenue per unit before recommending action.

**Oral check** — Does this prove a price change caused the decline? Explain why the synthetic generator’s deliberate adjustment is different from causal evidence in real sales data. When could removing two identical rows undercount sales?

**Finish with** three sentences for a manager covering the finding, the uncertainty and the next investigation.

## Day 4 — SQL, storage and authentication

Read [queryplan.py](../app/queryplan.py), [db.py](../app/db.py), [security.py](../app/security.py) and [the PostgreSQL migration](../migrations/001_rls.sql).

- Draw users, datasets, sales, runs and audit records. Explain primary keys, foreign keys, cascading deletes, transactions, rollback and the cost of indexes.
- Review WHERE, GROUP BY, HAVING, ORDER BY, LIMIT, joins, EXISTS, NULL and COUNT(DISTINCT). Explain why values use parameters and column expressions come from a fixed mapping.
- Separate authentication from authorization. Trace the salted scrypt password check and the signed one-hour JWT. Explain subject, issuer, audience and expiry. A signed token’s payload is readable.
- Trace application ownership checks, read-only transactions and transaction-local owner context. The PostgreSQL migration adds restricted roles and row-level policies. SQLite uses application checks. The users table is outside the RLS policies.

**Exercise** — Write this ranking from memory, then compare it with `compile_query`. The placeholders below use the app’s SQLite convention.

```sql
SELECT category, SUM(revenue) AS value
FROM sales
WHERE dataset_id = ?
  AND EXISTS (
    SELECT 1 FROM datasets
    WHERE id = sales.dataset_id AND owner = ?
  )
  AND region = ?
GROUP BY category
ORDER BY value DESC, category
LIMIT ?;
```

Bind the dataset, authenticated owner, West and 3. Explain the alphabetical tie-break. Propose an index on sales(dataset_id, region, category) and check the query plan before assuming a speedup.

**Oral check** — Why does a valid JWT alone fail to establish dataset access? Why use a separate reader role? What changes when the user signs out before token expiry?

**Finish with** the query, a schema sketch and a clear distinction between configured PostgreSQL controls and local SQLite behavior.

## Day 5 — LangGraph, Groq and LLM evaluation

Read `plan`, `sql_agent` and `workflow` in [agents.py](../app/agents.py), then [groq_client.py](../app/groq_client.py) and `get_plan` in [queryplan.py](../app/queryplan.py).

- Trace the eight named stages. Only forecast, segmentation and anomaly intents pass through ML. The stages are Python functions sharing state. They do not each call an LLM.
- Explain classification versus structured planning, JSON schema, validation, hallucination, prompt injection, privacy, latency and fallback. Groq needs consent and a configured key. A missing LangGraph package triggers a separate Python execution fallback.
- Study the five metrics, four dimensions, two-dimension maximum and 100-result cap. Explain why a valid plan can still select the wrong metric.
- Compare with RAG. InsightAgent queries structured transactions. Explain when retrieving documents or embeddings would add value in a different product.

**Exercise** — Predict the local result for each prompt. Compare the trace with your prediction.

| Prompt | Expected behavior |
|---|---|
| Top 3 categories by revenue in West | Structured plan, region filter, descending ranking |
| Total units by region | Quantity grouped by region |
| Forecast next 30 days | ML branch |
| Compare revenue between 2026-10 and 2026-11 | Month comparison |
| Show profit | Unsupported metric |
| Top 101 categories by revenue | Invalid limit |

Mock a provider timeout and invalid JSON. Verify local fallback and inspect the routing label. Create a small labeled prompt set and measure intent accuracy, exact plan matches, fallback rate and p95 latency separately.

**Oral check** — Can SQL and Pandas agree and still give the wrong answer? Yes. They can both execute the same misunderstood filter. Show the plan to the user and test against labeled questions.

**Finish with** a two-minute explanation of the safeguards, their limits and how you would evaluate the planner.

## Day 6 — Machine learning and model evaluation

Read `forecast`, `segments` and `anomalies` in [agents.py](../app/agents.py).

| Task | What to explain | What to challenge |
|---|---|---|
| Revenue forecast | Daily sums, at least 42 calendar days, linear trend, weekly sine/cosine features, Ridge L2 penalty, chronological 80/20 split, refit for 30 future days | Missing days become zero. Promotions and stockouts are absent. Compare against a weekly seasonal baseline and rolling time splits. |
| Customer segmentation | At least 6 customers, recency in days, frequency as row count, monetary total, standardization, K-Means with 3 clusters | Units affect distances. Three clusters are a choice. Compare silhouette scores, stability and business usefulness. |
| Unusual sales days | At least 20 distinct dates, daily revenue, Isolation Forest with contamination 0.05 | Easy-to-isolate points can be unusual. The threshold is a modeling choice. Review flagged dates against events and labels. |

**Exercise** — Run the README benchmark. For actuals [100, 200] and predictions [110, 170], the absolute errors are 10 and 30. MAE is 20. RMSE is √500 ≈ 22.36. Explain why squaring penalizes larger misses. Repeat the comparison using the project’s holdout values.

**What to say** — “On 140 held-out synthetic days, Ridge reduced daily MAE by about 1.45% relative to a constant training-mean forecast. The improvement was modest. I would compare against a seasonal baseline before recommending it for operations.”

**Oral check** — Why avoid random splitting? Why encode weekdays cyclically? Why scale RFM inputs? Can a cluster number imply loyalty? Does a flagged day prove fraud? How would you evaluate anomalies without labels?

**Finish with** a one-minute explanation per model covering inputs, algorithm, output, evaluation and one failure mode.

## Day 7 — Testing, deployment and mock interview

Read the [Dockerfile](../Dockerfile), [deployment notes](DEPLOYMENT.md) and [historical release checks](RELEASE-2.0.md).

- Run the test command from the README. Distinguish unit tests for cleaning and planning, integration tests for API and storage, mocked provider tests and browser workflows. Record the current result separately from the historical 14-test report.
- Explain image versus container, dependency installation, non-root runtime, Uvicorn, port 8000, environment variables, persistent database storage and migration credentials. Explain why a health response alone cannot verify a model call or persistent data.
- Trace a failed request using HTTP status, routing, engine, trace and elapsed time. Keep secrets and private questions out of logs.
- For larger datasets, discuss the current full DataFrame load, duplicate computation, memory use and synchronous work. Propose chunked imports, background jobs, query pushdown, shared rate limits and owner-scoped caching. Describe these as future improvements.

**Three-hour rehearsal**

| Time | Activity |
|---|---|
| 0–30 min | Start locally, run tests and check the demo. Keep a sample CSV available. |
| 30–60 min | Explain deployment and diagnose a hypothetical failed database connection. |
| 60–105 min | Mock interview closed-book. Give the pitch, draw the graph, write SQL, defend the model result and explain one failure. |
| 105–135 min | Demo the West ranking, inspect the validation evidence, run a forecast and download a report. |
| 135–165 min | Review weak answers. Prepare a truthful story about one problem, the action you took and what changed. |
| 165–180 min | Repeat the pitch and most difficult answer without notes. |

### Final readiness check

Score each item 0 if stuck, 1 with notes or 2 independently. Revisit any zero before the interview.

- [ ] I can show a useful result in under three minutes.
- [ ] I can trace a request from the UI through authorization to a stored report.
- [ ] I can write the ranking SQL and explain the Pandas check.
- [ ] I can distinguish LLM planning, deterministic calculations and ML.
- [ ] I can interpret the forecast errors, clusters and flagged dates.
- [ ] I can explain the two fallbacks and distinguish SQLite from PostgreSQL RLS.
- [ ] I can describe my own contribution, one limitation and a realistic next improvement.
