"""Run using database owner credentials, never the runtime app role."""
import os
from pathlib import Path
from psycopg import connect,sql
from .db import init,DATABASE_URL
def main():
    if not DATABASE_URL:raise RuntimeError('DATABASE_URL required')
    if os.getenv('INSIGHT_MANAGED_SCHEMA')=='1':raise RuntimeError('Do not use managed app credentials for migration')
    init()
    raw=(Path(__file__).resolve().parents[1]/'migrations'/'001_rls.sql').read_text()
    raw=raw.replace(":'app_password'",'{app_password}').replace(":'reader_password'",'{reader_password}')
    # Use psycopg Literal to quote secrets, not string interpolation.
    with connect(DATABASE_URL) as c:
        c.execute(sql.SQL(raw).format(app_password=sql.Literal(os.environ['APP_DB_PASSWORD']),reader_password=sql.Literal(os.environ['READER_DB_PASSWORD'])))
if __name__=='__main__':main()
