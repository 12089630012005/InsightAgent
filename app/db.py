import os, sqlite3, secrets
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
DATA=Path(os.environ.get('INSIGHT_DATA_DIR',ROOT/'runtime')); DATA.mkdir(parents=True,exist_ok=True)
DATABASE_URL=os.getenv('DATABASE_URL','')
PG=DATABASE_URL.startswith(('postgresql://','postgres://'))

def now(): return datetime.now(timezone.utc).isoformat()
class DB:
    def __init__(self,conn): self.conn=conn
    def execute(self,sql,args=()): return self.conn.execute(sql.replace('?', '%s') if PG else sql,args)
    def set_owner(self,owner):
        if PG: self.conn.execute("SELECT set_config('insight.owner', %s, true)", (owner,))
    def many(self,sql,args):
        if PG:
            with self.conn.cursor() as cur: cur.executemany(sql.replace('?','%s'),args)
        else: self.conn.executemany(sql,args)
@contextmanager
def db(owner=None, readonly=False):
    if PG:
        import psycopg
        from psycopg.rows import dict_row
        conn=psycopg.connect(os.getenv('ANALYTICS_DATABASE_URL',DATABASE_URL) if readonly else DATABASE_URL,row_factory=dict_row,connect_timeout=5)
        if readonly: conn.execute('SET TRANSACTION READ ONLY')
        conn.execute("SET LOCAL statement_timeout = '10s'")
        conn.execute("SELECT set_config('insight.owner', %s, true)", (owner or '',))
    else:
        conn=sqlite3.connect(DATA/'insight.sqlite3',timeout=10); conn.row_factory=sqlite3.Row; conn.execute('PRAGMA foreign_keys=ON')
        if readonly: conn.execute('PRAGMA query_only=ON')
    try:
        yield DB(conn); conn.commit()
    except Exception:
        conn.rollback(); raise
    finally: conn.close()

def init():
    if PG and os.getenv('INSIGHT_MANAGED_SCHEMA')=='1': return
    with db() as c:
        for q in [
        'CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL,created_at TEXT NOT NULL)',
        'CREATE TABLE IF NOT EXISTS datasets(id TEXT PRIMARY KEY,owner TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,name TEXT NOT NULL,source TEXT NOT NULL,quality TEXT NOT NULL,created_at TEXT NOT NULL)',
        'CREATE TABLE IF NOT EXISTS sales(id TEXT PRIMARY KEY,dataset_id TEXT NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,sale_date TEXT NOT NULL,category TEXT NOT NULL,region TEXT NOT NULL,customer_id TEXT NOT NULL,quantity INTEGER NOT NULL,revenue REAL NOT NULL)',
        'CREATE INDEX IF NOT EXISTS sales_dataset_date ON sales(dataset_id,sale_date)',
        'CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY,owner TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,dataset_id TEXT NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,question TEXT NOT NULL,result TEXT NOT NULL,created_at TEXT NOT NULL)',
        'CREATE TABLE IF NOT EXISTS audit(id TEXT PRIMARY KEY,owner TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,action TEXT NOT NULL,detail TEXT NOT NULL,created_at TEXT NOT NULL)']:
            c.execute(q.replace('revenue REAL','revenue DOUBLE PRECISION') if PG else q)

def audit(c,owner,action,detail=''):
    c.execute('INSERT INTO audit VALUES(?,?,?,?,?)',(secrets.token_hex(16),owner,action,detail,now()))
