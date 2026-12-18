# Publishing and deployment checklist

## GitHub
Create a new **private** GitHub repository named InsightAgent. Do not initialize
with a README if pushing the local source. Review source and git status. The
release ZIP excludes runtime credentials, local database, dependencies and caches.

```bash
git init
git add .
git commit -m "Release InsightAgent v2.0"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/InsightAgent.git
git push -u origin main
```

## Deploy on a Docker-capable host (e.g. Render)
Use the repository's Dockerfile. Choose a Python-capable, persistent service and
a dedicated PostgreSQL database on a plan you approve. This is not a static-only
website; don't deploy local SQLite on ephemeral hosting. Host must allow outbound
HTTPS to Groq if using consented LLM queries. Confirm resource costs on the host
before provisioning; no paid resources are provisioned by this release.

1. Provision database with SSL and a distinct migration owner. Execute
   `python -m app.migrate` in a secure one-off service using the owner DATABASE_URL,
   APP_DB_PASSWORD, READER_DB_PASSWORD. Use randomly generated URL-safe secrets.
2. Set application service secrets DATABASE_URL (insight_app connection),
   ANALYTICS_DATABASE_URL (insight_reader connection), INSIGHT_MANAGED_SCHEMA=1,
   JWT_SECRET (at least 32 random characters). Never put the admin DB URL in the app.
   Set optional GROQ_API_KEY and GROQ_MODEL in the host secret manager.
3. Configure start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   according to the host's port configuration; Docker defaults to port 8000.
4. Enable HTTPS, private database network, backup and application logging.
5. Use /api/health for uptime; check root UI, registration, two-account isolation,
   reader privilege, sample analysis, download, account deletion in test accounts.
6. Run a consented Groq call if configured, verify actual routing is Groq typed
   planner (not local fallback). Verify refusal and rate limiting.
7. Only after successful smoke checks publish the verified HTTPS demo URL.

Environment credentials are not included in the ZIP. Do not paste API keys into
chat or commit them; use the hosting provider's secrets interface.
