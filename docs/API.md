# REST API contract
All paths use /api. Except health and auth endpoints, require Authorization: Bearer TOKEN. JSON errors use FastAPI detail; use HTTP status 401, 404, 409, 413, 415, 422, 429 appropriately.

| Method | Path | Operation |
|---|---|---|
| GET | /health | DB engine, LLM configuration |
| POST | /auth/register | email/password, returns token and email |
| POST | /auth/login | email/password, returns token |
| GET | /users/me | owner profile |
| DELETE | /users/me | permanently delete user and records |
| GET | /datasets | list owner's datasets and quality |
| POST | /datasets/demo | generate synthetic retail data |
| POST | /datasets/upload | multipart CSV field file |
| GET | /datasets/{id}/preview | first 25 rows + quality |
| DELETE | /datasets/{id} | delete owned dataset and reports |
| GET | /dashboard/{id} | computed KPIs, monthly/category totals |
| POST | /agent/query | run bounded analysis or predictive model |
| GET | /runs | list up to 100 owned runs |
| GET | /runs/{id} | retrieve validated report |
| GET | /runs/{id}/download | Markdown evidence report |
| GET | /audit | last 100 activity records |

Example query body:
```json
{"dataset_id":"<32-character-id>","question":"Compare revenue between 2026-10 and 2026-11","consent":false}
```
Result contains title, summary, kind, metrics, chart (label/value pairs), table, optional model information, recommendations, validation, trace, source, SQL template, engine, routing, elapsed_ms and id. Provider is optional; consent off by default.
