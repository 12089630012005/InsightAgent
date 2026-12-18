-- Run once as the schema owner on a freshly initialized database.
-- psql variables app_password and reader_password are supplied from secret env.
DO $$ BEGIN
 IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='insight_app') THEN CREATE ROLE insight_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS; END IF;
 IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='insight_reader') THEN CREATE ROLE insight_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS; END IF;
END $$;
ALTER ROLE insight_app PASSWORD :'app_password';
ALTER ROLE insight_reader PASSWORD :'reader_password';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO insight_app, insight_reader;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
GRANT SELECT,INSERT,DELETE ON users,datasets,sales,runs,audit TO insight_app;
GRANT SELECT ON datasets,sales TO insight_reader;
ALTER TABLE datasets ENABLE ROW LEVEL SECURITY;
ALTER TABLE datasets FORCE ROW LEVEL SECURITY;
ALTER TABLE sales ENABLE ROW LEVEL SECURITY;
ALTER TABLE sales FORCE ROW LEVEL SECURITY;
ALTER TABLE runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE runs FORCE ROW LEVEL SECURITY;
ALTER TABLE audit ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_datasets ON datasets;
CREATE POLICY tenant_datasets ON datasets TO insight_app,insight_reader USING (owner=current_setting('insight.owner',true)) WITH CHECK (owner=current_setting('insight.owner',true));
DROP POLICY IF EXISTS tenant_sales ON sales;
CREATE POLICY tenant_sales ON sales TO insight_app,insight_reader USING (EXISTS (SELECT 1 FROM datasets d WHERE d.id=sales.dataset_id AND d.owner=current_setting('insight.owner',true))) WITH CHECK (EXISTS (SELECT 1 FROM datasets d WHERE d.id=sales.dataset_id AND d.owner=current_setting('insight.owner',true)));
DROP POLICY IF EXISTS tenant_runs ON runs;
CREATE POLICY tenant_runs ON runs TO insight_app USING (owner=current_setting('insight.owner',true)) WITH CHECK (owner=current_setting('insight.owner',true) AND EXISTS(SELECT 1 FROM datasets d WHERE d.id=runs.dataset_id AND d.owner=current_setting('insight.owner',true)));
DROP POLICY IF EXISTS tenant_audit ON audit;
CREATE POLICY tenant_audit ON audit TO insight_app USING (owner=current_setting('insight.owner',true)) WITH CHECK (owner=current_setting('insight.owner',true));
CREATE INDEX IF NOT EXISTS datasets_owner_idx ON datasets(owner);
CREATE INDEX IF NOT EXISTS runs_owner_idx ON runs(owner,created_at);
CREATE INDEX IF NOT EXISTS audit_owner_idx ON audit(owner,created_at);
