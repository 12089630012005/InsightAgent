# Interview preparation guide

## 60-second pitch
InsightAgent is a retail decision-intelligence workspace. It converts supported business questions into bounded agent workflows that read authorized transaction data, compute real analytics and return evidence, charts, and recommendations. I separate the language model from deterministic SQL/Python calculations and enforce owner-scoped access. Forecasting, segmentation and anomaly detection run concrete ML models. In its first release it is local-first, with optional LangGraph and Groq.

## Demo sequence and talking points
1. Load synthetic data; explain why synthetic data is safe and reproducible.
2. Ask a two-month comparison; explain SQL parameter binding, Pandas pivot and validation.
3. Inspect trace and evidence; distinguish correlation/contribution from causal explanations.
4. Run forecasting; explain chronological split, baseline and MAE/RMSE. If baseline outperforms model, acknowledge it.
5. Run segmentation; explain scaling, RFM and cluster interpretability, not churn probability.
6. Demonstrate invalid/destructive request rejection and another user's dataset access returning 404.
7. Download report and inspect logs.

## Technical interview questions
- Why FastAPI? Typed input validation, lightweight Python APIs and OpenAPI.
- Why not give an LLM unrestricted SQL? Security, cost and reliability; it can select a permitted intent only, while application code executes reviewed SQL.
- How does LangGraph work? Typed shared state, nodes, conditional edge for ML, terminal evaluation/report. Fallback is a direct bounded graph.
- What is the difference between an LLM and ML model? LLM selects intent; regression, clustering and anomaly models compute predictions from numerical data.
- Why chronological split? Avoid future leakage when evaluating forecast performance.
- How is multi-tenancy enforced? Owner checks before retrieval, scoped queries and run authorization. No claims of database-level RLS.
- What would you improve for production? Separate read-only analytics DB role, RLS, MFA, token revocation, worker queues, more rigorous data quality and evaluation, schema registry and UI browser tests.

## Resume bullets — only after you run and understand it
- Implemented a FastAPI decision-intelligence platform with bounded eight-agent workflows for transactional data analysis, evidence generation and business reports.
- Integrated Pandas and Scikit-learn for revenue analysis, chronological forecasting evaluation, RFM segmentation and anomaly detection.
- Implemented owner-scoped dataset authorization, JWT authentication, scrypt password hashing and parameterized analytical SQL; wrote integration tests for isolation and model workflows.

Do not claim the optional services have been deployed or benchmarked with real clients unless you actually verify those milestones.
